import sqlite3

def init_db():
    conn = sqlite3.connect("tasks.db")
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    student_name TEXT,
                    title TEXT,
                    description TEXT,
                    due_date TEXT,
                    status TEXT DEFAULT "Pending"
                )''')
    conn.commit()
    conn.close()

# -----------------------------
# Add Task
# -----------------------------
def add_task(student_name, title, description, due_date):
    conn = sqlite3.connect("tasks.db")
    c = conn.cursor()
    c.execute("INSERT INTO tasks (student_name, title, description, due_date) VALUES (?, ?, ?, ?)",
              (student_name, title, description, due_date))
    conn.commit()
    conn.close()

# -----------------------------
# Get Tasks
# -----------------------------
def get_tasks(student_name=None):
    conn = sqlite3.connect("tasks.db")
    c = conn.cursor()
    if student_name:
        c.execute("SELECT * FROM tasks WHERE student_name = ?", (student_name,))
    else:
        c.execute("SELECT * FROM tasks")
    data = c.fetchall()
    conn.close()
    return data

# -----------------------------
# Update Status
# -----------------------------
def update_status(task_id, new_status):
    conn = sqlite3.connect("tasks.db")
    c = conn.cursor()
    c.execute("UPDATE tasks SET status = ? WHERE id = ?", (new_status, task_id))
    conn.commit()
    conn.close()

# -----------------------------
# Delete Task + Auto Renumber
# -----------------------------
def delete_task(task_id):
    conn = sqlite3.connect("tasks.db")
    c = conn.cursor()
    c.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
    conn.commit()
    conn.close()
    renumber_ids()  # 👈 Automatically reorder IDs after deleting

# -----------------------------
# Renumber IDs
# -----------------------------
def renumber_ids():
    conn = sqlite3.connect("tasks.db")
    c = conn.cursor()
    c.execute("SELECT * FROM tasks ORDER BY id")
    rows = c.fetchall()

    # Reset AUTOINCREMENT counter
    c.execute("DELETE FROM sqlite_sequence WHERE name='tasks'")

    # Wipe table and reinsert in order
    c.execute("DELETE FROM tasks")

    new_id = 1
    for row in rows:
        c.execute('''
            INSERT INTO tasks (id, student_name, title, description, due_date, status)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (new_id, row[1], row[2], row[3], row[4], row[5]))
        new_id += 1

    conn.commit()
    conn.close()
