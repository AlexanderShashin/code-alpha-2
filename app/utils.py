import time
import json
from fastapi import Request
from app.database import db_session


def track(request: Request, event: str) -> None:
    """Записывает аналитическое событие в БД. Ошибки подавляются."""
    try:
        ip = request.client.host if request.client else "0.0.0.0"
        ua = request.headers.get("user-agent", "")
        ref = request.headers.get("referer", "")
        with db_session() as conn:
            conn.execute(
                "INSERT INTO analytics (event, ts, ip, ua, ref) VALUES (?, ?, ?, ?, ?)",
                (event, int(time.time()), ip, ua, ref),
            )
    except Exception:
        pass


def check_session(token: str | None) -> bool:
    """Проверяет, существует ли сессия в БД."""
    if not token:
        return False
    with db_session() as conn:
        row = conn.execute(
            "SELECT 1 FROM sessions WHERE token = ?", (token,)
        ).fetchone()
    return row is not None


def safe_json(data: str | None, default=None):
    """Безопасный парсинг JSON. При ошибке возвращает default."""
    if default is None:
        default = []
    if not data:
        return default
    try:
        return json.loads(data)
    except (json.JSONDecodeError, TypeError):
        return default
