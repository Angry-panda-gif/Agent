import os
from dotenv import load_dotenv
load_dotenv()
import json, os
from datetime import date, timedelta
from groq import Groq

client = Groq(api_key=os.environ["GROQ_API_KEY"])# reads GROQ_API_KEY from your terminal
MODEL = "openai/gpt-oss-20b"
FILE = "habits.json"

# ---- storage helpers ----
def load():
    if os.path.exists(FILE):
        with open(FILE) as f:
            return json.load(f)
    return {}

def save(data):
    with open(FILE, "w") as f:
        json.dump(data, f, indent=2)

def streak(days):
    d, s = date.today(), 0
    if d.isoformat() not in days:      # not done yet today? streak counts from yesterday
        d -= timedelta(days=1)
    while d.isoformat() in days:
        s += 1
        d -= timedelta(days=1)
    return s

# ---- the ONE tool ----
def manage_habits(action, habit=""):
    data = load()
    habit = habit.strip().lower()
    today = date.today().isoformat()

    if action == "add":
        data.setdefault(habit, [])
        save(data)
        return f"Added habit '{habit}'"
    if action == "check_in":
        if habit not in data:
            return f"Error: no habit called '{habit}'. Add it first."
        if today not in data[habit]:
            data[habit].append(today)
        save(data)
        return f"Checked in '{habit}' for {today}. Streak: {streak(data[habit])}"
    if action == "status":
        if not data:
            return "No habits yet."
        return json.dumps({h: {"streak": streak(d), "done_today": today in d, "total_days": len(d)}
                           for h, d in data.items()})
    return "Error: unknown action"
def get_pending():
    data = load()
    today = date.today().isoformat()
    pending = [h for h, days in data.items() if today not in days]
    return json.dumps({"today": today, "pending": pending})
tools = [{
    "type": "function",
    "function": {
        "name": "manage_habits",
        "description": "Add a habit, check in a habit as done today, or show the status (streaks) of all habits.",
        "parameters": {
            "type": "object",
            "properties": {
                "action": {"type": "string", "enum": ["add", "check_in", "status"]},
                "habit": {"type": "string", "description": "Habit name, e.g. 'reading'. Not needed for status."},
            },
            "required": ["action"],
        },
    },
    },
    {
    "type": "function",
    "function": {
        "name": "get_pending",
        "description": "Get today's date and the habits not yet checked in today.",
        "parameters": {"type": "object", "properties": {}},
    },
},
{
    "type": "function",
    "function": {
        "name": "weekly_summary",
        "description": "Summarize how many of the last 7 days each habit was completed. Use for questions about the past week, progress or how I did.",
        "parameters": {"type": "object", "properties": {}},
    },
}
]

def weekly_summary():
    data = load()
    if not data:
        return "No habits yet."
    week = {(date.today() - timedelta(days=i)).isoformat() for i in range(7)}
    summary = {}
    for h, days in data.items():
        done = len(week & set(days))
        summary[h] = {"days_done_last_7": done, "percent": round(done / 7 * 100)}
    return json.dumps(summary)
    TOOLS = {"manage_habits": manage_habits, "weekly_summary": weekly_summary}
messages = [{"role": "system", "content":
    f"You are a friendly habit-tracking assistant. Today is {date.today().isoformat()}. "
    "Always use the manage_habits tool to add, check in, or report habits. Never guess streaks."}]

# ---- the agent loop ----
while True:
    question = input("You: ")
    if question.lower() in ("quit", "exit"):
        break
    messages.append({"role": "user", "content": question})

    while True:
        response = client.chat.completions.create(model=MODEL, messages=messages, tools=tools)
        msg = response.choices[0].message
        messages.append(msg)

        if not msg.tool_calls:
            print("Agent:", msg.content)
            break
            messages.append({"role": "tool", "tool_call_id": call.id, "content": str(result)})