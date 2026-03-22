import streamlit as st
import pandas as pd
from datetime import datetime
import os

st.set_page_config(page_title="Smart School Communication System", layout="wide")

st.title("📘 Smart School Communication System")
st.write("Privacy-Based Messaging + Smart Filtering System")

DATA_FILE = "updated_student_dataset.csv"
LOG_FILE = "message_log.csv"
STATUS_LOG_FILE = "status_update_log.csv"


@st.cache_data
def load_data():
    return pd.read_csv(DATA_FILE)


def save_data(df):
    df.to_csv(DATA_FILE, index=False)
    st.cache_data.clear()


df = load_data()

# Clean important columns
df["roll_no"] = df["roll_no"].astype(str).str.strip().str.replace(".0", "", regex=False)
df["student_status"] = df["student_status"].astype(str).str.strip()

# -------------------------------
# Sidebar Filters
# -------------------------------
st.sidebar.header("🔍 Filter Students")

class_options = ["All"] + sorted(df["class"].astype(str).unique().tolist())
section_options = ["All"] + sorted(df["section"].astype(str).unique().tolist())
status_options = ["All"] + sorted(df["student_status"].astype(str).unique().tolist())

selected_class = st.sidebar.selectbox("Select Class", class_options)
selected_section = st.sidebar.selectbox("Select Section", section_options)
selected_status = st.sidebar.selectbox("Select Student Status", status_options)

roll_search = st.sidebar.text_input("Enter Roll No (optional)")

filtered_df = df.copy()

if selected_class != "All":
    filtered_df = filtered_df[filtered_df["class"].astype(str) == selected_class]

if selected_section != "All":
    filtered_df = filtered_df[filtered_df["section"].astype(str) == selected_section]

if selected_status != "All":
    filtered_df = filtered_df[filtered_df["student_status"].astype(str) == selected_status]

if roll_search.strip():
    roll_search_clean = roll_search.strip().replace(".0", "")
    filtered_df = filtered_df[
        filtered_df["roll_no"].astype(str).str.contains(roll_search_clean, case=False, na=False)
    ]

# -------------------------------
# Display (Privacy)
# -------------------------------
display_df = filtered_df[["roll_no", "name", "class", "section", "student_status"]]

st.subheader("🎯 Filtered Student List")
st.dataframe(display_df, width="stretch")
st.info(f"Total selected students: {len(filtered_df)}")

# -------------------------------
# Send Message
# -------------------------------
st.subheader("✉️ Send Message")

teacher_name = st.text_input("Teacher Name")
teacher_id = st.text_input("Teacher ID / Subject")
message_type = st.selectbox("Message Type", ["Homework", "Holiday", "Exam", "General"])
message_text = st.text_area("Enter Message")

st.caption("Absent & Leave students-ku message pogathu")

# -------------------------------
# Multi Manual Update
# -------------------------------
st.subheader("📝 Manual Status Update")

update_teacher_name = st.text_input("Update Teacher Name")
update_teacher_id = st.text_input("Update Teacher ID")

num_updates = st.number_input("Enter Number of Updates", 1, 50, 1)

updates = []

for i in range(int(num_updates)):
    col1, col2 = st.columns(2)

    with col1:
        r = st.text_input(f"Roll No {i+1}", key=f"r{i}")
    with col2:
        s = st.selectbox(f"Status {i+1}", ["Present", "Absent", "Leave"], key=f"s{i}")

    updates.append((r, s))

