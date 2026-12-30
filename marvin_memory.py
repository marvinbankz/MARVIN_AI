import os
import re
import sqlite3
import sys
from contextlib import closing
from pathlib import Path


APP_DIRECTORY = Path(__file__).resolve().parent
if getattr(sys, "frozen", False):
    USER_DATA_DIRECTORY = Path(
        os.environ.get("LOCALAPPDATA", str(Path.home()))
    ) / "MarvinAI"
    USER_DATA_DIRECTORY.mkdir(parents=True, exist_ok=True)
    DATABASE_PATH = USER_DATA_DIRECTORY / "marvin_ai.db"
else:
    DATABASE_PATH = APP_DIRECTORY / "marvin_ai.db"


def create_database(database_path=DATABASE_PATH):
    with closing(sqlite3.connect(database_path)) as connection:
        with connection:
            cursor = connection.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS conversations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS personal_memory (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    information TEXT NOT NULL
                )
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS personal_facts (
                    fact_key TEXT PRIMARY KEY,
                    fact_value TEXT NOT NULL
                )
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS app_settings (
                    setting_key TEXT PRIMARY KEY,
                    setting_value TEXT NOT NULL
                )
            """)


def save_memory(information, database_path=DATABASE_PATH):
    with closing(sqlite3.connect(database_path)) as connection:
        with connection:
            connection.execute(
                "INSERT INTO personal_memory (information) VALUES (?)",
                (information,)
            )


def get_memory(database_path=DATABASE_PATH):
    with closing(sqlite3.connect(database_path)) as connection:
        memories = connection.execute(
            "SELECT information FROM personal_memory ORDER BY id ASC"
        ).fetchall()
        facts = connection.execute(
            "SELECT fact_key, fact_value FROM personal_facts ORDER BY fact_key"
        ).fetchall()

    return [item[0] for item in memories] + [
        f"The user's {key} is {value}." for key, value in facts
    ]


def save_fact(key, value, database_path=DATABASE_PATH):
    with closing(sqlite3.connect(database_path)) as connection:
        with connection:
            connection.execute(
                """
                INSERT INTO personal_facts (fact_key, fact_value)
                VALUES (?, ?)
                ON CONFLICT(fact_key) DO UPDATE SET fact_value = excluded.fact_value
                """,
                (key, value)
            )


def get_fact(key, database_path=DATABASE_PATH):
    with closing(sqlite3.connect(database_path)) as connection:
        row = connection.execute(
            "SELECT fact_value FROM personal_facts WHERE fact_key = ?",
            (key,)
        ).fetchone()

    return row[0] if row else None


def extract_personal_facts(text):
    facts = []
    patterns = {
        "name": r"\b(?:my name is|call me|i am|i'm)\s+([^\n,.;!?]+)",
        "favorite sport": (
            r"\bmy favou?rite sport(?: is|:)?\s+([^\n,.;!?]+)"
        ),
    }

    for key, pattern in patterns.items():
        match = re.search(pattern, text, re.IGNORECASE)
        if not match:
            continue

        value = re.split(
            r"\s+(?:and|but)\s+", match.group(1), maxsplit=1,
            flags=re.IGNORECASE
        )[0].strip(" \t'\"")
        if value and len(value) <= 64:
            facts.append((key, value))

    return facts


def answer_from_memory(question, database_path=DATABASE_PATH):
    normalized = question.casefold()

    if re.search(
        r"\b(?:what(?:'s| is|s)?|who(?:'s| is|s)?)\s+(?:my\s+)?name\b"
        r"|\b(?:do you know|remember)\s+my name\b",
        normalized
    ):
        value = get_fact("name", database_path)
        if value:
            return f"Your name is {value}."

    if (
        re.search(r"\b(?:what(?:'s| is|s)?|which)\b", normalized)
        and re.search(r"\bfavou?rite\s+sport\b", normalized)
    ):
        value = get_fact("favorite sport", database_path)
        if value:
            return f"Your favourite sport is {value}."

    return None


def get_setting(key, default, database_path=DATABASE_PATH):
    with closing(sqlite3.connect(database_path)) as connection:
        row = connection.execute(
            "SELECT setting_value FROM app_settings WHERE setting_key = ?",
            (key,)
        ).fetchone()

    return row[0] if row else default


def set_setting(key, value, database_path=DATABASE_PATH):
    with closing(sqlite3.connect(database_path)) as connection:
        with connection:
            connection.execute(
                """
                INSERT INTO app_settings (setting_key, setting_value)
                VALUES (?, ?)
                ON CONFLICT(setting_key)
                DO UPDATE SET setting_value = excluded.setting_value
                """,
                (key, value)
            )
