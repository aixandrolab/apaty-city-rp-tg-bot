import json
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path

DB_PATH = Path(__file__).parent / "rp.db"
LINKS_PATH = Path(__file__).parent / "gif_links.json"
PENDING_TTL_HOURS = 24


@dataclass(frozen=True)
class Action:
    id: int
    name: str
    emoji: str
    verb: str
    accept_verb: str
    requires_accept: int
    enabled: int
    requires_target: int = 1

    @property
    def display_name(self) -> str:
        return self.name.replace("_", " ")

    @property
    def is_solo(self) -> bool:
        return not self.requires_target


@dataclass(frozen=True)
class Pending:
    id: int
    action_id: int
    author_id: int
    author_name: str
    target_username: str | None
    created_at: str
    media_url: str | None = None


@dataclass(frozen=True)
class Media:
    id: int
    action_id: int
    kind: str
    url: str
    thumbnail_url: str
    width: int
    height: int
    duration: int


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with _connect() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS actions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL,
                emoji TEXT NOT NULL,
                verb TEXT NOT NULL,
                accept_verb TEXT NOT NULL DEFAULT '',
                requires_accept INTEGER NOT NULL DEFAULT 1,
                enabled INTEGER NOT NULL DEFAULT 1,
                requires_target INTEGER NOT NULL DEFAULT 1
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS pending (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                action_id INTEGER NOT NULL,
                author_id INTEGER NOT NULL,
                author_name TEXT NOT NULL,
                target_username TEXT,
                created_at TEXT NOT NULL,
                FOREIGN KEY (action_id) REFERENCES actions(id)
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS action_texts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                action_id INTEGER NOT NULL,
                kind TEXT NOT NULL,
                template TEXT NOT NULL,
                FOREIGN KEY (action_id) REFERENCES actions(id)
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS action_media (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                action_id INTEGER NOT NULL,
                kind TEXT NOT NULL DEFAULT 'mp4',
                url TEXT NOT NULL,
                thumbnail_url TEXT NOT NULL DEFAULT '',
                width INTEGER NOT NULL DEFAULT 0,
                height INTEGER NOT NULL DEFAULT 0,
                duration INTEGER NOT NULL DEFAULT 0,
                UNIQUE(action_id, url),
                FOREIGN KEY (action_id) REFERENCES actions(id)
            )
        """)
        pending_columns = {
            row["name"]
            for row in conn.execute("PRAGMA table_info(pending)")
        }
        if "media_url" not in pending_columns:
            conn.execute("ALTER TABLE pending ADD COLUMN media_url TEXT")
        action_columns = {
            row["name"]
            for row in conn.execute("PRAGMA table_info(actions)")
        }
        if "requires_target" not in action_columns:
            conn.execute(
                "ALTER TABLE actions "
                "ADD COLUMN requires_target INTEGER NOT NULL DEFAULT 1"
            )


def get_action_by_name(name: str) -> Action | None:
    with _connect() as conn:
        row = conn.execute(
            "SELECT * FROM actions WHERE name = ? AND enabled = 1",
            (name.lower(),),
        ).fetchone()
        return Action(**dict(row)) if row else None


def get_action_by_id(action_id: int) -> Action | None:
    with _connect() as conn:
        row = conn.execute(
            "SELECT * FROM actions WHERE id = ? AND enabled = 1",
            (action_id,),
        ).fetchone()
        return Action(**dict(row)) if row else None


def get_all_actions() -> list[Action]:
    with _connect() as conn:
        rows = conn.execute(
            "SELECT * FROM actions WHERE enabled = 1 ORDER BY id"
        ).fetchall()
        return [Action(**dict(r)) for r in rows]


def add_action(
    name: str,
    emoji: str,
    verb: str,
    requires_accept: int = 1,
    requires_target: int = 1,
) -> None:
    with _connect() as conn:
        conn.execute(
            "INSERT OR IGNORE INTO actions "
            "(name, emoji, verb, accept_verb, requires_accept, "
            "requires_target) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (
                name.lower(),
                emoji,
                verb,
                "",
                requires_accept,
                requires_target,
            ),
        )


def update_action(
    name: str,
    emoji: str,
    verb: str,
    requires_accept: int,
    requires_target: int,
) -> None:
    with _connect() as conn:
        conn.execute(
            "UPDATE actions SET emoji = ?, verb = ?, requires_accept = ?, "
            "requires_target = ? WHERE name = ?",
            (
                emoji,
                verb,
                requires_accept,
                requires_target,
                name.lower(),
            ),
        )


def add_text(action_id: int, kind: str, template: str) -> None:
    with _connect() as conn:
        conn.execute(
            "INSERT INTO action_texts (action_id, kind, template) "
            "VALUES (?, ?, ?)",
            (action_id, kind, template),
        )


def get_texts(action_id: int, kind: str) -> list[str]:
    with _connect() as conn:
        rows = conn.execute(
            "SELECT template FROM action_texts "
            "WHERE action_id = ? AND kind = ?",
            (action_id, kind),
        ).fetchall()
        return [r["template"] for r in rows]


def add_media(
    action_id: int,
    url: str,
    thumbnail_url: str = "",
    width: int = 0,
    height: int = 0,
    duration: int = 0,
    kind: str = "mp4",
) -> bool:
    if not url:
        return False
    with _connect() as conn:
        cur = conn.execute(
            "INSERT OR IGNORE INTO action_media "
            "(action_id, kind, url, thumbnail_url, width, height, duration) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (action_id, kind, url, thumbnail_url, width, height, duration),
        )
        return cur.rowcount > 0


def get_media(action_id: int) -> list[Media]:
    with _connect() as conn:
        rows = conn.execute(
            "SELECT * FROM action_media WHERE action_id = ? ORDER BY id",
            (action_id,),
        ).fetchall()
        return [Media(**dict(r)) for r in rows]


def delete_media(action_id: int) -> int:
    with _connect() as conn:
        cur = conn.execute(
            "DELETE FROM action_media WHERE action_id = ?", (action_id,)
        )
        return cur.rowcount


def count_media() -> int:
    with _connect() as conn:
        row = conn.execute("SELECT COUNT(*) FROM action_media").fetchone()
        return int(row[0])


def media_kind(url: str) -> str:
    return "mp4" if url.lower().split("?")[0].endswith(".mp4") else "gif"


def media_from_link(link) -> dict | None:
    if isinstance(link, str):
        url, thumbnail_url, width, height, duration = link, "", 0, 0, 0
    elif isinstance(link, dict):
        url = str(link.get("url") or "")
        thumbnail_url = str(link.get("thumbnail_url") or "")
        width = int(link.get("width") or 0)
        height = int(link.get("height") or 0)
        duration = int(link.get("duration") or 0)
    else:
        return None

    if not url:
        return None
    return {
        "kind": media_kind(url),
        "url": url,
        "thumbnail_url": thumbnail_url or url,
        "width": width,
        "height": height,
        "duration": duration,
    }


def load_gif_links(path: Path | None = None) -> dict[str, list]:
    source = path or LINKS_PATH
    if not source.exists():
        return {}
    try:
        payload = json.loads(source.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    if not isinstance(payload, dict):
        return {}
    return {
        str(name): links
        for name, links in payload.items()
        if isinstance(links, list)
    }


def seed_media(path: Path | None = None) -> int:
    added = 0
    for action_name, links in load_gif_links(path).items():
        action = get_action_by_name(action_name)
        if not action:
            continue
        for link in links:
            media = media_from_link(link)
            if not media:
                continue
            if add_media(
                action_id=action.id,
                url=media["url"],
                thumbnail_url=media["thumbnail_url"],
                width=media["width"],
                height=media["height"],
                duration=media["duration"],
                kind=media["kind"],
            ):
                added += 1
    return added


def cleanup_pending() -> None:
    threshold = (
        datetime.utcnow() - timedelta(hours=PENDING_TTL_HOURS)
    ).isoformat()
    with _connect() as conn:
        conn.execute(
            "DELETE FROM pending WHERE created_at < ?", (threshold,)
        )


def create_pending(
    action_id: int,
    author_id: int,
    author_name: str,
    target_username: str | None,
    media_url: str | None = None,
) -> int:
    cleanup_pending()
    with _connect() as conn:
        cur = conn.execute(
            "INSERT INTO pending "
            "(action_id, author_id, author_name, target_username, "
            "created_at, media_url) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (
                action_id,
                author_id,
                author_name,
                target_username,
                datetime.utcnow().isoformat(),
                media_url,
            ),
        )
        return cur.lastrowid


def get_pending(pending_id: int) -> Pending | None:
    with _connect() as conn:
        row = conn.execute(
            "SELECT * FROM pending WHERE id = ?", (pending_id,)
        ).fetchone()
        return Pending(**dict(row)) if row else None


def delete_pending(pending_id: int) -> None:
    with _connect() as conn:
        conn.execute(
            "DELETE FROM pending WHERE id = ?", (pending_id,)
        )
