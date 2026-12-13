import os
import json
from supabase import create_client, Client
from dotenv import load_dotenv
from tenacity import retry, stop_after_attempt, wait_exponential

# Load .env
load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

# Retry 5 attempts
@retry(stop=stop_after_attempt(5), wait=wait_exponential(multiplier=1, min=2, max=10))
def log_events_batch(events):
    """
    events: list of dicts, each dict = {
        "payload": {...},
        "final_verdict": "normal"/"anomaly",
        "reason": {...},
        "action": "Slack alert sent"
    }
    """
    for e in events:
        # Insert raw event
        raw = supabase.table("raw_events").insert({"source": "system_x","payload": e['payload']}).execute()
        raw_id = raw.data[0]['id']

        # Insert anomaly result
        anomaly = supabase.table("anomaly_results").insert({"event_id": raw_id,"final_verdict": e['final_verdict'],"reason": e['reason']}).execute()
        anomaly_id = anomaly.data[0]['id']

        # Insert AI response
        supabase.table("response_log").insert({"anomaly_id": anomaly_id,"action": e['action'],"status": "success"}).execute()

    print(f"Batch of {len(events)} events logged successfully!")
