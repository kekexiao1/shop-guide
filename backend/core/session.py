import json, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import pymysql
from backend.config import settings


def _get_title(messages: list) -> str:
    for m in messages:
        if m.get("role") == "user" and m.get("content"):
            text = m["content"].strip()[:30]
            return text if len(text) > 3 else "新对话"
    return "新对话"


class ChatSession:
    def __init__(self, session_id: str):
        self.session_id = session_id
        self.history: list[dict] = []

    def add_turn(self, user_msg: str, assistant_msg: str):
        self.history.append({"role": "user", "content": user_msg})
        self.history.append({"role": "assistant", "content": assistant_msg})

    def get_history_text(self, max_turns: int = 3) -> str:
        recent = self.history[-(max_turns * 2):]
        lines = []
        for msg in recent:
            prefix = "用户" if msg["role"] == "user" else "助手"
            lines.append(f"{prefix}: {msg['content']}")
        return "\n".join(lines)


class SessionManager:
    def __init__(self):
        self._redis = None
        self._memory: dict[str, ChatSession] = {}
        self._try_connect_redis()
        self._ensure_mysql_table()

    def _try_connect_redis(self):
        try:
            import redis as redis_mod
            self._redis = redis_mod.Redis(
                host=settings.redis_host,
                port=settings.redis_port,
                decode_responses=True,
                socket_connect_timeout=2,
            )
            self._redis.ping()
        except Exception:
            self._redis = None

    def _ensure_mysql_table(self):
        try:
            conn = self._mysql_conn()
            try:
                with conn.cursor() as cursor:
                    cursor.execute("SHOW COLUMNS FROM chat_sessions LIKE 'title'")
                    if not cursor.fetchone():
                        cursor.execute("ALTER TABLE chat_sessions ADD COLUMN title VARCHAR(256) AFTER session_id")
                        conn.commit()
            finally:
                conn.close()
        except Exception:
            pass

    def _mysql_conn(self):
        return pymysql.connect(
            host=settings.mysql_host,
            port=settings.mysql_port,
            user=settings.mysql_user,
            password=settings.mysql_password,
            database=settings.mysql_db,
            charset="utf8mb4",
            cursorclass=pymysql.cursors.DictCursor,
        )

    def _redis_key(self, session_id: str) -> str:
        return f"session:{session_id}"

    def get_or_create(self, session_id: str) -> ChatSession:
        session = ChatSession(session_id)

        try:
            conn = self._mysql_conn()
            try:
                with conn.cursor() as cursor:
                    cursor.execute("SELECT messages FROM chat_sessions WHERE session_id = %s", (session_id,))
                    row = cursor.fetchone()
                    if row:
                        session.history = json.loads(row["messages"])
                        return session
            finally:
                conn.close()
        except Exception:
            pass

        if self._redis:
            try:
                data = self._redis.get(self._redis_key(session_id))
                if data:
                    session.history = json.loads(data)
                    return session
            except Exception:
                pass

        if session_id in self._memory:
            return self._memory[session_id]

        self._memory[session_id] = session
        return session

    def save(self, session: ChatSession):
        data = json.dumps(session.history, ensure_ascii=False)
        title = _get_title(session.history)

        try:
            conn = self._mysql_conn()
            try:
                with conn.cursor() as cursor:
                    sql = """
                        INSERT INTO chat_sessions (session_id, title, messages)
                        VALUES (%s, %s, %s)
                        ON DUPLICATE KEY UPDATE title = %s, messages = %s, updated_at = NOW()
                    """
                    cursor.execute(sql, (session.session_id, title, data, title, data))
                    conn.commit()
            finally:
                conn.close()
        except Exception:
            pass

        if self._redis:
            try:
                self._redis.set(self._redis_key(session.session_id), data)
                return
            except Exception:
                pass
        self._memory[session.session_id] = session

    def list_sessions(self) -> list[dict]:
        try:
            conn = self._mysql_conn()
            try:
                with conn.cursor() as cursor:
                    cursor.execute(
                        "SELECT session_id, title, created_at, updated_at, JSON_LENGTH(messages) AS msg_count "
                        "FROM chat_sessions ORDER BY created_at DESC LIMIT 50"
                    )
                    return cursor.fetchall()
            finally:
                conn.close()
        except Exception:
            return []

    def get_messages(self, session_id: str) -> list[dict]:
        try:
            conn = self._mysql_conn()
            try:
                with conn.cursor() as cursor:
                    cursor.execute("SELECT messages FROM chat_sessions WHERE session_id = %s", (session_id,))
                    row = cursor.fetchone()
                    if row:
                        return json.loads(row["messages"])
                    return []
            finally:
                conn.close()
        except Exception:
            return []

    def delete_session(self, session_id: str):
        try:
            conn = self._mysql_conn()
            try:
                with conn.cursor() as cursor:
                    cursor.execute("DELETE FROM chat_sessions WHERE session_id = %s", (session_id,))
                    conn.commit()
            finally:
                conn.close()
        except Exception:
            pass
        self._memory.pop(session_id, None)
        if self._redis:
            try:
                self._redis.delete(self._redis_key(session_id))
            except Exception:
                pass


if __name__ == "__main__":
    mgr = SessionManager()
    mode = "Redis" if mgr._redis else "内存(降级)"
    print(f"[存储模式] {mode}\n")

    session = mgr.get_or_create("test-session-001")
    print(f"会话 ID: {session.session_id}")
    print(f"历史条数: {len(session.history)}\n")

    session.add_turn("你好，帮我推荐一款手机", "好的，请问您的预算是多少？")
    session.add_turn("3000元左右", "为您推荐小米14，3999元，性价比很高。")
    mgr.save(session)

    print("=== list_sessions ===")
    for s in mgr.list_sessions():
        print(f"  {s['session_id']} | {s['title']} | {s['msg_count']}条")

    print("\n=== get_messages ===")
    msgs = mgr.get_messages("test-session-001")
    for m in msgs:
        print(f"  {m['role']}: {m['content'][:50]}")
