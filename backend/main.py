from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from datetime import datetime
from typing import List, Optional
import db

app = FastAPI()

class SessionCreate(BaseModel):
    name: str
    user: str

class LogCreate(BaseModel):
    text: str

class ExportRequest(BaseModel):
    session_id: int

class MergeRequest(BaseModel):
    exports: List[dict]

@app.on_event("startup")
def startup():
    db.init_db()

@app.post("/sessions")
def create_session(session: SessionCreate):
    started_at = datetime.utcnow().isoformat()
    with db.get_db() as conn:
        cursor = conn.execute(
            "INSERT INTO sessions (name, user, started_at) VALUES (?, ?, ?)",
            (session.name, session.user, started_at)
        )
        session_id = cursor.lastrowid
        conn.commit()
    return {"id": session_id, "name": session.name, "user": session.user, "started_at": started_at}

@app.post("/sessions/{session_id}/logs")
def add_log(session_id: int, log: LogCreate):
    timestamp = datetime.utcnow().isoformat()
    with db.get_db() as conn:
        # Verify session exists
        session = conn.execute("SELECT id FROM sessions WHERE id = ?", (session_id,)).fetchone()
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        conn.execute(
            "INSERT INTO logs (session_id, text, timestamp) VALUES (?, ?, ?)",
            (session_id, log.text, timestamp)
        )
        conn.commit()
    return {"status": "success", "timestamp": timestamp}

@app.post("/sessions/{session_id}/end")
def end_session(session_id: int):
    ended_at = datetime.utcnow().isoformat()
    with db.get_db() as conn:
        conn.execute("UPDATE sessions SET ended_at = ? WHERE id = ?", (ended_at, session_id))
        conn.commit()
        
        session = conn.execute("SELECT * FROM sessions WHERE id = ?", (session_id,)).fetchone()
        logs = conn.execute("SELECT * FROM logs WHERE session_id = ? ORDER BY timestamp", (session_id,)).fetchall()
        
    return {
        "session": dict(session),
        "logs": [dict(log) for log in logs]
    }

@app.get("/sessions/{session_id}")
def get_session(session_id: int):
    with db.get_db() as conn:
        session = conn.execute("SELECT * FROM sessions WHERE id = ?", (session_id,)).fetchone()
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        logs = conn.execute("SELECT * FROM logs WHERE session_id = ? ORDER BY timestamp", (session_id,)).fetchall()
        
    return {
        "session": dict(session),
        "logs": [dict(log) for log in logs]
    }

@app.post("/sessions/export")
def export_session(req: ExportRequest):
    with db.get_db() as conn:
        session = conn.execute("SELECT * FROM sessions WHERE id = ?", (req.session_id,)).fetchone()
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        logs = conn.execute("SELECT * FROM logs WHERE session_id = ? ORDER BY timestamp", (req.session_id,)).fetchall()
        
    return {
        "session": dict(session),
        "logs": [dict(log) for log in logs]
    }

@app.post("/merge")
def merge_sessions(req: MergeRequest):
    all_logs = []
    user_stats = {}

    for export in req.exports:
        session = export.get("session", {})
        user = session.get("user", "unknown")
        logs = export.get("logs", [])
        
        if user not in user_stats:
            user_stats[user] = {"log_count": 0, "time_spent_seconds": 0, "session_count": 0}
        
        user_stats[user]["log_count"] += len(logs)
        user_stats[user]["session_count"] += 1
        
        # Calculate time spent if possible
        if session.get("started_at") and session.get("ended_at"):
            start = datetime.fromisoformat(session["started_at"])
            end = datetime.fromisoformat(session["ended_at"])
            duration = (end - start).total_seconds()
            user_stats[user]["time_spent_seconds"] += duration

        for log in logs:
            log_entry = dict(log)
            log_entry["user"] = user
            all_logs.append(log_entry)

    all_logs.sort(key=lambda x: x["timestamp"])

    return {
        "merged_logs": all_logs,
        "user_stats": user_stats
    }
