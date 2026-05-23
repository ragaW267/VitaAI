import os
import threading
from twilio.rest import Client
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

TWILIO_ACCOUNT_SID = os.getenv('TWILIO_ACCOUNT_SID')
TWILIO_AUTH_TOKEN = os.getenv('TWILIO_AUTH_TOKEN')
TWILIO_PHONE_NUMBER = os.getenv('TWILIO_PHONE_NUMBER')
EMERGENCY_PHONE_NUMBER = os.getenv('EMERGENCY_PHONE_NUMBER')

# Validate once at startup (not every call like a paranoid system)
if not all([TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, TWILIO_PHONE_NUMBER, EMERGENCY_PHONE_NUMBER]):
    raise Exception("Twilio credentials missing in .env")

# Create client once (reuse it)
client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)


def _call_worker(prediction_label, hr, spo2):
    """Background worker to make the actual Twilio call."""
    try:
        message = f"""
        Emergency Alert. {prediction_label} detected.
        Heart rate {hr}.
        Oxygen level {spo2}.
        Please check immediately.
        """

        call = client.calls.create(
            twiml=f"""
            <Response>
                <Say voice="alice">{message}</Say>
            </Response>
            """,
            to=EMERGENCY_PHONE_NUMBER,
            from_=TWILIO_PHONE_NUMBER
        )

        print(f"[Notifications] Call initiated. SID: {call.sid}")

    except Exception as e:
        print(f"[Notifications] Call failed: {e}")


def make_emergency_call(prediction_label, vitals_data):
    """
    Triggers an emergency call in a background thread so the web app doesn't block.
    vitals_data: {'hr': int, 'spo2': int}
    """
    hr = vitals_data.get('hr', 'unknown')
    spo2 = vitals_data.get('spo2', 'unknown')

    thread = threading.Thread(
        target=_call_worker,
        args=(prediction_label, hr, spo2),
        daemon=False  # IMPORTANT: don't let thread die early
    )
    thread.start()


# ---- TEST BLOCK ----
if __name__ == "__main__":
    import time

    print("Testing Twilio Call...")
    make_emergency_call("Test Emergency", {"hr": 120, "spo2": 95})

    # Keep program alive so thread finishes
    time.sleep(8)