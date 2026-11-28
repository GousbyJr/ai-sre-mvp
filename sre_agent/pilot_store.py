"""Optional local SQLite pilot and discovery storage. Not tenant-safe hosting."""
import json
import sqlite3
from .discovery import DiscoveryRecord
from .pilot_reports import build_report

class LocalPilotStore:
    def __init__(self, path: str):
        self.db = sqlite3.connect(path)
        self.db.execute("CREATE TABLE IF NOT EXISTS pilots (id TEXT PRIMARY KEY, document TEXT NOT NULL)")
        self.db.execute("CREATE TABLE IF NOT EXISTS discovery (id INTEGER PRIMARY KEY, organization TEXT NOT NULL, document TEXT NOT NULL)")
        self.db.commit()

    def save_pilot(self, document: dict) -> None:
        report = build_report(document)
        payload = json.dumps(document, allow_nan=False)
        with self.db:
            self.db.execute("INSERT INTO pilots(id, document) VALUES (?, ?) ON CONFLICT(id) DO UPDATE SET document=excluded.document", (report["pilot"]["id"], payload))

    def get_pilot(self, pilot_id: str) -> dict | None:
        row = self.db.execute("SELECT document FROM pilots WHERE id = ?", (pilot_id,)).fetchone()
        return json.loads(row[0]) if row else None

    def add_discovery(self, record: DiscoveryRecord) -> int:
        with self.db:
            result = self.db.execute("INSERT INTO discovery(organization, document) VALUES (?, ?)", (record.organization, json.dumps(record.to_dict())))
        return result.lastrowid

    def close(self): self.db.close()
