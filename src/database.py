"""SQLite database module for storing ticket history"""
import sqlite3
from pathlib import Path
from datetime import datetime
from typing import Optional, List, Dict, Any
import json


class TicketDatabase:
    """SQLite database for storing generated tickets"""

    def __init__(self, db_path: str = "data/tickets.db"):
        """Initialize database connection.

        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = db_path
        self._ensure_db_dir()
        self._init_db()

    def _ensure_db_dir(self):
        """Ensure the database directory exists"""
        db_dir = Path(self.db_path).parent
        db_dir.mkdir(parents=True, exist_ok=True)

    def _init_db(self):
        """Initialize database schema"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS tickets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                error_code TEXT,
                system TEXT,
                responsibility TEXT,
                responsibility_team TEXT,
                confidence REAL,
                priority TEXT,
                business_semantic TEXT,
                original_message TEXT,
                ticket_text TEXT,
                format TEXT DEFAULT 'text',
                matched_rule TEXT,
                suggestion TEXT,
                check_order TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

        conn.commit()
        conn.close()

    def save_ticket(self, ticket_data: Dict[str, Any]) -> int:
        """Save a ticket to database.

        Args:
            ticket_data: Dictionary containing ticket information

        Returns:
            The row ID of the inserted ticket
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        check_order = ticket_data.get("check_order", [])
        if isinstance(check_order, list):
            check_order = json.dumps(check_order, ensure_ascii=False)

        cursor.execute("""
            INSERT INTO tickets (
                timestamp, error_code, system, responsibility,
                responsibility_team, confidence, priority,
                business_semantic, original_message, ticket_text,
                format, matched_rule, suggestion, check_order
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            ticket_data.get("timestamp"),
            ticket_data.get("error_code"),
            ticket_data.get("system"),
            ticket_data.get("responsibility"),
            ticket_data.get("responsibility_team"),
            ticket_data.get("confidence", 1.0),
            ticket_data.get("priority"),
            ticket_data.get("business_semantic"),
            ticket_data.get("original_message"),
            ticket_data.get("ticket_text"),
            ticket_data.get("format", "text"),
            ticket_data.get("matched_rule"),
            ticket_data.get("suggestion"),
            check_order,
        ))

        row_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return row_id

    def query_tickets(
        self,
        error_code: Optional[str] = None,
        system: Optional[str] = None,
        start_time: Optional[str] = None,
        end_time: Optional[str] = None,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """Query tickets with optional filters.

        Args:
            error_code: Filter by error code
            system: Filter by system
            start_time: Filter by start time (ISO format)
            end_time: Filter by end time (ISO format)
            limit: Maximum number of results

        Returns:
            List of ticket dictionaries
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        query = "SELECT * FROM tickets WHERE 1=1"
        params = []

        if error_code:
            query += " AND error_code = ?"
            params.append(error_code)

        if system:
            query += " AND system LIKE ?"
            params.append(f"%{system}%")

        if start_time:
            query += " AND timestamp >= ?"
            params.append(start_time)

        if end_time:
            query += " AND timestamp <= ?"
            params.append(end_time)

        query += " ORDER BY created_at DESC LIMIT ?"
        params.append(limit)

        cursor.execute(query, params)
        rows = cursor.fetchall()
        conn.close()

        return [dict(row) for row in rows]

    def get_statistics(self) -> Dict[str, Any]:
        """Get statistics about stored tickets.

        Returns:
            Dictionary with statistics
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute("SELECT COUNT(*) as total FROM tickets")
        total = cursor.fetchone()["total"]

        cursor.execute("""
            SELECT error_code, COUNT(*) as count
            FROM tickets
            GROUP BY error_code
            ORDER BY count DESC
            LIMIT 10
        """)
        by_error_code = {row["error_code"]: row["count"] for row in cursor.fetchall()}

        cursor.execute("""
            SELECT system, COUNT(*) as count
            FROM tickets
            GROUP BY system
            ORDER BY count DESC
            LIMIT 10
        """)
        by_system = {row["system"]: row["count"] for row in cursor.fetchall()}

        cursor.execute("""
            SELECT priority, COUNT(*) as count
            FROM tickets
            GROUP BY priority
        """)
        by_priority = {row["priority"]: row["count"] for row in cursor.fetchall()}

        conn.close()

        return {
            "total": total,
            "by_error_code": by_error_code,
            "by_system": by_system,
            "by_priority": by_priority,
        }

    def clear_all(self) -> int:
        """Delete all tickets from database.

        Returns:
            Number of deleted rows
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("DELETE FROM tickets")
        count = cursor.rowcount
        conn.commit()
        conn.close()
        return count


def get_default_db_path() -> str:
    """Get default database path relative to project root."""
    return "data/tickets.db"