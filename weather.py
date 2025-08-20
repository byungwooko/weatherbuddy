# Weather Buddy v0.3.2 — stable base with per-snapshot clothing advice
# Features:
# - .env: CITY=Your City
# - Geocode city -> (lat, lon)
# - Fetch current + daily + hourly (Open-Meteo, no API key)
# - Timezone-safe hourly snapshots: now / +5h / +10h
# - Plain-English phrasing (rain, wind)
# - Per-snapshot clothing change advice vs "now"
# - Daily summary paragraph with up to 2 prioritized heads-ups

import os
import requests
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from dotenv import load_dotenv

# ---------- Config ----------
load_dotenv()
CITY = os.getenv("CITY", "Jersey City")

# ---------- API helpers ----------

def geocode(city_name: str):
    """Turn a city name into latitude/longitude using Open-Meteo's geocoding API."""
    url = "https://geocoding-api.open-meteo.com/v1/search"
    r = requests.get(url, params={"name": city_name, "count": 1}, timeout=30)
    r.raise_for_status()
    data = r.json()
    if not data.get("results"):
        raise ValueError(f"Could not find city: {city_name}")
    first = data["results"][0]
    return {
        "name": first["name"],
        "lat": first["latitude"],
        "lon": first["longitude"],
        "country": first.get("country", "")
    }

def fetch_weather(lat: float, lon: float):
    """Ask Open-Meteo for current + daily + hourly weather (comma-separated fields)."""
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": lat,
        "longitude": lon,
        "timezone": "auto",

        # units (metric for now)
        "temperature_unit": "celsius",
        "windspeed_unit": "kmh",
        "precipitation_unit": "mm",

        # comma-separated lists (not repeated keys)
        "current": "temperature_2m,apparent_temperature,precipitation,windspeed_10m",
        "hourly": "temperature_2m,precipitation,windspeed_10m,weather_code",
        "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum",
    }
    r = requests.get(url, params=params, timeout=30)
    r.raise_for_status()
    return r.json()

def current_fallback(report: dict) -> dict:
    """If 'current' is missing, approximate now from hourly series."""
    tz = ZoneInfo(report.get("timezone", "UTC"))
    times = [datetime.fromisoformat(t).replace(tzinfo=tz) for t in report["hourly"]["time"]]
    temps = report["hourly"]["temperature_2m"]
    precs = report["hourly"]["precipitation"]
    winds = report["hourly"]["windspeed_10m"]

    now = datetime.now(tz)
    idx = min(range(len(times)), key=lambda i: abs(times[i] - now))
    return {
        "temperature_2m": temps[idx],
        "apparent_temperature": temps[idx],
        "precipitation": precs[idx],
        "windspeed_10m": winds[idx],
        "time": times[idx].isoformat(),
    }

# ---------- Plain-English phrasing ----------

def precip_phrase(mm: float) -> str:
    """Turn raw mm of rain into plain English."""
    if mm == 0:
        return "no rain"
    elif mm < 1:
        return "a light drizzle"
    elif mm < 5:
        return "light rain"
    elif mm < 15:
        return "steady rain"
    elif mm < 30:
        return "heavy rain"
    else:
        return "torrential rain"

def wind_phrase(kmh: float) -> str:
    """Turn wind speed into a short phrase."""
    if kmh < 5:
        return "calm wind"
    elif kmh < 12:
        return "a light breeze"
    elif kmh < 20:
        return "a gentle breeze"
    elif kmh < 30:
        return "a moderate breeze"
    elif kmh < 40:
        return "a fresh breeze"
    else:
        return "strong winds"

def snapshot_sentence(s: dict) -> str:
    """Natural sentence for one snapshot."""
    return (
        f"{s['time']}: it’ll be {int(round(s['temp_c']))}°C "
        f"with {precip_phrase(s['precip_mm'])} and {wind_phrase(s['wind_kmh'])}."
    )

# ---------- Core logic ----------

def summarize_today(report: dict) -> str:
    """Readable one-liner for today."""
    cur = report.get("current") or current_fallback(report)
    daily = report["daily"]
    hi = daily["temperature_2m_max"][0]
    lo = daily["temperature_2m_min"][0]
    precip = daily["precipitation_sum"][0]
    return (
        f"Now {cur['temperature_2m']}°C (feels {cur['apparent_temperature']}°C), "
        f"wind {cur['windspeed_10m']} km/h. Today: high {hi}°C / low {lo}°C, "
        f"precip {precip} mm."
    )

