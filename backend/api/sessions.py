from fastapi import APIRouter, HTTPException, Query
from backend.core.session import SessionManager

router = APIRouter(prefix="/api/sessions")
_session_mgr = SessionManager()


@router.get("")
def list_sessions(limit: int = Query(20, ge=1, le=50), offset: int = Query(0, ge=0)):
    return _session_mgr.list_sessions(limit=limit, offset=offset)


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
