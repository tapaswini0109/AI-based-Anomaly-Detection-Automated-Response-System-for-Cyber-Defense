import json
import pandas as pd
from confluent_kafka import Consumer
import joblib
import os
import math
from supabase import create_client, Client
from dotenv import load_dotenv
import smtplib # For sending emails
from email.message import EmailMessage 

# Load secret keys and email credentials
load_dotenv()
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")
SENDER_EMAIL = os.getenv("SENDER_EMAIL")
SENDER_PASSWORD = os.getenv("SENDER_PASSWORD")
RECIPIENT_EMAIL = os.getenv("RECIPIENT_EMAIL")

DASHBOARD_URL = "http://localhost:8501"

# Create a connection to Supabase
supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)


def sanitize_data_for_json(data_item):
    if isinstance(data_item, dict): 
        return {key: sanitize_data_for_json(value) 
                for key, value in data_item.items()}
    if isinstance(data_item, list): 
        return [sanitize_data_for_json(item) 
                for item in data_item]
    if isinstance(data_item, float) and (math.isnan(data_item) or math.isinf(data_item)):
        return None
    return data_item

def send_email_alert(threat_level, reason, anomaly_id):
    """Connects to an SMTP server and sends a formatted email alert with a link."""
    if not all([SENDER_EMAIL, SENDER_PASSWORD, RECIPIENT_EMAIL]):
        print("  WARNING: Email credentials not found in .env. Skipping email alert.")
        return

    msg = EmailMessage()
    msg['Subject'] = f"🚨 AI Anomaly Alert: {threat_level.upper()} Threat Detected!"
    msg['From'] = SENDER_EMAIL
    msg['To'] = RECIPIENT_EMAIL

    # --- UPDATED: Email content now includes an HTML link ---
    # Create both plain text and HTML versions
    text_content = f"""
    Hello,

    The AI Anomaly Detection System has flagged a potential threat.

    - Threat Level: {threat_level.upper()}
    - Reason: {reason['reason']}
    - Anomaly ID: {anomaly_id}

    Please review the event on the monitoring dashboard immediately: {DASHBOARD_URL}

    - Automated Alert System
    """

    html_content = f"""
    <html>
      <head></head>
      <body>
        <p>Hello,</p>
        <p>The AI Anomaly Detection System has flagged a potential threat.</p>
        <ul>
          <li><strong>Threat Level:</strong> {threat_level.upper()}</li>
          <li><strong>Reason:</strong> {reason['reason']}</li>
          <li><strong>Anomaly ID:</strong> {anomaly_id}</li>
        </ul>
        <p>Please review the event on the monitoring dashboard immediately by clicking the link below:</p>
        <p><a href="{DASHBOARD_URL}">Go to Dashboard</a></p>
        <p>- Automated Alert System</p>
      </body>
    </html>
    """
    # Set the plain text content
    msg.set_content(text_content)
    # Add the HTML version as an alternative
    msg.add_alternative(html_content, subtype='html')

    try:
        with smtplib.SMTP_SSL('smtp.gmail.com', 465) as smtp:
            smtp.login(SENDER_EMAIL, SENDER_PASSWORD)
            smtp.send_message(msg)
            print("Email alert sent successfully.")
    except Exception as e:
        print(f"FAILED to send email alert: {e}")

def log_to_database(event_data, verdict, threat_level, reason, actions_taken):
    """Logs the event and returns the main anomaly record's ID."""
    try:
        clean_event = sanitize_data_for_json(event_data)
        raw_event_record = supabase.table("raw_events").insert({"source": "kafka_stream", "payload": clean_event}).execute()
        raw_event_id = raw_event_record.data[0]['id']
        analysis_record = supabase.table("anomaly_results").insert({"event_id": raw_event_id, "final_verdict": verdict, "reason": reason, "threat_level": threat_level}).execute()
        analysis_id = analysis_record.data[0]['id']
        if actions_taken:
            for action in actions_taken:
                supabase.table("response_log").insert({"anomaly_id": analysis_id, "action": action, "status": "triggered"}).execute()
        print(f"Successfully logged Event {event_data.get('BlockId','N/A')}. Threat: '{threat_level}'")
        return analysis_id
    except Exception as e:
        print(f"ERROR: Failed to log event to database. Reason: {e}")
        return None
    