def outfit_advice(temp_hi_c: float, precip_mm: float) -> str:
    """Detailed kid outfit rules for the day overall."""
    if temp_hi_c >= 30:
        base = "Very hot: Light cotton t-shirt, shorts, sandals, sun hat, sunscreen."
    elif temp_hi_c >= 25:
        base = "Warm: T-shirt, light pants or shorts, comfortable shoes, light socks."
    elif temp_hi_c >= 20:
        base = "Mild-warm: Short-sleeve shirt, light pants, sneakers, light jacket if needed."
    elif temp_hi_c >= 15:
        base = "Mild: Long-sleeve shirt, light pants, sneakers, light jacket or sweater."
    elif temp_hi_c >= 10:
        base = "Cool: Long-sleeve shirt, pants, sneakers, medium jacket or sweatshirt."
    elif temp_hi_c >= 5:
        base = "Cold: Long-sleeve shirt, pants, warm socks, heavy jacket, hat."
    elif temp_hi_c >= 0:
        base = "Very cold: Thermal layers, heavy pants, warm socks, heavy coat, hat, gloves."
    else:
        base = "Freezing: Multiple thermal layers, heavy coat, hat, gloves, scarf, warm boots."

    # Rain gear recommendations
    if precip_mm >= 5:
        extra = " Heavy rain expected: waterproof raincoat, rain pants, waterproof boots."
    elif precip_mm >= 3:
        extra = " Rain likely: raincoat, waterproof shoes, umbrella."
    elif precip_mm >= 1:
        extra = " Light rain possible: light rain jacket or umbrella."
    elif precip_mm > 0:
        extra = " Drizzle possible: pack a light rain jacket."
    else:
        extra = ""
    
    return base + extra

def hourly_snapshots(report: dict, offsets=(0, 5, 10)):
    """Pick weather for now, +5h, +10h — closest hourly entries (tz-aware)."""
    tz = ZoneInfo(report.get("timezone", "UTC"))
    times = [datetime.fromisoformat(t).replace(tzinfo=tz) for t in report["hourly"]["time"]]
    temps = report["hourly"]["temperature_2m"]
    precs = report["hourly"]["precipitation"]
    winds = report["hourly"]["windspeed_10m"]

    now = datetime.now(tz)
    snaps = []
    for h in offsets:
        target = now + timedelta(hours=h)
        idx = min(range(len(times)), key=lambda i: abs(times[i] - target))
        snaps.append({
            "label": "now" if h == 0 else f"+{h}h",
            "time": times[idx].strftime("%H:%M"),
            "temp_c": temps[idx],
            "precip_mm": precs[idx],
            "wind_kmh": winds[idx],
        })
    return snaps

def wear_change_advice(now_temp: float, future_temp: float, precip_mm: float) -> list[str]:
    """
    Suggest clothing changes between 'now' and a future hour.
    Returns a list of short advice lines to print.
    """
    msgs = []
    delta = future_temp - now_temp  # + = warmer later, - = cooler later

    # Temp-driven layer changes (more detailed)
    if delta <= -15:
        msgs.append("Bundle up! Add heavy coat, thermal layers, hat, gloves.")
    elif delta <= -10:
        msgs.append("Add a heavy layer: warm coat or thermal jacket.")
    elif delta <= -5:
        msgs.append("Add a layer: jacket, sweater, or long-sleeve shirt.")
    elif delta <= -3:
        msgs.append("Consider a light jacket or long-sleeve layer.")
    elif delta >= 15:
        msgs.append("Dress much lighter: shorts, t-shirt, light clothing.")
    elif delta >= 10:
        msgs.append("Dress lighter: remove a layer, consider shorts/tee.")
    elif delta >= 5:
        msgs.append("Dress a bit lighter: maybe lose a layer.")
    elif delta >= 3:
        msgs.append("Slightly warmer: consider lighter clothing.")

    # Rain gear recommendations (more specific)
    if precip_mm >= 5:
        msgs.append("Heavy rain expected: waterproof raincoat + boots.")
    elif precip_mm >= 3:
        msgs.append("Rain gear needed: raincoat + waterproof shoes.")
    elif precip_mm >= 1:
        msgs.append("Light rain: bring rain jacket or umbrella.")
    elif precip_mm > 0:
        msgs.append("Drizzle possible: pack a light rain jacket.")

    # Wind considerations
    if precip_mm > 0:
        msgs.append("Wind + rain: consider hooded rain gear.")

    return msgs

