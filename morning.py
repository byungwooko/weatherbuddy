# morning.py — prints a single morning message incl. hourly snapshots

import os
from dotenv import load_dotenv

from weather import (
    geocode, fetch_weather, current_fallback,
    hourly_snapshots, daily_summary, summarize_today, outfit_advice,
    snapshot_sentence, wear_change_advice
)

load_dotenv()
CITY = os.getenv("CITY", "Jersey City")

def build_message(city: str) -> str:
    place = geocode(city)
    report = fetch_weather(place["lat"], place["lon"])

    # core overview
    today_line = summarize_today(report)
    today_hi = report["daily"]["temperature_2m_max"][0]
    today_precip = report["daily"]["precipitation_sum"][0]
    outfit_line = outfit_advice(today_hi, today_precip)

    # hourly snapshots (now / +5h / +10h)
    snaps = hourly_snapshots(report)

    # baseline "now" temp for change-aware clothing advice
    cur = report.get("current") or current_fallback(report)
    now_temp = cur["temperature_2m"]

    # make hourly lines
    hourly_lines = []
    for s in snaps:
        hourly_lines.append("• " + snapshot_sentence(s))
        # clothing changes vs now + any rain gear
        tips = wear_change_advice(now_temp, s["temp_c"], s["precip_mm"])
        for t in tips:
            hourly_lines.append("   👕 " + t)

    # daily summary paragraph
    summary_para = daily_summary(snaps)

    # final message
    parts = [
        f"📍 {place['name']}, {place['country']}",
        "",
        f"🗓  {today_line}",
        f"👕 {outfit_line}",
        "",
        "⏰ Hourly:",
        *hourly_lines,
        "",
        f"📋 {summary_para}",
    ]
    return "\n".join(parts)

def compose_message() -> str:
    """Compose the daily weather message for SMS."""
    return build_message(CITY)

if __name__ == "__main__":
    print(build_message(CITY))
