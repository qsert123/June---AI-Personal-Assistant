import os
import sqlite3
import contextlib
import docx
from pathlib import Path
from mcp.server.fastmcp import FastMCP

# Suppress the fitz/pymupdf deprecation notice written to stdout on import,
# which would corrupt MCP's stdio JSON-RPC transport.
with open(os.devnull, "w") as _devnull:
    with contextlib.redirect_stdout(_devnull):
        import fitz  # noqa: E402

mcp = FastMCP("files")
ROOTS = [Path.home() / "Documents", Path.home() / "Desktop", Path.home() / "Downloads"]
BLOCK = ["AppData", "Windows", "Program Files", ".ssh", ".git", "node_modules"]
DB = Path.home() / ".june" / "files_index.db"


def conn():
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    return c


with conn() as c:
    c.execute("CREATE TABLE IF NOT EXISTS files(path TEXT PRIMARY KEY, name TEXT, mtime REAL)")
    c.execute("CREATE VIRTUAL TABLE IF NOT EXISTS content USING fts5(path UNINDEXED, body)")


def allowed(p: Path) -> bool:
    p = p.resolve()
    return any(r in p.parents or r == p for r in ROOTS) and not any(b in p.parts for b in BLOCK)


def extract(p: Path) -> str:
    ext = p.suffix.lower()
    try:
        if ext == ".pdf":
            return "\n".join(pg.get_text() for pg in fitz.open(p))
        if ext == ".docx":
            return "\n".join(x.text for x in docx.Document(p).paragraphs)
        if ext in {".txt", ".md", ".csv", ".log", ".py", ".json"}:
            return p.read_text(errors="ignore")
    except Exception:
        pass
    return ""


@mcp.tool()
def reindex() -> str:
    """Scan all allowed folders at any depth and update the index."""
    n = 0
    with conn() as c:
        for root in ROOTS:
            if not root.exists():
                continue
            for dp, dn, fn in os.walk(root):
                dn[:] = [d for d in dn if d not in BLOCK]
                for f in fn:
                    p = Path(dp) / f
                    try:
                        m = p.stat().st_mtime
                    except Exception:
                        continue
                    row = c.execute("SELECT mtime FROM files WHERE path=?", (str(p),)).fetchone()
                    if row and row["mtime"] == m:
                        continue
                    c.execute("REPLACE INTO files VALUES(?,?,?)", (str(p), f, m))
                    c.execute("DELETE FROM content WHERE path=?", (str(p),))
                    c.execute("INSERT INTO content VALUES(?,?)", (str(p), extract(p)[:200000]))
                    n += 1
    return f"Indexed {n} new or changed files."


@mcp.tool()
def find_file(name_part: str) -> str:
    """Find files by part of the filename, in any subfolder."""
    with conn() as c:
        rows = c.execute("SELECT path FROM files WHERE name LIKE ? LIMIT 15",
                         (f"%{name_part}%",)).fetchall()
    return "\n".join(r["path"] for r in rows) or "No match."


@mcp.tool()
def search_content(query: str) -> str:
    """Search inside file contents (PDF, DOCX, TXT...)."""
    q = " OR ".join(f'"{w}"' for w in query.replace('"', "").split())
    with conn() as c:
        rows = c.execute("""SELECT path, snippet(content,1,'[',']','...',12) s
            FROM content WHERE content MATCH ? ORDER BY rank LIMIT 10""", (q,)).fetchall()
    return "\n".join(f"{r['path']}\n   {r['s']}" for r in rows) or "No match."


@mcp.tool()
def read_file(path: str) -> str:
    """Read the text of a file."""
    p = Path(path)
    if not allowed(p):
        return "Access denied: outside allowed folders."
    return extract(p)[:20000] or "Could not read text from this file."


@mcp.tool()
def open_file(path: str) -> str:
    """Open a file in its default app."""
    p = Path(path)
    if not allowed(p) or not p.exists():
        return "Access denied or file not found."
    os.startfile(p)
    return f"Opened {p.name}"


if __name__ == "__main__":
    mcp.run()
