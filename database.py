"""База данных: пользователи, устройства и сессии (SQLite)."""
import hashlib
import hmac
import os
import platform
import re
import sqlite3
import uuid

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
# Только латиница, цифры и обычные символы, без пробелов
PASSWORD_RE = re.compile(r"^[!-~]{6,64}$")
NICK_RE = re.compile(r"^[A-Za-z0-9_]{3,20}$")


def check_email(email):
    return None if EMAIL_RE.match(email) else "Введите настоящую почту, например name@mail.com"


def check_password(password):
    if not PASSWORD_RE.match(password):
        return "От 6 символов: латиница, цифры и знаки, без пробелов"
    if not re.search(r"[A-Za-z]", password):
        return "Добавьте хотя бы одну латинскую букву"
    return None


def check_nick(nick):
    return None if NICK_RE.match(nick) else "От 3 до 20 символов: латиница, цифры и _"


class Database:
    def __init__(self, data_dir):
        os.makedirs(data_dir, exist_ok=True)
        self.data_dir = data_dir
        self.conn = sqlite3.connect(os.path.join(data_dir, "app.db"))
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")
        self.conn.executescript("""
            CREATE TABLE IF NOT EXISTS users (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                email         TEXT NOT NULL UNIQUE COLLATE NOCASE,
                nick          TEXT NOT NULL UNIQUE COLLATE NOCASE,
                password_hash BLOB NOT NULL,
                salt          BLOB NOT NULL,
                avatar        TEXT,
                created_at    TEXT DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS sessions (
                device_id   TEXT PRIMARY KEY,
                device_name TEXT,
                user_id     INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                last_seen   TEXT DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS posts (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                filename   TEXT NOT NULL,
                title      TEXT NOT NULL DEFAULT '',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            );
        """)
        self.conn.commit()
        self.device_id = self._load_device_id()
        self.device_name = f"{platform.system()} {platform.node()}".strip()

    def _load_device_id(self):
        """Случайный ID устройства, создаётся один раз при первом запуске."""
        path = os.path.join(self.data_dir, "device.id")
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                saved = f.read().strip()
            if saved:
                return saved
        device_id = uuid.uuid4().hex
        with open(path, "w", encoding="utf-8") as f:
            f.write(device_id)
        return device_id

    @staticmethod
    def _hash(password, salt):
        return hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 200_000)

    def email_exists(self, email):
        return self.conn.execute("SELECT 1 FROM users WHERE email = ?", (email,)).fetchone() is not None

    def nick_exists(self, nick):
        return self.conn.execute("SELECT 1 FROM users WHERE nick = ?", (nick,)).fetchone() is not None

    def create_user(self, email, password, nick):
        """Возвращает id нового пользователя или None, если почта/ник заняты."""
        salt = os.urandom(16)
        try:
            with self.conn:
                cur = self.conn.execute(
                    "INSERT INTO users (email, nick, password_hash, salt) VALUES (?, ?, ?, ?)",
                    (email.lower(), nick, self._hash(password, salt), salt))
        except sqlite3.IntegrityError:
            return None
        return cur.lastrowid

    def verify(self, email, password):
        """Возвращает id пользователя, если пароль верный."""
        row = self.conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        if row and hmac.compare_digest(row["password_hash"], self._hash(password, row["salt"])):
            return row["id"]
        return None

    def start_session(self, user_id):
        with self.conn:
            self.conn.execute(
                "INSERT OR REPLACE INTO sessions (device_id, device_name, user_id) VALUES (?, ?, ?)",
                (self.device_id, self.device_name, user_id))

    def end_session(self):
        with self.conn:
            self.conn.execute("DELETE FROM sessions WHERE device_id = ?", (self.device_id,))

    def current_user(self):
        """Пользователь, который уже вошёл на этом устройстве, или None."""
        row = self.conn.execute(
            "SELECT u.* FROM sessions s JOIN users u ON u.id = s.user_id WHERE s.device_id = ?",
            (self.device_id,)).fetchone()
        if row:
            with self.conn:
                self.conn.execute("UPDATE sessions SET last_seen = CURRENT_TIMESTAMP WHERE device_id = ?",
                                  (self.device_id,))
        return row

    def set_avatar(self, user_id, filename):
        with self.conn:
            self.conn.execute("UPDATE users SET avatar = ? WHERE id = ?", (filename, user_id))

    def add_post(self, user_id, filename, title):
        with self.conn:
            return self.conn.execute("INSERT INTO posts (user_id, filename, title) VALUES (?, ?, ?)",
                                     (user_id, filename, title)).lastrowid

    def posts(self, user_id=None):
        """Все картинки (новые сверху) или только картинки одного пользователя."""
        where, args = ("WHERE p.user_id = ?", (user_id,)) if user_id else ("", ())
        return self.conn.execute(
            f"SELECT p.*, u.nick, u.avatar FROM posts p JOIN users u ON u.id = p.user_id {where} "
            "ORDER BY p.id DESC", args).fetchall()

    def delete_post(self, post_id, user_id):
        """Удалить можно только свою картинку."""
        with self.conn:
            return self.conn.execute("DELETE FROM posts WHERE id = ? AND user_id = ?",
                                     (post_id, user_id)).rowcount > 0
