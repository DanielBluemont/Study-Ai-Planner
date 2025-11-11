import streamlit as st
from datetime import datetime
import json, os, smtplib, time
from email.mime.text import MIMEText
from dotenv import load_dotenv

# ---------- CONFIG ----------
st.set_page_config(page_title="🎓 Study Planner AI MVP", layout="wide")

# ---------- ENVIRONMENT VARIABLES ----------
# Use st.secrets on Streamlit Cloud, otherwise fallback to local .env
if "SENDER_EMAIL" in st.secrets:
    SENDER_EMAIL = st.secrets["SENDER_EMAIL"]
    SENDER_PASS = st.secrets["APP_PASSWORD"]
else:
    load_dotenv()
    SENDER_EMAIL = os.getenv("SENDER_EMAIL")
    SENDER_PASS = os.getenv("APP_PASSWORD")

USER_FILE = "user_data.json"

# ---------- DATA STORAGE ----------
def load_data():
    if not os.path.exists(USER_FILE):
        return {"profile": {"name": "", "email": ""}, "tasks": [], "points": 0}
    with open(USER_FILE, "r") as f:
        return json.load(f)

def save_data(data):
    with open(USER_FILE, "w") as f:
        json.dump(data, f, indent=2)

data = load_data()

# ---------- EMAIL FUNCTION ----------
def send_email(to_email, subject, message):
    try:
        msg = MIMEText(message)
        msg["Subject"] = subject
        msg["From"] = SENDER_EMAIL
        msg["To"] = to_email
        server = smtplib.SMTP("smtp.gmail.com", 587)
        server.starttls()
        server.login(SENDER_EMAIL, SENDER_PASS)
        server.send_message(msg)
        server.quit()
        return True
    except Exception as e:
        st.error(f"Email send failed: {e}")
        return False

# ---------- NAVIGATION ----------
pages = ["Dashboard", "Planner", "Profile"]
selected_page = st.selectbox("📚 Navigation", pages, index=0, format_func=lambda x: f"• {x}")

# ---------- PROFILE PAGE ----------
if selected_page == "Profile":
    st.markdown("<h2 style='text-align:center; color:#4B8BBE;'>👤 User Profile</h2>", unsafe_allow_html=True)
    st.info("Your profile is saved locally and persists after reload.")

    name = st.text_input("Name", data["profile"]["name"])
    email = st.text_input("Email", data["profile"]["email"])

    if st.button("💾 Save Profile"):
        data["profile"]["name"] = name
        data["profile"]["email"] = email
        save_data(data)
        st.success("Profile saved successfully!")

    st.markdown("---")
    col1, col2 = st.columns(2)
    col1.metric("Total Points", data["points"])
    level = data["points"] // 100 + 1
    col2.metric("Level", level)

# ---------- PLANNER PAGE ----------
elif selected_page == "Planner":
    st.markdown("<h2 style='text-align:center; color:#4B8BBE;'>📅 Study Planner</h2>", unsafe_allow_html=True)
    st.write("Organize your tasks, get reminders, and earn points for staying productive!")

    col1, col2 = st.columns([2,1])
    with col1:
        title = st.text_input("Task Title", placeholder="e.g., Read Chapter 5")
        desc = st.text_area("Task Description", placeholder="Optional description...")
    with col2:
        date = st.date_input("Date")
        time_input = st.text_input("Time (HH:MM:SS)", "14:00:00")

    if st.button("➕ Add Task"):
        if not title or not data["profile"]["email"]:
            st.error("Provide a title and ensure your profile has an email.")
        else:
            try:
                dt = datetime.combine(date, datetime.strptime(time_input, "%H:%M:%S").time())
                if dt < datetime.now():
                    st.error("Time cannot be in the past.")
                else:
                    task = {"title": title, "desc": desc, "datetime": dt.strftime("%Y-%m-%d %H:%M:%S"), "completed": False}
                    data["tasks"].append(task)
                    save_data(data)
                    st.success(f"Task '{title}' scheduled for {dt}")
            except:
                st.error("Invalid time format. Use HH:MM:SS")

    st.markdown("## 📝 Your Tasks")
    if data["tasks"]:
        for idx, t in enumerate(data["tasks"]):
            due = datetime.strptime(t["datetime"], "%Y-%m-%d %H:%M:%S")
            status_color = "#4CAF50" if t["completed"] else "#FFC107" if due >= datetime.now() else "#F44336"

            with st.container():
                st.markdown(f"<div style='background-color:{status_color}; padding:10px; border-radius:10px;'>"
                            f"<strong>{t['title']}</strong> — {due.strftime('%Y-%m-%d %H:%M')}<br>"
                            f"{t['desc']}</div>", unsafe_allow_html=True)

                col1, col2, col3 = st.columns([1,1,1])
                with col1:
                    if not t["completed"] and st.button("✅ Mark Complete", key=f"done_{idx}"):
                        t["completed"] = True
                        data["points"] += 20
                        save_data(data)
                        st.toast(f"🎉 You earned 20 points for completing '{t['title']}'!")
                with col2:
                    if st.button("🗑️ Delete", key=f"del_{idx}"):
                        data["tasks"].pop(idx)
                        save_data(data)
                        st.rerun()
                with col3:
                    if st.button("✉️ Send Reminder Now", key=f"email_{idx}"):
                        send_email(
                            data["profile"]["email"],
                            f"Study Reminder: {t['title']}",
                            f"Hey {data['profile']['name']}, it's time for your task: {t['title']}"
                        )

    else:
        st.info("No tasks yet. Add one above!")

# ---------- DASHBOARD PAGE ----------
elif selected_page == "Dashboard":
    st.markdown("<h2 style='text-align:center; color:#4B8BBE;'>📊 Productivity Dashboard</h2>", unsafe_allow_html=True)
    total = len(data["tasks"])
    completed = len([t for t in data["tasks"] if t["completed"]])
    missed = len([t for t in data["tasks"] if not t["completed"] and datetime.strptime(t["datetime"], "%Y-%m-%d %H:%M:%S") < datetime.now()])
    points = data["points"]

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total Tasks", total)
    col2.metric("Completed", completed)
    col3.metric("Missed", missed)
    col4.metric("Total Points", points)

    st.markdown("---")
    st.subheader("📈 Progress")
    progress = completed / total if total > 0 else 0
    st.progress(progress)

    st.markdown("---")
    st.subheader("🏆 Achievements & Levels")
    level = points // 100 + 1
    st.info(f"Current Level: {level}")

    badges = []
    if completed >= 5:
        badges.append("🧠 Consistency Badge: 5 tasks completed")
    if completed >= 10:
        badges.append("🔥 Productivity Badge: 10 tasks completed")
    if missed == 0 and total > 0:
        badges.append("🌟 Perfect Planner: No missed tasks")
    if points >= 100:
        badges.append("🚀 Level 2 Unlocked")
    if points >= 200:
        badges.append("🎯 Level 3 Unlocked")

    if badges:
        for b in badges:
            st.success(b)
    else:
        st.info("Keep completing tasks to earn badges and level up!")
