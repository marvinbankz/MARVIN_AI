import argparse
import hashlib
import os
import sqlite3
from pathlib import Path

import psycopg

from web_storage import create_database


def file_hash(path):
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def main():
    parser = argparse.ArgumentParser(
        description="Import legacy SQLite chats and profile facts into Supabase."
    )
    parser.add_argument("sqlite_path", type=Path)
    parser.add_argument("user_id", help="The destination Supabase Auth user UUID.")
    args = parser.parse_args()

    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        parser.error("Set DATABASE_URL to the Supabase Postgres connection string.")
    if not args.sqlite_path.is_file():
        parser.error(f"SQLite database not found: {args.sqlite_path}")

    create_database(args.sqlite_path)
    source_hash = file_hash(args.sqlite_path)
    with sqlite3.connect(args.sqlite_path) as source:
        conversations = source.execute(
            "SELECT role, content, created_at FROM conversations ORDER BY id"
        ).fetchall()
        facts = source.execute(
            "SELECT fact_key, fact_value FROM personal_facts ORDER BY fact_key"
        ).fetchall()

    with psycopg.connect(database_url, connect_timeout=10) as destination:
        destination.execute("""
            CREATE TABLE IF NOT EXISTS marvin.legacy_imports (
                user_id UUID NOT NULL,
                source_sha256 TEXT NOT NULL,
                imported_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (user_id, source_sha256)
            )
        """)
        previously_imported = destination.execute(
            """
            SELECT 1 FROM marvin.legacy_imports
            WHERE user_id = %s AND source_sha256 = %s
            """,
            (args.user_id, source_hash),
        ).fetchone()
        if previously_imported:
            parser.error("This database has already been imported for that user.")

        destination.executemany(
            """
            INSERT INTO marvin.conversations
                (user_id, role, content, created_at)
            VALUES (%s, %s, %s, %s)
            """,
            [
                (args.user_id, role, content, created_at)
                for role, content, created_at in conversations
            ],
        )
        destination.executemany(
            """
            INSERT INTO marvin.personal_facts (user_id, fact_key, fact_value)
            VALUES (%s, %s, %s)
            ON CONFLICT (user_id, fact_key)
            DO UPDATE SET fact_value = EXCLUDED.fact_value
            """,
            [
                (args.user_id, fact_key, fact_value)
                for fact_key, fact_value in facts
            ],
        )
        destination.execute(
            """
            INSERT INTO marvin.legacy_imports (user_id, source_sha256)
            VALUES (%s, %s)
            """,
            (args.user_id, source_hash),
        )

    print(
        f"Imported {len(conversations)} chat messages and "
        f"{len(facts)} profile facts."
    )


if __name__ == "__main__":
    main()
