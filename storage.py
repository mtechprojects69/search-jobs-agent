import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "vagas.db"

def connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with connect() as conn:
        conn.execute("""
        CREATE TABLE IF NOT EXISTS jobs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            company TEXT DEFAULT '',
            location TEXT DEFAULT '',
            url TEXT NOT NULL UNIQUE,
            published_at TEXT DEFAULT '',
            source TEXT DEFAULT '',
            description TEXT DEFAULT '',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
        """)

def job_exists(url, title_norm, company_norm):
    with connect() as conn:
        by_url = conn.execute("SELECT 1 FROM jobs WHERE url = ?", (url,)).fetchone()
        if by_url:
            return True
        rows = conn.execute("SELECT title, company FROM jobs").fetchall()
        for row in rows:
            if " ".join(row["title"].casefold().split()) == title_norm and " ".join(row["company"].casefold().split()) == company_norm:
                return True
        return False

def save_job(record):
    with connect() as conn:
        conn.execute("""
        INSERT OR IGNORE INTO jobs (title, company, location, url, published_at, source, description)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            record.get("title", ""),
            record.get("company", ""),
            record.get("location", ""),
            record.get("url", ""),
            record.get("published_at", ""),
            record.get("source", ""),
            record.get("description", ""),
        ))

def list_jobs():
    with connect() as conn:
        rows = conn.execute("""
            SELECT title AS Cargo, company AS Empresa, location AS Localização,
                   published_at AS 'Data informada', source AS Fonte, url AS URL,
                   description AS Descrição
            FROM jobs ORDER BY created_at DESC
        """).fetchall()
        return [dict(row) for row in rows]
