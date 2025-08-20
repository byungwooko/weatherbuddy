# Weather Buddy - Automated Daily Weather SMS

Automatically sends daily weather updates with clothing recommendations via SMS at 7am EST.

## Setup Instructions

### 1. GitHub Repository Setup

1. **Create a new GitHub repository** (or use existing)
2. **Upload your code** to the repository:
   - `weather.py` - Main weather logic
   - `morning.py` - Message composition
   - `dailysms.py` - SMS sending
   - `.github/workflows/weather-sms.yml` - GitHub Actions workflow
   - `requirements.txt` - Dependencies

### 2. GitHub Secrets Setup

Go to your repository → Settings → Secrets and variables → Actions → New repository secret

Add these secrets:
- `CITY` - Your city name (e.g., "Jersey City")
- `TWILIO_ACCOUNT_SID` - Your Twilio Account SID
- `TWILIO_AUTH_TOKEN` - Your Twilio Auth Token
- `TWILIO_FROM` - Your Twilio phone number
- `WIFE_PHONE` - Wife's phone number (e.g., "+1234567890")
- `MY_PHONE` - Your phone number (e.g., "+1234567890")

### 3. Test the Workflow

1. Go to Actions tab in your repository
2. Click "Daily Weather SMS" workflow
3. Click "Run workflow" to test manually
4. Check the logs to ensure it works

### 4. Schedule

The workflow runs automatically at 7:00 AM EST (12:00 PM UTC) every day.

## Files Overview

- `weather.py` - Weather API calls and data processing
- `morning.py` - Message composition with clothing advice
- `dailysms.py` - Twilio SMS sending
- `.github/workflows/weather-sms.yml` - GitHub Actions automation
- `requirements.txt` - Python dependencies

## Features

- ✅ Daily weather summary
- ✅ Hourly forecasts (now, +5h, +10h)
- ✅ Detailed clothing recommendations
- ✅ Rain gear suggestions
- ✅ Temperature change alerts
- ✅ Automatic 7am EST delivery
- ✅ No local machine required
