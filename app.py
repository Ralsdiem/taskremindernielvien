import streamlit as st

# 🧰 FIX: Prevent WebViewer crashes (localStorage issue)
st.markdown("""
    <script>
        try {
            window.localStorage.getItem('machineId');
        } catch (e) {
            console.warn('localStorage blocked in WebView');
            window.localStorage = {
                getItem: function() { return null; },
                setItem: function() {},
                removeItem: function() {}
            };
        }
    </script>
""", unsafe_allow_html=True)

# Continue with the rest of your imports
import pandas as pd
import plotly.graph_objects as go
import calendar
from datetime import date, datetime
import streamlit.components.v1 as components
from task_db import init_db, add_task, get_tasks, update_status, delete_task

# ========== INITIALIZE ==========
init_db()
st.set_page_config(page_title="Student Reminder System", layout="wide", page_icon="📚")

# ========== NOTIFICATION FUNCTIONS ==========
def browser_notify(title, message):
    js_code = f"""
    <script>
    if ("Notification" in window) {{
        if (Notification.permission === "granted") {{
            new Notification("{title}", {{ body: "{message}" }});
        }} else if (Notification.permission !== "denied") {{
            Notification.requestPermission().then(permission => {{
                if (permission === "granted") {{
                    new Notification("{title}", {{ body: "{message}" }});
                }}
            }});
        }}
    }} else {{
        alert("{title}: {message}");
    }}
    </script>
    """
    components.html(js_code, height=0)

def check_due_tasks(df):
    today = datetime.now().date()
    if "Due Date" not in df.columns:
        return
    df["Due Date"] = pd.to_datetime(df["Due Date"], errors="coerce")
    due_today = df[df["Due Date"].dt.date == today]

    if not due_today.empty:
        for _, task in due_today.iterrows():
            st.toast(f"📅 {task['Title']} is due today!", icon="⚠️")
            browser_notify("Task Reminder", f"{task['Title']} is due today!")

# ========== HEADER ==========
st.title("📚 Student Task Reminder")
st.caption("Amparo High School • ICT Department")

# ========== SIDEBAR ==========
st.sidebar.header("➕ Add New Task")
with st.sidebar.form("add_task_form"):
    student_name = st.text_input("Student Name")
    title = st.text_input("Task Title")
    description = st.text_area("Task Description")
    due_date = st.date_input("Due Date", date.today())
    add_submit = st.form_submit_button("Add Task")

if add_submit:
    if student_name and title:
        add_task(student_name, title, description, str(due_date))
        st.sidebar.success("✅ Task added successfully!")
    else:
        st.sidebar.warning("⚠️ Please fill in name and title fields.")

# ========== NAVIGATION ==========
tabs = st.tabs(["🏠 Home", "📅 Calendar", "✅ Completed", "📊 Stats", "⚙️ Settings"])

# ========== GET DATA ==========
tasks = get_tasks()
if tasks:
    df = pd.DataFrame(tasks, columns=["ID", "Student", "Title", "Description", "Due Date", "Status"])
else:
    df = pd.DataFrame(columns=["ID", "Student", "Title", "Description", "Due Date", "Status"])

check_due_tasks(df)

# ========== 🏠 HOME ==========
with tabs[0]:
    st.subheader("📋 All Tasks")
    filter_name = st.text_input("🔍 Filter by student name (optional)").strip()
    if filter_name:
        df = df[df["Student"].str.contains(filter_name, case=False, na=False)]

    if not df.empty:
        # Color status labels
        def color_status(status):
            if status == "Completed":
                return "🟢 Completed"
            elif status == "In Progress":
                return "🟡 In Progress"
            else:
                return "🔴 Pending"
        df["Status"] = df["Status"].apply(color_status)

        st.dataframe(df, use_container_width=True)

        # Update status
        st.markdown("### ✏️ Update Task Status")
        col1, col2 = st.columns(2)
        with col1:
            task_id = st.number_input("Task ID", min_value=1, step=1)
        with col2:
            new_status = st.selectbox("New Status", ["Pending", "In Progress", "Completed"])
        if st.button("Update Status"):
            update_status(task_id, new_status)
            st.success("✅ Status updated successfully!")

        # Delete task
        st.markdown("### 🗑️ Delete Task")
        col3, col4 = st.columns(2)
        with col3:
            del_id = st.number_input("Delete Task ID", min_value=1, step=1, key="del_task")
        with col4:
            if st.button("Delete Task"):
                delete_task(del_id)
                st.warning("🚮 Task deleted successfully!")
    else:
        st.info("No tasks found. Try adding one in the sidebar!")

