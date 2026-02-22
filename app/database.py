import sqlite3
import json
import os
from contextlib import contextmanager

DB_NAME = "code.db"
UPLOAD_DIR = "static/uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)


def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_NAME, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


@contextmanager
def db_session():
    """Context manager с автоматическим commit/rollback/close."""
    conn = get_db()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    with db_session() as conn:
        c = conn.cursor()

        c.execute("""
        CREATE TABLE IF NOT EXISTS analytics (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            event   TEXT    NOT NULL,
            ts      INTEGER NOT NULL,
            ip      TEXT,
            ua      TEXT,
            ref     TEXT
        )""")

        c.execute("""
        CREATE TABLE IF NOT EXISTS sessions (
            token   TEXT    PRIMARY KEY,
            created INTEGER NOT NULL
        )""")

        # Гостевые сессии (прошли паролевый гейт)
        c.execute("""
        CREATE TABLE IF NOT EXISTS gate_sessions (
            token   TEXT    PRIMARY KEY,
            created INTEGER NOT NULL
        )""")

        c.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            login    TEXT    UNIQUE NOT NULL,
            password TEXT    NOT NULL
        )""")

        c.execute("""
        CREATE TABLE IF NOT EXISTS content (
            key   TEXT PRIMARY KEY,
            value TEXT
        )""")

        c.execute("""
        CREATE TABLE IF NOT EXISTS products (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            title       TEXT    NOT NULL,
            description TEXT,
            price       INTEGER NOT NULL,
            images      TEXT    DEFAULT '[]',
            active      INTEGER DEFAULT 1
        )""")

        c.execute("""
        CREATE TABLE IF NOT EXISTS sizes (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER NOT NULL REFERENCES products(id) ON DELETE CASCADE,
            size       TEXT    NOT NULL,
            quantity   INTEGER DEFAULT 0,
            UNIQUE (product_id, size)
        )""")

        c.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER NOT NULL,
            size       TEXT    NOT NULL,
            address    TEXT    NOT NULL,
            phone      TEXT    NOT NULL,
            telegram   TEXT    NOT NULL,
            amount     INTEGER NOT NULL,
            status     TEXT    DEFAULT 'new',
            created    INTEGER NOT NULL
        )""")

        # Дефолтный админ
        import hashlib
        default_password = os.getenv("ADMIN_PASSWORD", "admin123")
        hashed = hashlib.sha256(default_password.encode()).hexdigest()
        c.execute(
            "INSERT OR IGNORE INTO users (login, password) VALUES (?, ?)",
            ("admin", hashed),
        )

        # Дефолтный контент
        defaults = {
            "site_title":    "CODE",
            "contacts_name": "Глебов • Владимир",
            "contacts_inn":  "330710583474",
            "contacts_instagram": "@code.store",
            "contacts_telegram":  "@code_support",
            "contacts_email":     "hello@code.store",
            # Паролевый гейт
            "gate_enabled":  "0",          # "1" = вход по паролю включён
            "gate_password": "drop001",    # пароль для посетителей
            # Контент страниц
            "concept_text": "Привет! Мы создаем базовые силуэты повседневной одежды в лимитированном количестве из премиальных материалов на основе твоего стиля и любви к своей родине.\n\nКогда ты взрослеешь, по-другому начинаешь воспринимать место, в котором проходили или проходят важные моменты твоей жизни — от веселого к грустному и наоборот. У многих это теплая ностальгия, кто-то нейтрален, и самая малость тех, у кого вместо первого и второго — отторжение. Мы из первых и для первых. Любовь к малой родине, к своему ремеслу, чувство стиля и понимание качества стали приоритетным фундаментом для создания этого движения.",
            "delivery_headline": "CODE РАБОТАЕТ ПО СИСТЕМЕ ДРОПОВ — КАЖДЫЙ АЙТЕМ ОТШИВАЕТСЯ ПОСЛЕ СТАРТА ПРОДАЖ.",
            "delivery_block1":   "Оплата производится при оформлении заказа",
            "delivery_block2":   "После подтверждения заказа мы запускаем производство",
            "delivery_block3":   "Срок доставки 1.5–2 недели",
            "delivery_slogan":   "КАЖДЫЙ ГОРОД —<br>СВОЙ CODE",
        }
        for k, v in defaults.items():
            c.execute(
                "INSERT OR IGNORE INTO content (key, value) VALUES (?, ?)", (k, v)
            )

        # Дефолтные товары
        default_products = [
            ("BASIC HOODIE",  "Плотный премиальный хлопок. Уникальная посадка.", 7990),
            ("STREET HOODIE", "Уличный стиль и комфорт.",                        8990),
            ("DARK HOODIE",   "Глубокая черная эстетика.",                        9990),
            ("CORE HOODIE",   "База гардероба.",                                  7490),
        ]
        for title, desc, price in default_products:
            exists = c.execute(
                "SELECT id FROM products WHERE title = ?", (title,)
            ).fetchone()
            if not exists:
                def placeholder(n, t=title):
                    return f"https://placehold.co/800x800/111111/ffffff?text={t.replace(' ', '+')}+{n}"
                images = json.dumps([placeholder(1), placeholder(2)])
                c.execute(
                    "INSERT INTO products (title, description, price, images, active)"
                    " VALUES (?, ?, ?, ?, 1)",
                    (title, desc, price, images),
                )
                product_id = c.lastrowid
                for size in ["XS", "S", "M", "L", "XL"]:
                    c.execute(
                        "INSERT OR IGNORE INTO sizes (product_id, size, quantity)"
                        " VALUES (?, ?, ?)",
                        (product_id, size, 5),
                    )


