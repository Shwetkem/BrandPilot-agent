import json
import sqlite3
from contextlib import closing

from .config import BACKEND_DIR

DB_PATH = BACKEND_DIR / "brandpilot.db"


def _run(sql: str, args: tuple = ()):
    with closing(sqlite3.connect(DB_PATH)) as con, con:
        con.row_factory = sqlite3.Row
        con.execute("""CREATE TABLE IF NOT EXISTS runs (
            id INTEGER PRIMARY KEY, url TEXT, goal TEXT, result TEXT, theme TEXT, html TEXT,
            created TEXT DEFAULT CURRENT_TIMESTAMP)""")
        cur = con.execute(sql, args)
        return [dict(r) for r in cur.fetchall()], cur.lastrowid


def save_run(url: str, goal: str, result: dict, theme: dict, html: str) -> int:
    return _run("INSERT INTO runs (url, goal, result, theme, html) VALUES (?,?,?,?,?)",
                (url, goal, json.dumps(result), json.dumps(theme), html))[1]


def list_runs() -> list[dict]:
    return _run("SELECT id, url, goal, created FROM runs ORDER BY id DESC LIMIT 50")[0]


def get_run(run_id: int) -> dict | None:
    rows = _run("SELECT * FROM runs WHERE id = ?", (run_id,))[0]
    if not rows:
        return None
    run = rows[0]
    run["result"], run["theme"] = json.loads(run["result"]), json.loads(run["theme"])
    return run


def update_site(run_id: int, theme: dict, html: str) -> None:
    _run("UPDATE runs SET theme = ?, html = ? WHERE id = ?", (json.dumps(theme), html, run_id))
