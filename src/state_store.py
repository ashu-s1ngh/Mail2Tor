import sqlite3
import json
import os
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

class StateStore:
    def __init__(self, db_path="data/app_state.db"):
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Accounts table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS accounts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE,
                last_login_at TIMESTAMP
            )
        ''')

        # Schedule table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS schedule (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT,
                scheduled_at TIMESTAMP,
                executed BOOLEAN DEFAULT 0,
                FOREIGN KEY(username) REFERENCES accounts(username)
            )
        ''')

        # Onion status table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS onion_status (
                url TEXT PRIMARY KEY,
                last_checked_at TIMESTAMP,
                is_active BOOLEAN
            )
        ''')

        # Screenshots table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS screenshots (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT,
                file_path TEXT,
                created_at TIMESTAMP,
                context TEXT
            )
        ''')
        
        # Known messages (simple key-value store for sets of message IDs)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS known_messages (
                username TEXT PRIMARY KEY,
                message_ids_json TEXT
            )
        ''')

        conn.commit()
        conn.close()

    def get_connection(self):
        return sqlite3.connect(self.db_path)

    def update_last_login(self, username, timestamp):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO accounts (username, last_login_at) VALUES (?, ?)
            ON CONFLICT(username) DO UPDATE SET last_login_at=excluded.last_login_at
        ''', (username, timestamp))
        conn.commit()
        conn.close()

    def add_scheduled_event(self, username, scheduled_at):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('INSERT INTO schedule (username, scheduled_at, executed) VALUES (?, ?, 0)', (username, scheduled_at))
        conn.commit()
        conn.close()

    def get_pending_schedule(self):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT id, username, scheduled_at FROM schedule WHERE executed = 0 ORDER BY scheduled_at ASC')
        rows = cursor.fetchall()
        conn.close()
        return rows

    def mark_schedule_executed(self, schedule_id):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('UPDATE schedule SET executed = 1 WHERE id = ?', (schedule_id,))
        conn.commit()
        conn.close()
        
    def clear_future_schedule(self, username):
        """Clears unexecuted schedule for a user, used when regenerating."""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('DELETE FROM schedule WHERE username = ? AND executed = 0', (username,))
        conn.commit()
        conn.close()

    def update_onion_status(self, url, is_active):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO onion_status (url, last_checked_at, is_active) VALUES (?, ?, ?)
            ON CONFLICT(url) DO UPDATE SET last_checked_at=excluded.last_checked_at, is_active=excluded.is_active
        ''', (url, datetime.utcnow(), is_active))
        conn.commit()
        conn.close()

    def log_screenshot(self, username, file_path, context):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('INSERT INTO screenshots (username, file_path, created_at, context) VALUES (?, ?, ?, ?)',
                       (username, file_path, datetime.utcnow(), context))
        conn.commit()
        conn.close()

    def get_known_messages(self, username):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT message_ids_json FROM known_messages WHERE username = ?', (username,))
        row = cursor.fetchone()
        conn.close()
        if row and row[0]:
            return set(json.loads(row[0]))
        return set()

    def update_known_messages(self, username, message_ids_set):
        conn = self.get_connection()
        cursor = conn.cursor()
        json_data = json.dumps(list(message_ids_set))
        cursor.execute('''
            INSERT INTO known_messages (username, message_ids_json) VALUES (?, ?)
            ON CONFLICT(username) DO UPDATE SET message_ids_json=excluded.message_ids_json
        ''', (username, json_data))
        conn.commit()
        conn.close()
