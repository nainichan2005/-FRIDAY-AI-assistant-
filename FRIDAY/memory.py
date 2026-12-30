# Long-term storage (chat history, notes, reminders) in a small SQLite file.
import sqlite3
import time
from contextlib import closing

import config


# Run one SQL command: open the database, save changes, close it.
# The ? placeholders keep spoken text from being treated as SQL.
def _run(sql, args=()):
    with closing(sqlite3.connect(config.DB_FILE)) as db, db:
        return db.execute(sql, args).fetchall()


# Create the three tables the first time the program runs.
def setup():
    _run("CREATE TABLE IF NOT EXISTS history (id INTEGER PRIMARY KEY, role TEXT, text TEXT)")
    _run("CREATE TABLE IF NOT EXISTS notes (id INTEGER PRIMARY KEY, text TEXT)")
    _run("CREATE TABLE IF NOT EXISTS reminders (id INTEGER PRIMARY KEY, due REAL, text TEXT)")


# Save one chat message (role is 'user' or 'assistant').
def add_message(role, text):
    _run("INSERT INTO history (role, text) VALUES (?, ?)", (role, text))


# Get the newest messages, returned oldest first as the AI expects.
def recent_messages():
    rows = _run("SELECT role, text FROM history ORDER BY id DESC LIMIT ?",
                (config.HISTORY_LIMIT,))
    return [{"role": r, "content": t} for r, t in reversed(rows)]


# Save something the user asked to be remembered.
def add_note(text):
    _run("INSERT INTO notes (text) VALUES (?)", (text,))


# Return the 20 newest notes.
def notes():
    return [t for (t,) in _run("SELECT text FROM notes ORDER BY id DESC LIMIT 20")]


# Store the clock time (in seconds) when the reminder is due.
def add_reminder(text, minutes):
    _run("INSERT INTO reminders (due, text) VALUES (?, ?)",
         (time.time() + minutes * 60, text))


# All waiting reminders as (id, due time, text), soonest first.
def list_reminders():
    return _run("SELECT id, due, text FROM reminders ORDER BY due")


def delete_reminder(row_id):
    _run("DELETE FROM reminders WHERE id = ?", (row_id,))


# Return reminders whose time has come, and delete them so they play once.
def due_reminders():
    rows = _run("SELECT id, text FROM reminders WHERE due <= ?", (time.time(),))
    for row_id, _ in rows:
        _run("DELETE FROM reminders WHERE id = ?", (row_id,))
    return [text for _, text in rows]