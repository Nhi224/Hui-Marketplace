"""SQLite cho memberships & ledger (P1, P3). Đường dẫn đổi được bằng biến môi trường HUI_DB_PATH (test dùng file riêng)."""

import json
import os
import sqlite3
from pathlib import Path

FIXTURES_DIR = Path(__file__).parent / "fixtures"
DEFAULT_DB_PATH = Path(__file__).parent / "demo_state.db"


def db_path() -> Path:
    return Path(os.environ.get("HUI_DB_PATH", DEFAULT_DB_PATH))


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(db_path())
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with get_conn() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS memberships (
                user_id INTEGER NOT NULL,
                user_name TEXT NOT NULL,
                group_id INTEGER NOT NULL,
                slot_k INTEGER NOT NULL,
                agreement_version TEXT NOT NULL,
                joined_at TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'active',
                PRIMARY KEY (user_id, group_id),   -- chống tham gia trùng (Luật 1)
                UNIQUE (group_id, slot_k)          -- mỗi kỳ nhận một người (L2, L5)
            );
            CREATE TABLE IF NOT EXISTS ledger (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                group_id INTEGER NOT NULL,
                period INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                user_name TEXT NOT NULL,
                type TEXT NOT NULL,
                amount INTEGER NOT NULL,
                date TEXT NOT NULL,
                note TEXT
            );
            """
        )


def reset_demo_db() -> None:
    """Nạp lại sổ hụi khởi tạo (fixtures/ledger.json): dây 107 của Chị Tư đã chạy kỳ 1."""
    init_db()
    seed = json.loads((FIXTURES_DIR / "ledger.json").read_text(encoding="utf-8"))
    with get_conn() as conn:
        conn.execute("DELETE FROM memberships")
        conn.execute("DELETE FROM ledger")
        conn.executemany(
            """
            INSERT INTO memberships (user_id, user_name, group_id, slot_k, agreement_version, joined_at, status)
            VALUES (:user_id, :user_name, :group_id, :slot_k, :agreement_version, :joined_at, :status)
            """,
            seed["memberships"],
        )
        conn.executemany(
            """
            INSERT INTO ledger (group_id, period, user_id, user_name, type, amount, date, note)
            VALUES (:group_id, :period, :user_id, :user_name, :type, :amount, :date, :note)
            """,
            seed["entries"],
        )
