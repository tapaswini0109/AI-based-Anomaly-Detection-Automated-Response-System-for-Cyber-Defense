import streamlit as st
import os
import pandas as pd
from supabase import create_client
from dotenv import load_dotenv
import datetime
import time
import plotly.graph_objects as go
from streamlit.components.v1 import html
import smtplib 
from email.message import EmailMessage 

load_dotenv()

def send_recovery_email():
    """Sends the allowed usernames and passwords to the designated recipient email."""
    SENDER = os.getenv("SENDER_EMAIL")
    PASSWORD = os.getenv("SENDER_PASSWORD")
    RECIPIENT = os.getenv("RECIPIENT_EMAIL")
    USERNAMES = os.getenv("ALLOWED_USERNAMES")
    PASSWORDS = os.getenv("ALLOWED_PASSWORDS") # Fetch passwords too

    if not all([SENDER, PASSWORD, RECIPIENT, USERNAMES, PASSWORDS]):
        st.error("Email credentials or dashboard credentials are not fully configured in the .env file.")
        return

    # Format the credentials for the email body
    credentials_text = "Allowed Usernames:\n" + "\n".join(USERNAMES.split(','))
    credentials_text += "\n\nCorresponding Passwords:\n" + "\n".join(PASSWORDS.split(','))
    
    # Basic security warning
    credentials_text += "\n\n--- IMPORTANT: Keep these credentials secure. ---"

    msg = EmailMessage()
    msg['Subject'] = "Dashboard Username/Password Recovery"
    msg['From'] = SENDER
    msg['To'] = RECIPIENT
    msg.set_content(f"You requested the login credentials for the AI Anomaly Dashboard.\n\n{credentials_text}\n\n- Automated System")

    try:
        with smtplib.SMTP_SSL('smtp.gmail.com', 465) as smtp:
            smtp.login(SENDER, PASSWORD)
            smtp.send_message(msg)
        st.success(f"Login credentials have been sent to {RECIPIENT}")
    except Exception as e:
        st.error(f"Failed to send email: {e}")


#Login Function 
def check_login():
    """Validates credentials against .env file."""
    try:
        allowed_usernames = os.getenv("ALLOWED_USERNAMES", "").split(',')
        allowed_passwords = os.getenv("ALLOWED_PASSWORDS", "").split(',')
        if not allowed_usernames or not allowed_passwords or len(allowed_usernames) != len(allowed_passwords):
            st.error("Username/Password configuration error in .env file.")
            return False
    except Exception as e:
        st.error(f"Error loading credentials: {e}"); return False

    if st.session_state.get("logged_in"): return True

    with st.form("login_form"):
        st.subheader("Dashboard Login")
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        col1, col2 = st.columns([1, 1]) # Columns for buttons
        with col1:
            submitted = st.form_submit_button("Login", use_container_width=True)
        with col2:
            # --- NEW: Forgot Credentials Button ---
            forgot_clicked = st.form_submit_button("Forgot Username/Password?", use_container_width=True)

        if submitted:
            try:
                user_index = allowed_usernames.index(username)
                if allowed_passwords[user_index] == password:
                    st.session_state["logged_in"] = True
                    st.rerun()
                else:
                    st.error("Incorrect username or password.")
            except ValueError:
                st.error("Incorrect username or password.")
            return False

        # Handle Forgot Credentials Click 
        if forgot_clicked:
            send_recovery_email()
            # We don't return False here, just show the message and keep the form visible
            st.info("Recovery email sent successfully. Please check your inbox.")

    if not st.session_state.get("logged_in"): return False


#Auto-Refresh Component 
def auto_refresh(interval_sec=60):
    """Injects a meta refresh tag to reload the page automatically."""
    st.html(f"<meta http-equiv='refresh' content='{interval_sec}'>")

