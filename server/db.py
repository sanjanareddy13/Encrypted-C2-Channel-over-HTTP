"""SQLite persistence for agents, commands."""

import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from statistics import mean, stdev

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "c2.db"


def _connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


@contextmanager
def get_db():
    conn = _connect()
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    with get_db() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS agents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                agent_id TEXT UNIQUE NOT NULL,
                hostname TEXT,
                platform TEXT,
                ip_address TEXT,
                first_seen TEXT NOT NULL,
                last_seen TEXT NOT NULL,
                status TEXT DEFAULT 'active'
            );

            CREATE TABLE IF NOT EXISTS commands (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                agent_id TEXT NOT NULL,
                command_text TEXT NOT NULL,
                command_type TEXT DEFAULT 'shell',
                status TEXT DEFAULT 'queued',
                created_at TEXT NOT NULL,
                executed_at TEXT
            );

            CREATE TABLE IF NOT EXISTS results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                command_id INTEGER,
                agent_id TEXT NOT NULL,
                output TEXT,
                received_at TEXT NOT NULL,
                FOREIGN KEY (command_id) REFERENCES commands(id)
            );
            
            CREATE TABLE IF NOT EXISTS beacons (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                agent_id TEXT NOT NULL,
                beacon_time TEXT NOT NULL,
                FOREIGN KEY (agent_id) REFERENCES agents(agent_id)
            );
            """
        )


def now_iso():
    return datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")


def upsert_agent(agent_id, hostname, platform, ip_address):
    ts = now_iso()
    with get_db() as conn:
        existing = conn.execute(
            "SELECT id FROM agents WHERE agent_id = ?", (agent_id,)
        ).fetchone()
        if existing:
            conn.execute(
                """UPDATE agents SET hostname=?, platform=?, ip_address=?,
                   last_seen=?, status='active' WHERE agent_id=?""",
                (hostname, platform, ip_address, ts, agent_id),
            )
        else:
            conn.execute(
                """INSERT INTO agents (agent_id, hostname, platform, ip_address,
                   first_seen, last_seen) VALUES (?, ?, ?, ?, ?, ?)""",
                (agent_id, hostname, platform, ip_address, ts, ts),
            )


def list_agents():
    with get_db() as conn:
        rows = conn.execute(
            "SELECT * FROM agents ORDER BY last_seen DESC"
        ).fetchall()
        return [dict(r) for r in rows]


def queue_command(agent_id, command_text, command_type="shell"):
    ts = now_iso()
    with get_db() as conn:
        cur = conn.execute(
            """INSERT INTO commands (agent_id, command_text, command_type, status, created_at)
               VALUES (?, ?, ?, 'queued', ?)""",
            (agent_id, command_text, command_type, ts),
        )
        return cur.lastrowid


def pop_queued_command(agent_id):
    with get_db() as conn:
        row = conn.execute(
            """SELECT * FROM commands WHERE agent_id=? AND status='queued'
               ORDER BY id ASC LIMIT 1""",
            (agent_id,),
        ).fetchone()
        if not row:
            return None
        conn.execute(
            "UPDATE commands SET status='sent', executed_at=? WHERE id=?",
            (now_iso(), row["id"]),
        )
        return dict(row)


def store_result(command_id, agent_id, output):
    ts = now_iso()
    with get_db() as conn:
        conn.execute(
            """INSERT INTO results (command_id, agent_id, output, received_at)
               VALUES (?, ?, ?, ?)""",
            (command_id, agent_id, output, ts),
        )
        if command_id:
            conn.execute(
                "UPDATE commands SET status='completed' WHERE id=?",
                (command_id,),
            )


def get_command_history(agent_id=None, limit=50):
    with get_db() as conn:
        if agent_id:
            rows = conn.execute(
                """SELECT c.*, r.output, r.received_at AS result_at
                   FROM commands c LEFT JOIN results r ON c.id = r.command_id
                   WHERE c.agent_id=? ORDER BY c.id DESC LIMIT ?""",
                (agent_id, limit),
            ).fetchall()
        else:
            rows = conn.execute(
                """SELECT c.*, r.output, r.received_at AS result_at
                   FROM commands c LEFT JOIN results r ON c.id = r.command_id
                   ORDER BY c.id DESC LIMIT ?""",
                (limit,),
            ).fetchall()
        return [dict(r) for r in rows]

def record_beacon(agent_id):
    """Store a beacon timestamp for an agent."""
    with get_db() as conn:
        conn.execute(
            "INSERT INTO beacons (agent_id, beacon_time) VALUES (?, ?)",
            (agent_id, now_iso()),
        )


def get_beacon_history(agent_id, limit=20):
    """Return the most recent beacon timestamps."""
    with get_db() as conn:
        rows = conn.execute(
            """
            SELECT beacon_time
            FROM beacons
            WHERE agent_id=?
            ORDER BY id DESC
            LIMIT ?
            """,
            (agent_id, limit),
        ).fetchall()

    return [r["beacon_time"] for r in reversed(rows)]
def get_beacon_statistics(agent_id):
    """
    Calculate beacon interval statistics for an agent.
    """

    history = get_beacon_history(agent_id)

    if len(history) < 2:
        return {
            "average_interval": None,
            "minimum_interval": None,
            "maximum_interval": None,
            "std_deviation": None,
            "risk": "UNKNOWN",
        }

    timestamps = [
        datetime.strptime(t, "%Y-%m-%d %H:%M:%S")
        for t in history
    ]

    intervals = []

    for i in range(1, len(timestamps)):
        diff = (
            timestamps[i] - timestamps[i - 1]
        ).total_seconds()
        intervals.append(diff)

    avg = mean(intervals)
    mn = min(intervals)
    mx = max(intervals)

    sd = stdev(intervals) if len(intervals) > 1 else 0

    if sd < 0.5:
        risk = "HIGH"
    elif sd < 2:
        risk = "MEDIUM"
    else:
        risk = "LOW"

    return {
        "average_interval": round(avg, 2),
        "minimum_interval": round(mn, 2),
        "maximum_interval": round(mx, 2),
        "std_deviation": round(sd, 2),
        "risk": risk,
    }
