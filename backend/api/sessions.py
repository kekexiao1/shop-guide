from fastapi import APIRouter, HTTPException
from backend.core.session import SessionManager

router = APIRouter(prefix="/api/sessions")
_session_mgr = SessionManager()


@router.get("")
def list_sessions():
    return _session_mgr.list_sessions()


@router.get("/{session_id}")
def get_session(session_id: str):
    msgs = _session_mgr.get_messages(session_id)
    if not msgs:
        raise HTTPException(status_code=404, detail="会话不存在")
    session = _session_mgr.get_or_create(session_id)
    return {
        "session_id": session_id,
        "messages": msgs,
    }


@router.delete("/{session_id}")
def delete_session(session_id: str):
    _session_mgr.delete_session(session_id)
    return {"status": "ok"}
