
# dailysms.py
import os
from twilio.rest import Client
from dotenv import load_dotenv
import morning

# load secrets from .env
load_dotenv()

# Twilio setup
account_sid = os.getenv("TWILIO_ACCOUNT_SID")
auth_token = os.getenv("TWILIO_AUTH_TOKEN")
twilio_from = os.getenv("TWILIO_FROM")

my_phone = os.getenv("MY_PHONE")

client = Client(account_sid, auth_token)

def send_sms():
    msg = morning.compose_message()

    for number in [my_phone]:
        message = client.messages.create(
            body=msg,
            from_=twilio_from,
            to=number
        )
        print(f"Sent to {number}: {message.sid}")

if __name__ == "__main__":
    send_sms()
