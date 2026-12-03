import sqlite3
from pathlib import Path
from contextlib import contextmanager
from .config import DATABASE_PATH

SCHEMA = """
CREATE TABLE IF NOT EXISTS frames (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    drone_id TEXT NOT NULL,
    timestamp TEXT NOT NULL,
    location TEXT NOT NULL,
    latitude REAL,
    longitude REAL,
    altitude_m REAL,
    frame_description TEXT NOT NULL,
    analysis TEXT,
    objects_json TEXT,
    event_type TEXT,
    severity TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_frames_timestamp ON frames(timestamp);
CREATE INDEX IF NOT EXISTS idx_frames_location ON frames(location);
CREATE INDEX IF NOT EXISTS idx_frames_event ON frames(event_type);

CREATE TABLE IF NOT EXISTS alerts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    frame_id INTEGER,
    timestamp TEXT NOT NULL,
    severity TEXT NOT NULL,
    title TEXT NOT NULL,
    message TEXT NOT NULL,
    acknowledged INTEGER DEFAULT 0,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(frame_id) REFERENCES frames(id)
);
"""

@contextmanager
def connection():
    Path(DATABASE_PATH).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()

def init_db():
    with connection() as conn:
        conn.executescript(SCHEMA)

def insert_frame(frame):
    with connection() as conn:
        cur = conn.execute(
            """INSERT INTO frames
            (drone_id,timestamp,location,latitude,longitude,altitude_m,
             frame_description,analysis,objects_json,event_type,severity)
            VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
            (frame["drone_id"], frame["timestamp"], frame["location"],
             frame.get("latitude"), frame.get("longitude"), frame.get("altitude_m"),
             frame["frame_description"], frame.get("analysis", ""),
             frame.get("objects_json", "[]"), frame.get("event_type", "Observation"),
             frame.get("severity", "Low"))
        )
        return cur.lastrowid

def insert_alert(frame_id, timestamp, severity, title, message):
    with connection() as conn:
        cur = conn.execute(
            """INSERT INTO alerts(frame_id,timestamp,severity,title,message)
               VALUES(?,?,?,?,?)""",
            (frame_id, timestamp, severity, title, message)
        )
        return cur.lastrowid

def get_frames(limit=500):
    with connection() as conn:
        return [dict(r) for r in conn.execute(
            "SELECT * FROM frames ORDER BY timestamp DESC, id DESC LIMIT ?", (limit,)
        ).fetchall()]

def get_alerts(limit=200):
    with connection() as conn:
        return [dict(r) for r in conn.execute(
            "SELECT * FROM alerts ORDER BY timestamp DESC, id DESC LIMIT ?", (limit,)
        ).fetchall()]

def search_frames(query="", location="All locations", event_type="All events"):
    sql = "SELECT * FROM frames WHERE 1=1"
    params = []
    if query.strip():
        term = f"%{query.strip()}%"
        sql += """ AND (frame_description LIKE ? OR analysis LIKE ?
                  OR objects_json LIKE ? OR location LIKE ?)"""
        params.extend([term, term, term, term])
    if location != "All locations":
        sql += " AND location = ?"
        params.append(location)
    if event_type != "All events":
        sql += " AND event_type = ?"
        params.append(event_type)
    sql += " ORDER BY timestamp DESC, id DESC LIMIT 500"
    with connection() as conn:
        return [dict(r) for r in conn.execute(sql, params).fetchall()]

def acknowledge_alert(alert_id):
    with connection() as conn:
        conn.execute("UPDATE alerts SET acknowledged=1 WHERE id=?", (alert_id,))

def clear_all():
    with connection() as conn:
        conn.execute("DELETE FROM alerts")
        conn.execute("DELETE FROM frames")
        conn.execute("DELETE FROM sqlite_sequence WHERE name IN ('frames','alerts')")
