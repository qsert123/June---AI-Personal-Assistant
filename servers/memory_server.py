import sqlite3
import datetime as dt
import dateparser
from pathlib import Path
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("memory")
DB = Path.home() / ".june" / "memory.db"
DB.parent.mkdir(parents=True, exist_ok=True)


def conn():
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    return c


with conn() as c:
    c.executescript("""
    CREATE TABLE IF NOT EXISTS notes(
        id INTEGER PRIMARY KEY, text TEXT, tags TEXT, created TEXT);
    CREATE VIRTUAL TABLE IF NOT EXISTS notes_fts USING fts5(text, tags);
    CREATE TABLE IF NOT EXISTS dates(
        id INTEGER PRIMARY KEY, title TEXT, due TEXT,
        remind_days_before INTEGER DEFAULT 1, notified INTEGER DEFAULT 0);
    """)


@mcp.tool()
def add_note(text: str, tags: str = "") -> str:
    """Save a note or fact to remember. Tags are comma-separated."""
    with conn() as c:
        cur = c.execute(
            "INSERT INTO notes(text,tags,created) VALUES(?,?,?)",
            (text, tags, dt.datetime.now().isoformat()),
        )
        c.execute(
            "INSERT INTO notes_fts(rowid,text,tags) VALUES(?,?,?)",
            (cur.lastrowid, text, tags),
        )
    return f"Saved note #{cur.lastrowid}"


@mcp.tool()
def search_notes(query: str) -> str:
    """Search saved notes by keywords."""
    q = " OR ".join(f'"{w}"' for w in query.replace('"', "").split())
    with conn() as c:
        rows = c.execute(
            """SELECT n.id,n.text,n.created FROM notes_fts f
            JOIN notes n ON n.id=f.rowid WHERE notes_fts MATCH ?
            ORDER BY rank LIMIT 10""",
            (q,),
        ).fetchall()
    return "\n".join(
        f"#{r['id']} [{r['created'][:10]}] {r['text']}" for r in rows
    ) or "No notes found."


@mcp.tool()
def add_important_date(title: str, when: str, remind_days_before: int = 1) -> str:
    """Remember an important date. 'when' can be natural language like 'next Friday 3pm'."""
    d = dateparser.parse(when, settings={"PREFER_DATES_FROM": "future"})
    if not d:
        return f"Could not understand the date '{when}'. Ask the user to rephrase."
    with conn() as c:
        c.execute(
            "INSERT INTO dates(title,due,remind_days_before) VALUES(?,?,?)",
            (title, d.isoformat(), remind_days_before),
        )
    return f"Saved '{title}' for {d:%A, %d %b %Y %I:%M %p}"


@mcp.tool()
def upcoming_dates(days: int = 30) -> str:
    """List important dates in the next N days."""
    end = (dt.datetime.now() + dt.timedelta(days=days)).isoformat()
    with conn() as c:
        rows = c.execute(
            "SELECT title,due FROM dates WHERE due BETWEEN ? AND ? ORDER BY due",
            (dt.datetime.now().isoformat(), end),
        ).fetchall()
    return "\n".join(f"{r['due'][:16]}  {r['title']}" for r in rows) or "Nothing upcoming."


if __name__ == "__main__":
    mcp.run()
