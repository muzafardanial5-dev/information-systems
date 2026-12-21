from __future__ import annotations

import json
import os
import sqlite3
from datetime import datetime
from typing import Any

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "autodiag.db")
VALID_STATUSES = ("new", "in_work", "done", "cancelled")
_DB_READY = False


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, timeout=10.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def ensure_db() -> None:
    global _DB_READY
    if _DB_READY:
        return
    conn = get_conn()
    try:
        conn.execute("CREATE TABLE IF NOT EXISTS dtc (code TEXT PRIMARY KEY, title_ru TEXT, causes_ru TEXT)")
        conn.executemany(
            "INSERT OR IGNORE INTO dtc VALUES (?, ?, ?)",
            [
                ("P0300", "Пропуски зажигания", "Свечи, катушки, подсос воздуха, давление топлива."),
                ("P0171", "Бедная смесь", "Подсос воздуха после ДМРВ, топливный насос/регулятор."),
                ("P0420", "Низкая эффективность катализатора", "Катализатор, лямбда-зонд, утечка выхлопа."),
                ("P0299", "Недодув турбины", "Патрубки наддува, байпас, клапан N75 / актуатор."),
            ],
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS bookings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                visit_date TEXT NOT NULL,
                client_name TEXT NOT NULL,
                phone TEXT NOT NULL,
                plate_or_vin TEXT NOT NULL,
                car_label TEXT NOT NULL,
                symptoms_json TEXT NOT NULL,
                items_json TEXT NOT NULL,
                labor_total REAL NOT NULL,
                parts_total REAL NOT NULL,
                grand_total REAL NOT NULL,
                status TEXT NOT NULL DEFAULT 'new',
                notes TEXT NOT NULL DEFAULT ''
            )
            """
        )
        conn.commit()
        _DB_READY = True
    finally:
        conn.close()


def search_dtc(query_text: str) -> list[dict[str, str]]:
    if not query_text:
        return []
    ensure_db()
    conn = get_conn()
    try:
        pattern = f"%{query_text}%"
        rows = conn.execute(
            "SELECT code, title_ru, causes_ru FROM dtc WHERE code LIKE ? OR title_ru LIKE ? OR causes_ru LIKE ?",
            (pattern, pattern, pattern),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def create_booking(payload: dict[str, Any]) -> int:
    ensure_db()
    items = payload.get("items") if isinstance(payload.get("items"), list) else []
    labor_total = sum(float(it.get("labor_val", 0.0) or 0.0) for it in items)
    parts_total = sum(float(it.get("parts_val", 0.0) or 0.0) for it in items)
    grand_total = labor_total + parts_total

    conn = get_conn()
    try:
        cur = conn.execute(
            """
            INSERT INTO bookings (
                created_at, visit_date, client_name, phone, plate_or_vin,
                car_label, symptoms_json, items_json, labor_total, parts_total,
                grand_total, status, notes
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'new', ?)
            """,
            (
                datetime.now().strftime("%Y-%m-%d %H:%M"),
                payload["visit_date"],
                payload["client_name"],
                payload["phone"],
                payload["plate_or_vin"],
                payload["car_label"],
                json.dumps(payload["symptoms"], ensure_ascii=False),
                json.dumps(items, ensure_ascii=False),
                labor_total,
                parts_total,
                grand_total,
                payload["notes"],
            ),
        )
        conn.commit()
        return int(cur.lastrowid)
    finally:
        conn.close()


def list_bookings(status: str = "", q: str = "") -> list[dict[str, Any]]:
    ensure_db()
    conn = get_conn()
    try:
        sql = "SELECT * FROM bookings WHERE 1=1"
        params: list[Any] = []
        if status in VALID_STATUSES:
            sql += " AND status = ?"
            params.append(status)
        if q:
            like = f"%{q}%"
            sql += " AND (client_name LIKE ? OR phone LIKE ? OR plate_or_vin LIKE ? OR car_label LIKE ?)"
            params.extend([like, like, like, like])
        sql += " ORDER BY id DESC"
        rows = conn.execute(sql, params).fetchall()
        result: list[dict[str, Any]] = []
        for r in rows:
            item = dict(r)
            item["symptoms"] = json.loads(item["symptoms_json"])
            item["items"] = json.loads(item["items_json"])
            result.append(item)
        return result
    finally:
        conn.close()


def update_booking_status(booking_id: int, status: str) -> None:
    if status not in VALID_STATUSES:
        return
    ensure_db()
    conn = get_conn()
    try:
        conn.execute("UPDATE bookings SET status = ? WHERE id = ?", (status, booking_id))
        conn.commit()
    finally:
        conn.close()


def delete_booking(booking_id: int) -> None:
    ensure_db()
    conn = get_conn()
    try:
        conn.execute("DELETE FROM bookings WHERE id = ?", (booking_id,))
        conn.commit()
    finally:
        conn.close()