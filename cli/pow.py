import argparse
import requests
import json
import os
import sys
from datetime import datetime

BACKEND_URL = "http://localhost:8000"
CONFIG_DIR = os.path.expanduser("~/.pow")
SESSION_FILE = os.path.join(CONFIG_DIR, "session.json")

def ensure_config_dir():
    if not os.path.exists(CONFIG_DIR):
        os.makedirs(CONFIG_DIR)

def load_session():
    if os.path.exists(SESSION_FILE):
        with open(SESSION_FILE, "r") as f:
            return json.load(f)
    return None

def save_session(session_data):
    ensure_config_dir()
    with open(SESSION_FILE, "w") as f:
        json.dump(session_data, f)

def clear_session():
    if os.path.exists(SESSION_FILE):
        os.remove(SESSION_FILE)

def get_user():
    session = load_session()
    if session and "user" in session:
        return session["user"]
    user = input("Enter your username: ").strip()
    if not user:
        print("Username is required.")
        sys.exit(1)
    return user

def start(args):
    user = get_user()
    response = requests.post(f"{BACKEND_URL}/sessions", json={"name": args.name, "user": user})
    if response.status_code == 200:
        session_data = response.json()
        save_session(session_data)
        print(f"Session started: {session_data['name']} (ID: {session_data['id']})")
    else:
        print(f"Error starting session: {response.text}")

def log(args):
    session = load_session()
    if not session:
        print("No active session. Start one with 'pow start \"name\"'")
        return
    
    response = requests.post(f"{BACKEND_URL}/sessions/{session['id']}/logs", json={"text": args.message})
    if response.status_code == 200:
        print(f"Logged: {args.message}")
    else:
        print(f"Error logging: {response.text}")

def status(args):
    session = load_session()
    if not session:
        print("No active session.")
        return
    
    response = requests.get(f"{BACKEND_URL}/sessions/{session['id']}")
    if response.status_code == 200:
        data = response.json()
        s = data["session"]
        logs = data["logs"]
        print(f"Active Session: {s['name']} (ID: {s['id']})")
        print(f"User: {s['user']}")
        print(f"Started: {s['started_at']}")
        print(f"Logs ({len(logs)}):")
        for l in logs:
            print(f"  [{l['timestamp']}] {l['text']}")
    else:
        print(f"Error getting status: {response.text}")

def end(args):
    session = load_session()
    if not session:
        print("No active session.")
        return
    
    response = requests.post(f"{BACKEND_URL}/sessions/{session['id']}/end")
    if response.status_code == 200:
        data = response.json()
        print(f"Session ended: {data['session']['name']}")
        print(f"Final logs: {len(data['logs'])}")
        clear_session()
    else:
        print(f"Error ending session: {response.text}")

def export(args):
    session = load_session()
    session_id = args.id
    if not session_id:
        if session:
            session_id = session["id"]
        else:
            print("No active session and no ID provided.")
            return

    response = requests.post(f"{BACKEND_URL}/sessions/export", json={"session_id": session_id})
    if response.status_code == 200:
        filename = f"pow_export_{session_id}.json"
        with open(filename, "w") as f:
            json.dump(response.json(), f, indent=2)
        print(f"Exported session {session_id} to {filename}")
    else:
        print(f"Error exporting: {response.text}")

def merge(args):
    exports = []
    for file_path in args.files:
        try:
            with open(file_path, "r") as f:
                exports.append(json.load(f))
        except Exception as e:
            print(f"Error reading {file_path}: {e}")
            return

    response = requests.post(f"{BACKEND_URL}/merge", json={"exports": exports})
    if response.status_code == 200:
        data = response.json()
        print("\n--- Merged Logs ---")
        for log in data["merged_logs"]:
            print(f"[{log['timestamp']}] {log['user']}: {log['text']}")
        
        print("\n--- User Stats ---")
        for user, stats in data["user_stats"].items():
            time_spent = stats['time_spent_seconds'] / 3600
            print(f"User: {user}")
            print(f"  Logs: {stats['log_count']}")
            print(f"  Sessions: {stats['session_count']}")
            print(f"  Time Spent: {time_spent:.2f} hours")
    else:
        print(f"Error merging: {response.text}")

def main():
    parser = argparse.ArgumentParser(description="POW - Proof of Work CLI")
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Start
    p_start = subparsers.add_parser("start", help="Start a new session")
    p_start.add_argument("name", help="Session name")

    # Log
    p_log = subparsers.add_parser("log", help="Add a log entry")
    p_log.add_argument("message", help="Log message")

    # End
    subparsers.add_parser("end", help="End active session")

    # Status
    subparsers.add_parser("status", help="Show active session status")

    # Export
    p_export = subparsers.add_parser("export", help="Export session to JSON")
    p_export.add_argument("--id", type=int, help="Session ID (defaults to active session)")

    # Merge
    p_merge = subparsers.add_parser("merge", help="Merge multiple JSON exports")
    p_merge.add_argument("files", nargs="+", help="JSON export files")

    args = parser.parse_args()

    if args.command == "start":
        start(args)
    elif args.command == "log":
        log(args)
    elif args.command == "end":
        end(args)
    elif args.command == "status":
        status(args)
    elif args.command == "export":
        export(args)
    elif args.command == "merge":
        merge(args)
    else:
        parser.print_help()

if __name__ == "__main__":
    main()