# ========== 📅 CALENDAR ==========
def create_calendar(df, year=None, month=None):
    today = date.today()
    year = year or today.year
    month = month or today.month

    month_days = [d for d in calendar.Calendar(firstweekday=6).itermonthdates(year, month)]
    week_days = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]

    if not df.empty:
        df["Due Date"] = pd.to_datetime(df["Due Date"])

    day_numbers, colors = [], []
    for d in month_days:
        day_numbers.append(d.day)
        if d.month != month:
            colors.append("#1F2937")  # Dark gray for other months
        else:
            due = df[df["Due Date"].dt.date == d]
            colors.append("#22C55E" if not due.empty else "#FFFFFF")  # Green = has task

    # Reshape into columns (Plotly expects columns per weekday)
    num_weeks = len(month_days) // 7
    cell_values = [day_numbers[i::7] for i in range(7)]
    cell_colors = [colors[i::7] for i in range(7)]

    fig = go.Figure(data=[go.Table(
        header=dict(
            values=week_days,
            fill_color="#3B82F6",
            font=dict(color="white", size=14),
            align="center",
            height=30
        ),
        cells=dict(
            values=cell_values,
            fill_color=cell_colors,
            align="center",
            height=60,
            font=dict(color="black", size=16)
        )
    )])

    fig.update_layout(
        title=f"{calendar.month_name[month]} {year}",
        height=420,
        width=680,
        margin=dict(l=0, r=0, t=40, b=0),
        paper_bgcolor="#111827",  # Dark mode background
        plot_bgcolor="#111827"
    )
    return fig

with tabs[1]:
    st.subheader("🗓️ Task Calendar View")
    if not df.empty:
        year = st.number_input("Year", min_value=2020, max_value=2030, value=date.today().year)
        month = st.number_input("Month", min_value=1, max_value=12, value=date.today().month)

        fig = create_calendar(df, year, month)
        st.plotly_chart(fig, use_container_width=True)
        st.caption("🟩 = Days with due tasks")

        # Show tasks for selected date
        clicked_date = st.date_input("View tasks for date", date.today())
        selected = df[pd.to_datetime(df["Due Date"]).dt.date == clicked_date]
        if not selected.empty:
            st.markdown(f"### 📅 Tasks due on **{clicked_date.strftime('%B %d, %Y')}**:")
            st.dataframe(selected, use_container_width=True)
        else:
            st.info("No tasks due on this day.")
    else:
        st.info("No tasks yet to display on calendar.")

# ========== ✅ COMPLETED ==========
with tabs[2]:
    st.subheader("✅ Completed Tasks")
    completed = df[df["Status"].str.contains("Completed", case=False, na=False)]
    if not completed.empty:
        st.dataframe(completed, use_container_width=True)
    else:
        st.info("No completed tasks yet.")

# ========== 📊 STATS ==========
with tabs[3]:
    st.subheader("📈 Progress Statistics")
    if not df.empty:
        total = len(df)
        completed_count = sum(df["Status"].str.contains("Completed"))
        progress = (completed_count / total) * 100 if total > 0 else 0

        st.metric("Total Tasks", total)
        st.metric("Completed", completed_count)
        st.progress(progress / 100)
        st.write(f"📊 **Overall Progress:** {progress:.1f}% done!")
    else:
        st.info("No task data available yet.")

# ========== ⚙️ SETTINGS ==========
with tabs[4]:
    st.subheader("⚙️ Settings")
    st.info("Settings page placeholder — you can add themes, data reset options, or profile info here.")

st.markdown("""
<script>
setInterval(() => {
    window.location.reload();
}, 60000 * 30);  // auto refresh every 30 mins
</script>
""", unsafe_allow_html=True)