if check_login():

    # Load Supabase config and connect
    SUPABASE_URL = os.getenv("SUPABASE_URL")
    SUPABASE_KEY = os.getenv("SUPABASE_KEY")
    supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

    # Initialize session state for notifications
    if 'known_high_threats' not in st.session_state:
        st.session_state.known_high_threats = set()

    # Set page config (only once per session)
    if 'page_config_set' not in st.session_state:
        st.set_page_config(page_title="AI Anomaly Dashboard", layout="wide")
        st.session_state['page_config_set'] = True

    st.title("AI Anomaly Monitoring Dashboard")
    st.markdown("This dashboard automatically refreshes to show the latest system events and threats.")

    # Sidebar Filters
    st.sidebar.header("Filters")
    date_filter = st.sidebar.date_input("Show events from this date...", value=datetime.date.today())
    time_filter = st.sidebar.time_input("...and this time onwards", value=datetime.time(0, 0))
    start_datetime_filter = datetime.datetime.combine(date_filter, time_filter)

    # Data Fetching & Styling
    def fetch_data_from_supabase(start_datetime):
        query = supabase.table("anomaly_results").select("id, final_verdict, reason, threat_level, event_id, created_at").execute()
        records = []
        for item in query.data:
            logged_at = pd.to_datetime(item["created_at"]).tz_localize(None)
            if logged_at < start_datetime: continue
            records.append({
                "Anomaly ID": item.get("id"), "Verdict": item.get("final_verdict"),
                "Threat Level": item.get("threat_level", "none"), "Reason": (item.get("reason", {}) or {}).get("reason", "N/A"),
                "Logged At": logged_at
            })
        df = pd.DataFrame(records)
        if not df.empty: df = df.sort_values(by="Logged At", ascending=False)
        return df

    def style_threat_levels(row):
        level = row['Threat Level']
        if level == 'high': color, text_color = '#ff4d4d', 'white'
        elif level == 'medium': color, text_color = '#ffc107', 'black'
        elif level == 'low': color, text_color = '#fffacd', 'black'
        else: color, text_color = '', ''
        return [f'background-color: {color}; color: {text_color}'] * len(row)

    # Main App Display 
    main_df = fetch_data_from_supabase(start_datetime_filter)

    # Toast Notification Logic
    if not main_df.empty:
        current_high_threats = set(main_df[main_df['Threat Level'] == 'high']['Anomaly ID'])
        if 'known_high_threats' in st.session_state:
            new_high_threats = current_high_threats - st.session_state.known_high_threats
            if new_high_threats:
                st.toast('🚨 NEW SEVERE ANOMALY DETECTED!', icon='🔥')
                st.session_state.known_high_threats = current_high_threats
        else: st.session_state.known_high_threats = current_high_threats

    if main_df.empty:
        st.info("No events found for the selected date and time. Waiting for new data...")
    else:
        st.subheader("Detailed Event Log")
        tab_all, tab_high, tab_medium, tab_low = st.tabs(["All Events", "🔥 High Threats", "⚠️ Medium Threats", "🟡 Low Threats"])
        with tab_all: st.dataframe(main_df.style.apply(style_threat_levels, axis=1), use_container_width=True)
        with tab_high: st.dataframe(main_df[main_df['Threat Level'] == 'high'].style.apply(style_threat_levels, axis=1), use_container_width=True)
        with tab_medium: st.dataframe(main_df[main_df['Threat Level'] == 'medium'].style.apply(style_threat_levels, axis=1), use_container_width=True)
        with tab_low: st.dataframe(main_df[main_df['Threat Level'] == 'low'].style.apply(style_threat_levels, axis=1), use_container_width=True)

        st.markdown("---")
        anomalies_only_df = main_df[main_df['Verdict'] == 'anomaly'].copy()

        if not anomalies_only_df.empty:
            col1, col2 = st.columns([1.5, 2])
            with col1:
                st.subheader("System Status")
                high_threats = len(anomalies_only_df[anomalies_only_df['Threat Level'] == 'high'])
                medium_threats = len(anomalies_only_df[anomalies_only_df['Threat Level'] == 'medium'])
                st.metric(label="Total Anomalies Today", value=len(anomalies_only_df))
                st.metric(label="🔥 High-Level Threats", value=high_threats)
                st.metric(label="⚠️ Medium-Level Threats", value=medium_threats)
                gauge_value = 0
                if high_threats > 0: gauge_value = 100
                elif medium_threats > 0: gauge_value = 66
                elif not anomalies_only_df.empty: gauge_value = 33
                fig_gauge = go.Figure(go.Indicator(mode="gauge+number", value=gauge_value, title={'text': "Current Threat Gauge"}, gauge={'axis': {'range': [None, 100]}, 'bar': {'color': "black"}, 'steps': [{'range': [0, 35], 'color': "lightgreen"}, {'range': [35, 70], 'color': "gold"}, {'range': [70, 100], 'color': "#ff4d4d"}]}))
                fig_gauge.update_layout(height=250, margin=dict(l=10, r=10, t=60, b=10))
                st.plotly_chart(fig_gauge, use_container_width=True, key="threat_gauge")
            with col2:
                st.subheader("Recent Anomaly Alerts")
                threat_to_emoji = {"high": "🔥", "medium": "⚠️", "low": "🟡"}
                recent_anomalies = anomalies_only_df.head(10)
                for index, row in recent_anomalies.iterrows():
                    emoji = threat_to_emoji.get(row["Threat Level"], "❓")
                    time_ago = (datetime.datetime.now() - row["Logged At"]).total_seconds()
                    if time_ago < 60: time_str = f"{int(time_ago)} seconds ago"
                    elif time_ago < 3600: time_str = f"{int(time_ago/60)} minutes ago"
                    else: time_str = f"{int(time_ago/3600)} hours ago"
                    st.markdown(f"""
                    <div style="border-left: 5px solid {'#ff4d4d' if row['Threat Level'] == 'high' else 'gold'}; padding: 10px; border-radius: 5px; background-color: #262730; margin-bottom: 10px;">
                        <span style="font-size: 1.5em; margin-right: 10px;">{emoji}</span>
                        <span><strong>{row['Reason']}</strong> - <em>{time_str}</em></span>
                    </div>
                    """, unsafe_allow_html=True)
        else:
            st.success("No anomalies detected in this time frame. System is clear!")

    auto_refresh(interval_sec=5)