if st.button("Update Status"):
    if update_teacher_name == "" or update_teacher_id == "":
        st.warning("Fill teacher details")
    else:
        df_edit = pd.read_csv(DATA_FILE)
        df_edit["roll_no"] = df_edit["roll_no"].astype(str).str.strip().str.replace(".0", "", regex=False)
        df_edit["student_status"] = df_edit["student_status"].astype(str).str.strip()

        logs = []
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        updated_count = 0
        invalid_rolls = []

        for r, s in updates:
            r = str(r).strip().replace(".0", "")
            if r == "":
                continue

            mask = df_edit["roll_no"] == r

            if mask.any():
                old = df_edit.loc[mask, "student_status"].values[0]
                name = df_edit.loc[mask, "name"].values[0]

                df_edit.loc[mask, "student_status"] = s
                updated_count += 1

                logs.append({
                    "time": now,
                    "teacher": update_teacher_name,
                    "roll_no": r,
                    "name": name,
                    "old": old,
                    "new": s
                })
            else:
                invalid_rolls.append(r)

        save_data(df_edit)

        if logs:
            new = pd.DataFrame(logs)
            if os.path.exists(STATUS_LOG_FILE):
                try:
                    old = pd.read_csv(STATUS_LOG_FILE)
                    new = pd.concat([old, new], ignore_index=True)
                except Exception:
                    pass
            new.to_csv(STATUS_LOG_FILE, index=False)

        if updated_count > 0:
            st.success(f"{updated_count} status updated successfully")
        if invalid_rolls:
            st.error(f"Invalid Roll Numbers: {', '.join(invalid_rolls)}")
        if updated_count == 0 and not invalid_rolls:
            st.warning("No updates were made.")

# -------------------------------
# Send Message Logic
# -------------------------------
if st.button("Send Message"):
    if teacher_name == "" or teacher_id == "" or message_text == "":
        st.warning("Fill all fields")
    else:
        send_df = filtered_df[
            filtered_df["student_status"].str.lower() == "present"
        ]

        if len(send_df) == 0:
            st.warning("No Present students")
        else:
            now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            data = []
            for _, row in send_df.iterrows():
                data.append({
                    "date_time": now,
                    "teacher_name": teacher_name,
                    "teacher_id": teacher_id,
                    "roll_no": row["roll_no"],
                    "student_name": row["name"],
                    "message_type": message_type,
                    "message_text": message_text
                })

            new_log = pd.DataFrame(data)

            if os.path.exists(LOG_FILE):
                try:
                    old = pd.read_csv(LOG_FILE)
                    required_cols = ["date_time", "teacher_name", "teacher_id", "roll_no", "student_name", "message_type", "message_text"]
                    if all(col in old.columns for col in required_cols):
                        new_log = pd.concat([old, new_log], ignore_index=True)
                except Exception:
                    pass

            new_log.to_csv(LOG_FILE, index=False)

            st.success(f"Message sent to {len(send_df)} students")

# -------------------------------
# Recent Message (SAFE)
# -------------------------------
st.subheader("📨 Recent Message")

if os.path.exists(LOG_FILE):
    logs = pd.read_csv(LOG_FILE)

    if "date_time" in logs.columns and not logs.empty:
        latest = logs["date_time"].max()
        latest_logs = logs[logs["date_time"] == latest]

        teacher_col = "teacher_name" if "teacher_name" in latest_logs.columns else "teacher"
        message_col = "message_text" if "message_text" in latest_logs.columns else "message"

        teacher_value = latest_logs.iloc[0][teacher_col] if teacher_col in latest_logs.columns else "N/A"
        message_value = latest_logs.iloc[0][message_col] if message_col in latest_logs.columns else "N/A"

        st.write(f"**Time:** {latest}")
        st.write(f"**Teacher:** {teacher_value}")
        st.write(f"**Message:** {message_value}")
        st.write(f"**Count:** {len(latest_logs)}")
    else:
        st.info("No valid recent message yet")
else:
    st.info("No message log found")

# -------------------------------
# Full Logs
# -------------------------------
st.subheader("📂 Full Logs")

if os.path.exists(LOG_FILE):
    st.dataframe(pd.read_csv(LOG_FILE), width="stretch")
else:
    st.info("No logs")

# -------------------------------
# Status Logs
# -------------------------------
st.subheader("📋 Status Update Logs")

if os.path.exists(STATUS_LOG_FILE):
    st.dataframe(pd.read_csv(STATUS_LOG_FILE), width="stretch")
else:
    st.info("No status logs")