def get_ai_agent_response(verdict, threat_level, reason):
    actions_to_take = []
    response_message = "Event is normal. No action required."
    if verdict == "anomaly":
        if threat_level == "low":
            actions_to_take.append("dashboard_alert")
            response_message = f"Low threat detected: {reason['reason']}. Monitoring."
        elif threat_level == "medium":
            actions_to_take.extend(["dashboard_alert", "email_alert"])
            response_message = f"Medium threat detected: {reason['reason']}. Notifying admin."
        elif threat_level == "high":
            actions_to_take.extend(["dashboard_alert", "email_alert", "block_source_access"])
            response_message = f"HIGH THREAT: {reason['reason']}. Automated blocking action logged and admin notified."
    return {"actions": actions_to_take, "message": response_message}

print("Loading AI models...")
try:
    system_components = joblib.load("models/anomaly_detection_system.pkl")
    xgb_model, rf_model, iso_forest_model, scaler, top_features = (system_components[k] for k in ["xgboost", "random_forest", "isolation_forest", "scaler", "top_features"])
    print("AI models loaded successfully!")
except FileNotFoundError:
    print("FATAL ERROR: Could not find 'models/anomaly_detection_system.pkl'."); exit()

kafka_config = {'bootstrap.servers': 'localhost:9092', 'group.id': 'anomaly-detection-group', 'auto.offset.reset': 'earliest'}
kafka_consumer = Consumer(kafka_config)
kafka_consumer.subscribe(['anomaly-events'])
print("Kafka consumer connected and running...")

try:
    while True:
        kafka_message = kafka_consumer.poll(1.0)
        if kafka_message is None: continue
        if kafka_message.error(): print(f"Kafka Error: {kafka_message.error()}"); continue

        event_data = json.loads(kafka_message.value().decode('utf-8'))
        event_df = pd.DataFrame([event_data])

        try:
            event_scaled = scaler.transform(event_df[top_features])
        except KeyError as e:
            print(f"WARNING: Skipping event, missing feature: {e}"); continue

        pred_xgb = xgb_model.predict(event_scaled)[0]
        pred_rf = rf_model.predict(event_scaled)[0]
        pred_iso = 1 if iso_forest_model.predict(event_scaled)[0] == -1 else 0

        number_of_detections = int(pred_xgb + pred_rf + pred_iso)
        models_that_fired = [name for name, pred in zip(["XGBoost", "RandomForest", "IsolationForest"], [pred_xgb, pred_rf, pred_iso]) if pred == 1]

        print("-" * 60)
        print(f"Processing Event ID: {event_data.get('BlockId', 'N/A')}")

        if number_of_detections == 0:
            verdict, threat_level, reason = "normal", "none", {"reason": "All models classified as normal."}
        else:
            verdict = "anomaly"
            reason = {"reason": f"Flagged by {', '.join(models_that_fired)}"}
            if number_of_detections == 1: threat_level = "low"
            elif number_of_detections == 2: threat_level = "medium"
            else: threat_level = "high"
        
        print(f"  Verdict: {verdict.upper()} | Threat Level: {threat_level}")
        response = get_ai_agent_response(verdict, threat_level, reason)
        print(f"  AI Agent says: {response['message']}")

        anomaly_id = log_to_database(event_data, verdict, threat_level, reason, response["actions"])
        
        if "email_alert" in response["actions"] and anomaly_id:
            send_email_alert(threat_level, reason, anomaly_id)

except KeyboardInterrupt:
    print("\nShutdown signal received. Closing consumer.")
finally:
    kafka_consumer.close()