def daily_summary(snaps: list) -> str:
    """
    Natural-language daily summary with up to 2 prioritized heads-ups.
    Input: list of snapshot dicts from hourly_snapshots()
    """
    if not snaps:
        return "No forecast available."

    parts = []

    # Morning
    s0 = snaps[0]
    parts.append(
        f"This morning it’s {int(round(s0['temp_c']))}°C "
        f"with {precip_phrase(s0['precip_mm'])} and {wind_phrase(s0['wind_kmh'])}."
    )

    # Later today
    if len(snaps) >= 2:
        s1 = snaps[1]
        parts.append(
            f"By later today it’ll be {int(round(s1['temp_c']))}°C "
            f"with {precip_phrase(s1['precip_mm'])}."
        )

    # Tonight
    if len(snaps) >= 3:
        s2 = snaps[2]
        parts.append(
            f"Tonight expect {int(round(s2['temp_c']))}°C "
            f"and {precip_phrase(s2['precip_mm'])}."
        )

    # Candidate alerts
    alerts = []
    def add_alert(msg): 
        if msg: alerts.append(msg)

    if len(snaps) >= 2:
        d01 = snaps[1]["temp_c"] - snaps[0]["temp_c"]
        if d01 >= 8:
            add_alert("⚠️ Big warm-up expected this afternoon — dress lighter.")
        elif d01 <= -8:
            add_alert("⚠️ Sharp cool-down later — bring extra layers.")

        if snaps[0]["precip_mm"] < 1 and snaps[1]["precip_mm"] >= 3:
            add_alert("⚠️ Rain moves in later today — don’t forget rain gear.")
        elif snaps[0]["precip_mm"] >= 3 and snaps[1]["precip_mm"] < 1:
            add_alert("⚠️ Rain should clear later today.")

    if len(snaps) >= 3:
        d12 = snaps[2]["temp_c"] - snaps[1]["temp_c"]
        if d12 >= 8:
            add_alert("⚠️ Warming trend continues into the evening.")
        elif d12 <= -8:
            add_alert("⚠️ Expect a chilly night — pack layers.")

        if snaps[1]["precip_mm"] < 1 and snaps[2]["precip_mm"] >= 3:
            add_alert("⚠️ Evening rain incoming.")
        elif snaps[1]["precip_mm"] >= 3 and snaps[2]["precip_mm"] < 1:
            add_alert("⚠️ Rain tapers off by tonight.")

    # Prioritize — keep top 1–2
    def score(msg: str) -> int:
        msg_l = msg.lower()
        if "rain moves in" in msg_l or "evening rain incoming" in msg_l:
            return 100
        if "big warm-up" in msg_l or "sharp cool-down" in msg_l:
            return 90
        if "chilly night" in msg_l:
            return 70
        if "warming trend continues" in msg_l:
            return 60
        if "rain should clear" in msg_l or "tapers off" in msg_l:
            return 50
        return 10

    dedup = list(dict.fromkeys(alerts))
    top = sorted(dedup, key=score, reverse=True)[:2]

    return " ".join(parts + top)

# ---------- Script entry ----------

def main():
    place = geocode(CITY)
    report = fetch_weather(place["lat"], place["lon"])

    # Day overview
    summary = summarize_today(report)
    today_hi = report["daily"]["temperature_2m_max"][0]
    today_precip = report["daily"]["precipitation_sum"][0]
    advice = outfit_advice(today_hi, today_precip)

    print(f"📍 {place['name']}, {place['country']}")
    print("🗓  Today’s Weather:", summary)
    print("👕 What kids should wear:", advice)

    # Baseline (now) temp for change-aware advice
    cur = report.get("current") or current_fallback(report)
    now_temp = cur["temperature_2m"]

    # Hourly snapshots
    snaps = hourly_snapshots(report)
    print("\n⏰ Hourly snapshots:")
    for s in snaps:
        print(" ", snapshot_sentence(s))
        lines = wear_change_advice(now_temp, s["temp_c"], s["precip_mm"])
        for line in lines:
            print("     👕", line)

    # Daily summary paragraph
    print("\n📋 Daily Summary:")
    print(" ", daily_summary(snaps))

if __name__ == "__main__":
    main()
