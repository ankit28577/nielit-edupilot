"""Persistent SQLite conversation storage for NIELIT EduPilot AI."""

import sqlite3
from pathlib import Path
from datetime import datetime
from typing import Optional

# Keep this database aligned with the existing Course Knowledge Base database.
DB_PATH = Path(__file__).resolve().parent.parent / "database" / "edupilot.db"


def get_connection():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DB_PATH, timeout=30)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def initialize_conversation_db():
    """Create conversation tables if they do not already exist."""
    with get_connection() as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS conversations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL DEFAULT 'local_trainer',
                title TEXT NOT NULL DEFAULT 'New Conversation',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)
        connection.execute("""
            CREATE TABLE IF NOT EXISTS conversation_messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                conversation_id INTEGER NOT NULL,
                role TEXT NOT NULL CHECK(role IN ('user', 'assistant')),
                content TEXT NOT NULL,
                agent_name TEXT,
                created_at TEXT NOT NULL,
                FOREIGN KEY (conversation_id)
                    REFERENCES conversations(id) ON DELETE CASCADE
            )
        """)
        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_messages_conversation
            ON conversation_messages(conversation_id, id)
        """)
        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_conversations_user_updated
            ON conversations(user_id, updated_at)
        """)


def create_conversation(user_id: str = "local_trainer", title: str = "New Conversation") -> int:
    now = datetime.now().isoformat(timespec="seconds")
    with get_connection() as connection:
        cursor = connection.execute(
            """INSERT INTO conversations (user_id, title, created_at, updated_at)
               VALUES (?, ?, ?, ?)""",
            (user_id, title.strip() or "New Conversation", now, now),
        )
        return int(cursor.lastrowid)


def list_conversations(user_id: str = "local_trainer"):
    with get_connection() as connection:
        rows = connection.execute(
            """SELECT c.id, c.title, c.created_at, c.updated_at,
                      COUNT(m.id) AS message_count
               FROM conversations c
               LEFT JOIN conversation_messages m ON m.conversation_id = c.id
               WHERE c.user_id = ?
               GROUP BY c.id
               ORDER BY c.updated_at DESC, c.id DESC""",
            (user_id,),
        ).fetchall()
        return [dict(row) for row in rows]


def get_messages(conversation_id: int):
    with get_connection() as connection:
        rows = connection.execute(
            """SELECT id, role, content, agent_name, created_at
               FROM conversation_messages
               WHERE conversation_id = ?
               ORDER BY id ASC""",
            (conversation_id,),
        ).fetchall()
        return [dict(row) for row in rows]


def add_message(conversation_id: int, role: str, content: str,
                agent_name: Optional[str] = None):
    if role not in ("user", "assistant"):
        raise ValueError("role must be 'user' or 'assistant'")
    if not content or not content.strip():
        raise ValueError("Message content cannot be empty")

    now = datetime.now().isoformat(timespec="seconds")
    with get_connection() as connection:
        connection.execute(
            """INSERT INTO conversation_messages
               (conversation_id, role, content, agent_name, created_at)
               VALUES (?, ?, ?, ?, ?)""",
            (conversation_id, role, content.strip(), agent_name, now),
        )
        connection.execute(
            "UPDATE conversations SET updated_at = ? WHERE id = ?",
            (now, conversation_id),
        )
        # Use the first user message as the conversation title.
        if role == "user":
            row = connection.execute(
                "SELECT title FROM conversations WHERE id = ?",
                (conversation_id,),
            ).fetchone()
            if row and row["title"] == "New Conversation":
                title = " ".join(content.strip().split())[:55]
                if len(content.strip()) > 55:
                    title += "…"
                connection.execute(
                    "UPDATE conversations SET title = ? WHERE id = ?",
                    (title, conversation_id),
                )


def rename_conversation(conversation_id: int, title: str, user_id: str = "local_trainer"):
    clean_title = " ".join((title or "").split()).strip()
    if not clean_title:
        raise ValueError("Conversation title cannot be empty")
    with get_connection() as connection:
        connection.execute(
            """UPDATE conversations SET title = ?, updated_at = ?
               WHERE id = ? AND user_id = ?""",
            (clean_title[:100], datetime.now().isoformat(timespec="seconds"),
             conversation_id, user_id),
        )


def delete_conversation(conversation_id: int, user_id: str = "local_trainer"):
    with get_connection() as connection:
        connection.execute(
            "DELETE FROM conversations WHERE id = ? AND user_id = ?",
            (conversation_id, user_id),
        )


def search_conversations(search_text: str, user_id: str = "local_trainer"):
    term = f"%{search_text.strip()}%"
    with get_connection() as connection:
        rows = connection.execute(
            """SELECT DISTINCT c.id, c.title, c.updated_at
               FROM conversations c
               LEFT JOIN conversation_messages m ON m.conversation_id = c.id
               WHERE c.user_id = ? AND (c.title LIKE ? OR m.content LIKE ?)
               ORDER BY c.updated_at DESC""",
            (user_id, term, term),
        ).fetchall()
        return [dict(row) for row in rows]
