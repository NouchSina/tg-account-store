# d:\tool reg\tg_account_store\database.py
import sqlite3
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import config

_DB_LOCK = threading.RLock()


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(str(config.DB_PATH), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA foreign_keys=ON;")
    return conn


def init_db() -> None:
    with _DB_LOCK:
        conn = get_conn()
        try:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS users (
                    tg_id INTEGER PRIMARY KEY,
                    username TEXT DEFAULT '',
                    first_name TEXT DEFAULT '',
                    last_name TEXT DEFAULT '',
                    photo_url TEXT DEFAULT '',
                    balance REAL DEFAULT 0.0,
                    total_spent REAL DEFAULT 0.0,
                    created_at TEXT NOT NULL,
                    last_seen_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS categories (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name_kh TEXT NOT NULL,
                    name_en TEXT NOT NULL,
                    icon TEXT DEFAULT '📦',
                    sort_order INTEGER DEFAULT 0
                );

                CREATE TABLE IF NOT EXISTS products (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    category_id INTEGER NOT NULL,
                    name TEXT NOT NULL,
                    short_desc TEXT DEFAULT '',
                    description TEXT DEFAULT '',
                    price REAL NOT NULL,
                    old_price REAL DEFAULT 0.0,
                    warranty TEXT DEFAULT '30 Days',
                    badge TEXT DEFAULT '',
                    icon TEXT DEFAULT '🔐',
                    accent_color TEXT DEFAULT '#6366f1',
                    is_active INTEGER DEFAULT 1,
                    sold_count INTEGER DEFAULT 0,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS account_stock (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    product_id INTEGER NOT NULL,
                    credentials TEXT NOT NULL,
                    extra_note TEXT DEFAULT '',
                    status TEXT NOT NULL DEFAULT 'available', -- available | sold
                    order_id INTEGER DEFAULT NULL,
                    added_at TEXT NOT NULL,
                    sold_at TEXT DEFAULT NULL,
                    FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE
                );

                CREATE INDEX IF NOT EXISTS idx_stock_prod_status
                ON account_stock(product_id, status);

                CREATE TABLE IF NOT EXISTS orders (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    order_code TEXT UNIQUE NOT NULL,
                    tg_id INTEGER NOT NULL,
                    product_id INTEGER NOT NULL,
                    product_name TEXT NOT NULL,
                    quantity INTEGER NOT NULL,
                    unit_price REAL NOT NULL,
                    total_price REAL NOT NULL,
                    status TEXT NOT NULL DEFAULT 'completed',
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (tg_id) REFERENCES users(tg_id)
                );

                CREATE TABLE IF NOT EXISTS topups (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    topup_code TEXT UNIQUE NOT NULL,
                    tg_id INTEGER NOT NULL,
                    amount REAL NOT NULL,
                    method TEXT NOT NULL,
                    reference_no TEXT NOT NULL,
                    receipt_url TEXT DEFAULT '',
                    note TEXT DEFAULT '',
                    status TEXT NOT NULL DEFAULT 'pending', -- pending | approved | rejected
                    admin_note TEXT DEFAULT '',
                    created_at TEXT NOT NULL,
                    reviewed_at TEXT DEFAULT NULL,
                    FOREIGN KEY (tg_id) REFERENCES users(tg_id)
                );
                """
            )
            conn.commit()
            _seed_initial_data(conn)
        finally:
            conn.close()


def _seed_initial_data(conn: sqlite3.Connection) -> None:
    count = conn.execute("SELECT COUNT(*) FROM categories").fetchone()[0]
    if count > 0:
        return

    now = _utc_now()
    categories = [
        ("AI & ការងារ", "AI & Work", "🤖", 1),
        ("កម្សាន្ត & វីដេអូ", "Streaming", "🎬", 2),
        ("កាត់ត & ឌីហ្សាញ", "Design & Edit", "🎨", 3),
        ("បណ្ដាញសង្គម & VPN", "Social & VPN", "🛡️", 4),
    ]
    cat_ids: list[int] = []
    for name_kh, name_en, icon, sort_order in categories:
        cur = conn.execute(
            "INSERT INTO categories (name_kh, name_en, icon, sort_order) VALUES (?, ?, ?, ?)",
            (name_kh, name_en, icon, sort_order),
        )
        cat_ids.append(cur.lastrowid)

    products = [
        (
            cat_ids[0],
            "ChatGPT Plus (1 Month)",
            "GPT-4o / o3 / DALL-E • Private Shared",
            "គណនី ChatGPT Plus ពេញលេញ ប្រើប្រាស់ GPT-4o, o3, បង្កើតរូបភាព និងវិភាគឯកសារបានលឿន។ ធានាពេញ ៣០ ថ្ងៃ ដូរជូនភ្លាមបើមានបញ្ហា។",
            4.50,
            6.00,
            "30 Days",
            "HOT",
            "🧠",
            "#10a37f",
            128,
            [
                ("gptplus.demo01@mail.local:Pass#8821A", "Login via web • Do not change password"),
                ("gptplus.demo02@mail.local:Pass#9942B", "Login via web • Do not change password"),
                ("gptplus.demo03@mail.local:Pass#7713C", "Login via web • Do not change password"),
            ],
        ),
        (
            cat_ids[0],
            "Claude Pro (1 Month)",
            "Claude Sonnet / Opus • High Limit",
            "គណនី Claude Pro សម្រាប់សរសេរកូដ និងវិភាគឯកសារធំៗ។ ផ្ដល់ជូនភ្លាមៗក្រោយទូទាត់។",
            5.00,
            7.00,
            "30 Days",
            "NEW",
            "⚡",
            "#d97757",
            64,
            [
                ("claude.demo01@mail.local:Cld#2026X", "2FA backup code: 482910"),
                ("claude.demo02@mail.local:Cld#2026Y", "2FA backup code: 910384"),
            ],
        ),
        (
            cat_ids[1],
            "Netflix 4K UHD (1 Profile)",
            "4K HDR • Private PIN • TV/Phone",
            "មើលភាពយន្តកម្រិត 4K UHD ច្បាស់ត្រជាក់ភ្នែក មាន Profile ផ្ទាល់ខ្លួន និងលេខសម្ងាត់ PIN។",
            2.50,
            3.50,
            "30 Days",
            "BEST",
            "🍿",
            "#e50914",
            312,
            [
                ("nf4k.demo01@mail.local:NfPass!441 | Profile 2 | PIN: 1122", "1 Device at a time"),
                ("nf4k.demo02@mail.local:NfPass!442 | Profile 3 | PIN: 3344", "1 Device at a time"),
                ("nf4k.demo03@mail.local:NfPass!443 | Profile 4 | PIN: 5566", "1 Device at a time"),
            ],
        ),
        (
            cat_ids[1],
            "Spotify Premium (1 Month)",
            "No Ads • Offline Download • Individual",
            "ស្ដាប់តន្ត្រីគ្មានពាណិជ្ជកម្ម ទាញយកស្ដាប់ Offline បានគ្រប់ពេល។",
            1.50,
            2.50,
            "30 Days",
            "",
            "🎧",
            "#1db954",
            190,
            [
                ("spfy.demo01@mail.local:Spf!9011", "Individual plan"),
                ("spfy.demo02@mail.local:Spf!9012", "Individual plan"),
            ],
        ),
        (
            cat_ids[2],
            "CapCut Pro (1 Month)",
            "All Pro Effects • No Watermark • PC/Mobile",
            "គណនី CapCut Pro ដោះសោ Effect, AI Caption, 4K Export គ្មាន Watermark ប្រើបានទាំងទូរស័ព្ទ និងកុំព្យូទ័រ។",
            2.00,
            3.00,
            "30 Days",
            "HOT",
            "🎞️",
            "#00d4ff",
            245,
            [
                ("capcut.demo01@mail.local:Cap#8811", "Login via Email"),
                ("capcut.demo02@mail.local:Cap#8812", "Login via Email"),
                ("capcut.demo03@mail.local:Cap#8813", "Login via Email"),
            ],
        ),
        (
            cat_ids[2],
            "Canva Pro (1 Year Invite)",
            "Team Pro • Brand Kit • Magic Studio",
            "ដោះសោ Canva Pro ពេញ ១ ឆ្នាំ មាន Template រាប់លាន, Background Remover និង Magic AI។",
            1.25,
            3.00,
            "1 Year",
            "SALE",
            "🖌️",
            "#00c4cc",
            410,
            [
                ("https://canva.local/invite/DEMO-PRO-001", "Click link while logged into your Canva account"),
                ("https://canva.local/invite/DEMO-PRO-002", "Click link while logged into your Canva account"),
            ],
        ),
        (
            cat_ids[3],
            "NordVPN Premium (1 Year)",
            "60+ Countries • Fast WireGuard • 6 Devices",
            "គណនី NordVPN ល្បឿនលឿន សុវត្ថិភាពខ្ពស់ ប្ដូរ IP បានជាង 60 ប្រទេស។",
            3.00,
            5.00,
            "6 Months",
            "",
            "🛡️",
            "#4687ff",
            98,
            [
                ("nord.demo01@mail.local:Nrd!7721", "Use NordLynx protocol for best speed"),
                ("nord.demo02@mail.local:Nrd!7722", "Use NordLynx protocol for best speed"),
            ],
        ),
        (
            cat_ids[3],
            "Telegram Account (Fresh + 2FA)",
            "Ready Session • Clean IP • Instant",
            "គណនី Telegram ថ្មីស្អាត មាន 2FA រួចជាស្រេច សម្រាប់ការងារ Marketing ឬប្រើប្រាស់ផ្ទាល់ខ្លួន។",
            1.80,
            2.50,
            "Login Guarantee",
            "FAST",
            "✈️",
            "#229ed9",
            175,
            [
                ("+85596100001 | 2FA: 2026KH | OTP Link: https://otp.local/1", "Check immediately upon login"),
                ("+85596100002 | 2FA: 2026KH | OTP Link: https://otp.local/2", "Check immediately upon login"),
            ],
        ),
    ]

    for (
        cat_id,
        name,
        short_desc,
        desc,
        price,
        old_price,
        warranty,
        badge,
        icon,
        color,
        sold_count,
        stocks,
    ) in products:
        cur = conn.execute(
            """
            INSERT INTO products
            (category_id, name, short_desc, description, price, old_price, warranty, badge, icon, accent_color, is_active, sold_count, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?, ?)
            """,
            (cat_id, name, short_desc, desc, price, old_price, warranty, badge, icon, color, sold_count, now),
        )
        prod_id = cur.lastrowid
        for cred, note in stocks:
            conn.execute(
                "INSERT INTO account_stock (product_id, credentials, extra_note, status, added_at) VALUES (?, ?, ?, 'available', ?)",
                (prod_id, cred, note, now),
            )

    # Seed default dev admin with $25 demo balance when DEV_MODE is on
    if config.DEV_MODE and config.ADMIN_IDS:
        first_admin = next(iter(config.ADMIN_IDS))
        conn.execute(
            """
            INSERT OR IGNORE INTO users (tg_id, username, first_name, last_name, photo_url, balance, total_spent, created_at, last_seen_at)
            VALUES (?, 'demo_admin', 'Admin', 'Preview', '', 25.0, 0.0, ?, ?)
            """,
            (first_admin, now, now),
        )

    conn.commit()


# ---------------------------------------------------------------------------
# User Operations
# ---------------------------------------------------------------------------

def upsert_user(tg_user: dict[str, Any]) -> dict[str, Any]:
    now = _utc_now()
    with _DB_LOCK:
        conn = get_conn()
        try:
            existing = conn.execute(
                "SELECT * FROM users WHERE tg_id = ?", (tg_user["tg_id"],)
            ).fetchone()
            if existing is None:
                initial_bal = 25.0 if (config.DEV_MODE and tg_user["tg_id"] in config.ADMIN_IDS) else 0.0
                conn.execute(
                    """
                    INSERT INTO users (tg_id, username, first_name, last_name, photo_url, balance, total_spent, created_at, last_seen_at)
                    VALUES (?, ?, ?, ?, ?, ?, 0.0, ?, ?)
                    """,
                    (
                        tg_user["tg_id"],
                        tg_user.get("username", ""),
                        tg_user.get("first_name", ""),
                        tg_user.get("last_name", ""),
                        tg_user.get("photo_url", ""),
                        initial_bal,
                        now,
                        now,
                    ),
                )
            else:
                conn.execute(
                    """
                    UPDATE users
                    SET username = ?, first_name = ?, last_name = ?, photo_url = ?, last_seen_at = ?
                    WHERE tg_id = ?
                    """,
                    (
                        tg_user.get("username", ""),
                        tg_user.get("first_name", ""),
                        tg_user.get("last_name", ""),
                        tg_user.get("photo_url", ""),
                        now,
                        tg_user["tg_id"],
                    ),
                )
            conn.commit()
            row = conn.execute("SELECT * FROM users WHERE tg_id = ?", (tg_user["tg_id"],)).fetchone()
            order_count = conn.execute(
                "SELECT COUNT(*) FROM orders WHERE tg_id = ?", (tg_user["tg_id"],)
            ).fetchone()[0]
            data = dict(row)
            data["is_admin"] = int(row["tg_id"]) in config.ADMIN_IDS
            data["order_count"] = order_count
            return data
        finally:
            conn.close()


def get_user(tg_id: int) -> dict[str, Any] | None:
    conn = get_conn()
    try:
        row = conn.execute("SELECT * FROM users WHERE tg_id = ?", (tg_id,)).fetchone()
        if not row:
            return None
        data = dict(row)
        data["is_admin"] = int(row["tg_id"]) in config.ADMIN_IDS
        return data
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Storefront Queries
# ---------------------------------------------------------------------------

def list_categories() -> list[dict[str, Any]]:
    conn = get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM categories ORDER BY sort_order ASC, id ASC"
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def list_products(include_inactive: bool = False) -> list[dict[str, Any]]:
    conn = get_conn()
    try:
        where = "" if include_inactive else "WHERE p.is_active = 1"
        rows = conn.execute(
            f"""
            SELECT p.*,
                   c.name_kh AS category_name_kh,
                   c.name_en AS category_name_en,
                   c.icon AS category_icon,
                   (SELECT COUNT(*) FROM account_stock s WHERE s.product_id = p.id AND s.status = 'available') AS stock_count
            FROM products p
            LEFT JOIN categories c ON c.id = p.category_id
            {where}
            ORDER BY p.id ASC
            """
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def get_product(product_id: int) -> dict[str, Any] | None:
    conn = get_conn()
    try:
        row = conn.execute(
            """
            SELECT p.*,
                   c.name_kh AS category_name_kh,
                   c.name_en AS category_name_en,
                   (SELECT COUNT(*) FROM account_stock s WHERE s.product_id = p.id AND s.status = 'available') AS stock_count
            FROM products p
            LEFT JOIN categories c ON c.id = p.category_id
            WHERE p.id = ?
            """,
            (product_id,),
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Atomic Purchase
# ---------------------------------------------------------------------------

def create_purchase(tg_id: int, product_id: int, quantity: int) -> dict[str, Any]:
    if quantity < 1 or quantity > 50:
        raise ValueError("Quantity must be between 1 and 50")

    now = _utc_now()
    with _DB_LOCK:
        conn = get_conn()
        try:
            conn.execute("BEGIN IMMEDIATE")
            user = conn.execute("SELECT * FROM users WHERE tg_id = ?", (tg_id,)).fetchone()
            if not user:
                conn.rollback()
                raise ValueError("User not found")

            product = conn.execute(
                "SELECT * FROM products WHERE id = ? AND is_active = 1", (product_id,)
            ).fetchone()
            if not product:
                conn.rollback()
                raise ValueError("Product not found or inactive")

            stock_rows = conn.execute(
                """
                SELECT id, credentials, extra_note
                FROM account_stock
                WHERE product_id = ? AND status = 'available'
                ORDER BY id ASC
                LIMIT ?
                """,
                (product_id, quantity),
            ).fetchall()

            if len(stock_rows) < quantity:
                conn.rollback()
                raise ValueError(f"Insufficient stock (available: {len(stock_rows)})")

            unit_price = round(float(product["price"]), 2)
            total_price = round(unit_price * quantity, 2)
            user_balance = round(float(user["balance"]), 2)

            if user_balance < total_price:
                conn.rollback()
                raise ValueError(
                    f"Insufficient balance (need {config.CURRENCY}{total_price:.2f}, have {config.CURRENCY}{user_balance:.2f})"
                )

            order_code = f"ORD-{uuid.uuid4().hex[:8].upper()}"
            cur = conn.execute(
                """
                INSERT INTO orders (order_code, tg_id, product_id, product_name, quantity, unit_price, total_price, status, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, 'completed', ?)
                """,
                (order_code, tg_id, product_id, product["name"], quantity, unit_price, total_price, now),
            )
            order_id = cur.lastrowid

            stock_ids = [r["id"] for r in stock_rows]
            placeholders = ",".join("?" for _ in stock_ids)
            conn.execute(
                f"UPDATE account_stock SET status = 'sold', order_id = ?, sold_at = ? WHERE id IN ({placeholders})",
                [order_id, now, *stock_ids],
            )

            new_balance = round(user_balance - total_price, 2)
            conn.execute(
                "UPDATE users SET balance = ?, total_spent = ROUND(total_spent + ?, 2) WHERE tg_id = ?",
                (new_balance, total_price, tg_id),
            )
            conn.execute(
                "UPDATE products SET sold_count = sold_count + ? WHERE id = ?",
                (quantity, product_id),
            )
            conn.commit()

            return {
                "order_id": order_id,
                "order_code": order_code,
                "product_id": product_id,
                "product_name": product["name"],
                "quantity": quantity,
                "unit_price": unit_price,
                "total_price": total_price,
                "new_balance": new_balance,
                "created_at": now,
                "accounts": [
                    {"id": r["id"], "credentials": r["credentials"], "extra_note": r["extra_note"]}
                    for r in stock_rows
                ],
            }
        except Exception:
            try:
                conn.rollback()
            except Exception:
                pass
            raise
        finally:
            conn.close()


def list_user_orders(tg_id: int) -> list[dict[str, Any]]:
    conn = get_conn()
    try:
        orders = conn.execute(
            "SELECT * FROM orders WHERE tg_id = ? ORDER BY id DESC LIMIT 100", (tg_id,)
        ).fetchall()
        result: list[dict[str, Any]] = []
        for o in orders:
            d = dict(o)
            items = conn.execute(
                "SELECT id, credentials, extra_note FROM account_stock WHERE order_id = ? ORDER BY id ASC",
                (o["id"],),
            ).fetchall()
            d["accounts"] = [dict(i) for i in items]
            result.append(d)
        return result
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Top-Up Operations
# ---------------------------------------------------------------------------

def create_topup(
    tg_id: int,
    amount: float,
    method: str,
    reference_no: str,
    receipt_url: str = "",
    note: str = "",
) -> dict[str, Any]:
    if amount <= 0 or amount > 10000:
        raise ValueError("Invalid top-up amount")
    if not reference_no.strip():
        raise ValueError("Transaction reference is required")

    now = _utc_now()
    code = f"TOP-{uuid.uuid4().hex[:8].upper()}"
    with _DB_LOCK:
        conn = get_conn()
        try:
            cur = conn.execute(
                """
                INSERT INTO topups (topup_code, tg_id, amount, method, reference_no, receipt_url, note, status, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, 'pending', ?)
                """,
                (code, tg_id, round(amount, 2), method.strip(), reference_no.strip(), receipt_url, note.strip(), now),
            )
            conn.commit()
            row = conn.execute("SELECT * FROM topups WHERE id = ?", (cur.lastrowid,)).fetchone()
            return dict(row)
        finally:
            conn.close()


def list_user_topups(tg_id: int) -> list[dict[str, Any]]:
    conn = get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM topups WHERE tg_id = ? ORDER BY id DESC LIMIT 50", (tg_id,)
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def review_topup(topup_id: int, approve: bool, admin_note: str = "") -> dict[str, Any]:
    now = _utc_now()
    with _DB_LOCK:
        conn = get_conn()
        try:
            conn.execute("BEGIN IMMEDIATE")
            row = conn.execute("SELECT * FROM topups WHERE id = ?", (topup_id,)).fetchone()
            if not row:
                conn.rollback()
                raise ValueError("Top-up not found")
            if row["status"] != "pending":
                conn.rollback()
                raise ValueError(f"Top-up already {row['status']}")

            new_status = "approved" if approve else "rejected"
            conn.execute(
                "UPDATE topups SET status = ?, admin_note = ?, reviewed_at = ? WHERE id = ?",
                (new_status, admin_note.strip(), now, topup_id),
            )
            if approve:
                conn.execute(
                    "UPDATE users SET balance = ROUND(balance + ?, 2) WHERE tg_id = ?",
                    (float(row["amount"]), row["tg_id"]),
                )
            conn.commit()
            updated = conn.execute("SELECT * FROM topups WHERE id = ?", (topup_id,)).fetchone()
            user = conn.execute("SELECT balance FROM users WHERE tg_id = ?", (row["tg_id"],)).fetchone()
            data = dict(updated)
            data["new_user_balance"] = float(user["balance"]) if user else 0.0
            return data
        except Exception:
            try:
                conn.rollback()
            except Exception:
                pass
            raise
        finally:
            conn.close()


# ---------------------------------------------------------------------------
# Admin CRUD & Analytics
# ---------------------------------------------------------------------------

def get_admin_dashboard() -> dict[str, Any]:
    conn = get_conn()
    try:
        total_users = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        total_orders = conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
        total_revenue = conn.execute("SELECT COALESCE(SUM(total_price), 0) FROM orders").fetchone()[0]
        pending_topups = conn.execute("SELECT COUNT(*) FROM topups WHERE status = 'pending'").fetchone()[0]
        available_stock = conn.execute("SELECT COUNT(*) FROM account_stock WHERE status = 'available'").fetchone()[0]
        low_stock = conn.execute(
            """
            SELECT id, name, stock_count FROM (
                SELECT p.id, p.name,
                       (SELECT COUNT(*) FROM account_stock s WHERE s.product_id = p.id AND s.status = 'available') AS stock_count
                FROM products p
                WHERE p.is_active = 1
            )
            WHERE stock_count <= 2
            ORDER BY stock_count ASC
            """
        ).fetchall()
        return {
            "total_users": total_users,
            "total_orders": total_orders,
            "total_revenue": round(float(total_revenue), 2),
            "pending_topups": pending_topups,
            "available_stock": available_stock,
            "low_stock": [dict(r) for r in low_stock],
        }
    finally:
        conn.close()


def create_category(name_kh: str, name_en: str, icon: str = "📦", sort_order: int = 0) -> dict[str, Any]:
    with _DB_LOCK:
        conn = get_conn()
        try:
            cur = conn.execute(
                "INSERT INTO categories (name_kh, name_en, icon, sort_order) VALUES (?, ?, ?, ?)",
                (name_kh.strip(), name_en.strip(), icon.strip() or "📦", sort_order),
            )
            conn.commit()
            return dict(conn.execute("SELECT * FROM categories WHERE id = ?", (cur.lastrowid,)).fetchone())
        finally:
            conn.close()


def delete_category(category_id: int) -> None:
    with _DB_LOCK:
        conn = get_conn()
        try:
            conn.execute("DELETE FROM categories WHERE id = ?", (category_id,))
            conn.commit()
        finally:
            conn.close()


def create_product(payload: dict[str, Any]) -> dict[str, Any]:
    now = _utc_now()
    with _DB_LOCK:
        conn = get_conn()
        try:
            cur = conn.execute(
                """
                INSERT INTO products
                (category_id, name, short_desc, description, price, old_price, warranty, badge, icon, accent_color, is_active, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?)
                """,
                (
                    int(payload["category_id"]),
                    payload["name"].strip(),
                    payload.get("short_desc", "").strip(),
                    payload.get("description", "").strip(),
                    round(float(payload["price"]), 2),
                    round(float(payload.get("old_price", 0.0) or 0.0), 2),
                    payload.get("warranty", "30 Days").strip(),
                    payload.get("badge", "").strip(),
                    payload.get("icon", "🔐").strip() or "🔐",
                    payload.get("accent_color", "#6366f1").strip() or "#6366f1",
                    now,
                ),
            )
            conn.commit()
            return get_product(cur.lastrowid)  # type: ignore[return-value]
        finally:
            conn.close()


def update_product(product_id: int, payload: dict[str, Any]) -> dict[str, Any]:
    with _DB_LOCK:
        conn = get_conn()
        try:
            existing = conn.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
            if not existing:
                raise ValueError("Product not found")
            conn.execute(
                """
                UPDATE products
                SET category_id = ?, name = ?, short_desc = ?, description = ?, price = ?,
                    old_price = ?, warranty = ?, badge = ?, icon = ?, accent_color = ?, is_active = ?
                WHERE id = ?
                """,
                (
                    int(payload.get("category_id", existing["category_id"])),
                    payload.get("name", existing["name"]).strip(),
                    payload.get("short_desc", existing["short_desc"]).strip(),
                    payload.get("description", existing["description"]).strip(),
                    round(float(payload.get("price", existing["price"])), 2),
                    round(float(payload.get("old_price", existing["old_price"]) or 0.0), 2),
                    payload.get("warranty", existing["warranty"]).strip(),
                    payload.get("badge", existing["badge"]).strip(),
                    payload.get("icon", existing["icon"]).strip(),
                    payload.get("accent_color", existing["accent_color"]).strip(),
                    int(payload.get("is_active", existing["is_active"])),
                    product_id,
                ),
            )
            conn.commit()
            return get_product(product_id)  # type: ignore[return-value]
        finally:
            conn.close()


def delete_product(product_id: int) -> None:
    with _DB_LOCK:
        conn = get_conn()
        try:
            conn.execute("DELETE FROM products WHERE id = ?", (product_id,))
            conn.commit()
        finally:
            conn.close()


def bulk_add_stock(product_id: int, raw_lines: str, default_note: str = "") -> int:
    lines = [ln.strip() for ln in raw_lines.splitlines() if ln.strip()]
    if not lines:
        raise ValueError("No account lines provided")
    now = _utc_now()
    with _DB_LOCK:
        conn = get_conn()
        try:
            prod = conn.execute("SELECT id FROM products WHERE id = ?", (product_id,)).fetchone()
            if not prod:
                raise ValueError("Product not found")
            for ln in lines:
                cred = ln
                note = default_note.strip()
                if "||" in ln:
                    parts = ln.split("||", 1)
                    cred = parts[0].strip()
                    note = parts[1].strip()
                conn.execute(
                    "INSERT INTO account_stock (product_id, credentials, extra_note, status, added_at) VALUES (?, ?, ?, 'available', ?)",
                    (product_id, cred, note, now),
                )
            conn.commit()
            return len(lines)
        finally:
            conn.close()


def list_product_stock(product_id: int) -> list[dict[str, Any]]:
    conn = get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM account_stock WHERE product_id = ? AND status = 'available' ORDER BY id ASC LIMIT 200",
            (product_id,),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def delete_stock_item(stock_id: int) -> None:
    with _DB_LOCK:
        conn = get_conn()
        try:
            conn.execute("DELETE FROM account_stock WHERE id = ? AND status = 'available'", (stock_id,))
            conn.commit()
        finally:
            conn.close()


def list_all_topups(status_filter: str = "") -> list[dict[str, Any]]:
    conn = get_conn()
    try:
        if status_filter in ("pending", "approved", "rejected"):
            rows = conn.execute(
                """
                SELECT t.*, u.username, u.first_name
                FROM topups t
                LEFT JOIN users u ON u.tg_id = t.tg_id
                WHERE t.status = ?
                ORDER BY t.id DESC LIMIT 100
                """,
                (status_filter,),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT t.*, u.username, u.first_name
                FROM topups t
                LEFT JOIN users u ON u.tg_id = t.tg_id
                ORDER BY CASE WHEN t.status = 'pending' THEN 0 ELSE 1 END, t.id DESC LIMIT 100
                """
            ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def list_all_users() -> list[dict[str, Any]]:
    conn = get_conn()
    try:
        rows = conn.execute(
            """
            SELECT u.*,
                   (SELECT COUNT(*) FROM orders o WHERE o.tg_id = u.tg_id) AS order_count
            FROM users u
            ORDER BY u.last_seen_at DESC LIMIT 200
            """
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def adjust_user_balance(tg_id: int, delta: float) -> dict[str, Any]:
    with _DB_LOCK:
        conn = get_conn()
        try:
            user = conn.execute("SELECT * FROM users WHERE tg_id = ?", (tg_id,)).fetchone()
            if not user:
                raise ValueError("User not found")
            new_bal = round(max(0.0, float(user["balance"]) + delta), 2)
            conn.execute("UPDATE users SET balance = ? WHERE tg_id = ?", (new_bal, tg_id))
            conn.commit()
            return dict(conn.execute("SELECT * FROM users WHERE tg_id = ?", (tg_id,)).fetchone())
        finally:
            conn.close()


def list_all_orders() -> list[dict[str, Any]]:
    conn = get_conn()
    try:
        rows = conn.execute(
            """
            SELECT o.*, u.username, u.first_name
            FROM orders o
            LEFT JOIN users u ON u.tg_id = o.tg_id
            ORDER BY o.id DESC LIMIT 100
            """
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()
