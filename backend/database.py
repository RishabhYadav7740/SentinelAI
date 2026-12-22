import json
import sqlite3
import uuid
from datetime import datetime, timezone
import csv
from backend.config import DATA, STORAGE

DB = STORAGE / "database" / "sentinel.db"


def initialize():
    with sqlite3.connect(DB) as connection:
        connection.execute(
            "CREATE TABLE IF NOT EXISTS investigations (id TEXT PRIMARY KEY, session TEXT, created TEXT, payload TEXT)"
        )
        connection.execute(
            "CREATE TABLE IF NOT EXISTS agent_execution (investigation_id TEXT, agent TEXT, seconds REAL, details TEXT)"
        )
        connection.execute(
            "CREATE TABLE IF NOT EXISTS documents (name TEXT PRIMARY KEY, created TEXT)"
        )
        connection.execute(
            "CREATE TABLE IF NOT EXISTS chat_history (session TEXT, question TEXT, answer TEXT)"
        )
        for table, filename in (
            ("transactions", "transactions.csv"),
            ("system_logs", "system_logs.csv"),
        ):
            if not connection.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name=?", (table,)
            ).fetchone():
                with (DATA / filename).open(newline="", encoding="utf-8") as handle:
                    reader = csv.DictReader(handle)
                    columns = reader.fieldnames
                    types = {"amount": "REAL", "response_time": "REAL", "anomaly_label": "INTEGER"}
                    schema = ", ".join(
                        f'"{column}" {types.get(column,"TEXT")}' for column in columns
                    )
                    connection.execute(f"CREATE TABLE {table} ({schema})")
                    placeholders = ",".join("?" for _ in columns)
                    connection.executemany(
                        f"INSERT INTO {table} VALUES ({placeholders})",
                        ([row[column] for column in columns] for row in reader),
                    )


def save(state, session="local"):
    identifier = str(uuid.uuid4())
    created = datetime.now(timezone.utc).isoformat()
    with sqlite3.connect(DB) as connection:
        connection.execute(
            "INSERT INTO investigations VALUES (?,?,?,?)",
            (identifier, session, created, json.dumps(state)),
        )
        connection.executemany(
            "INSERT INTO agent_execution VALUES (?,?,?,?)",
            [(identifier, e["agent"], e["seconds"], e["details"]) for e in state["events"]],
        )
    return identifier


def history(session="local"):
    with sqlite3.connect(DB) as connection:
        return [
            dict(id=i, created=d, **json.loads(p))
            for i, d, p in connection.execute(
                "SELECT id,created,payload FROM investigations WHERE session=? ORDER BY created DESC",
                (session,),
            )
        ]
