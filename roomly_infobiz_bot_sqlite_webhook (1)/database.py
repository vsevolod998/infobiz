import sqlite3
from contextlib import closing
from datetime import datetime, timedelta

DB_PATH = "bot.db"

def init_db():
    with closing(sqlite3.connect(DB_PATH)) as conn:
        conn.execute('PRAGMA journal_mode=WAL;')
        conn.execute(
            '''
            CREATE TABLE IF NOT EXISTS leads (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tg_id INTEGER,
                username TEXT,
                name TEXT,
                phone TEXT,
                email TEXT,
                source TEXT,
                created_at TEXT
            )
            '''
        )
        conn.execute(
            '''
            CREATE TABLE IF NOT EXISTS drip_queue (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tg_id INTEGER NOT NULL,
                step INTEGER NOT NULL,
                send_at TEXT NOT NULL,
                sent INTEGER DEFAULT 0,
                payload TEXT
            )
            '''
        )
        conn.commit()

def add_lead(tg_id:int, username:str, name:str, phone:str, email:str, source:str):
    with closing(sqlite3.connect(DB_PATH)) as conn:
        cur = conn.cursor()
        cur.execute(
            '''
            INSERT INTO leads (tg_id, username, name, phone, email, source, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ''',
            (tg_id, username, name, phone, email, source, datetime.utcnow().isoformat())
        )
        lead_id = cur.lastrowid
        # Create drip: 0h, 24h, 48h, 72h
        now = datetime.utcnow()
        schedule = [
            (1, now),
            (2, now + timedelta(hours=24)),
            (3, now + timedelta(hours=48)),
            (4, now + timedelta(hours=72)),
        ]
        for step, dt in schedule:
            cur.execute(
                'INSERT INTO drip_queue (tg_id, step, send_at, sent, payload) VALUES (?, ?, ?, 0, ?)',
                (tg_id, step, dt.isoformat(), '')
            )
        conn.commit()
        return lead_id

def fetch_leads():
    with closing(sqlite3.connect(DB_PATH)) as conn:
        cur = conn.execute('SELECT id, tg_id, username, name, phone, email, source, created_at FROM leads ORDER BY id DESC')
        return cur.fetchall()

def due_drips(limit=50):
    with closing(sqlite3.connect(DB_PATH)) as conn:
        cur = conn.execute(
            '''
            SELECT id, tg_id, step, send_at, payload
            FROM drip_queue
            WHERE sent = 0 AND send_at <= ?
            ORDER BY send_at ASC
            LIMIT ?
            ''', (datetime.utcnow().isoformat(), limit)
        )
        return cur.fetchall()

def mark_drip_sent(drip_id:int):
    with closing(sqlite3.connect(DB_PATH)) as conn:
        conn.execute('UPDATE drip_queue SET sent = 1 WHERE id = ?', (drip_id,))
        conn.commit()
