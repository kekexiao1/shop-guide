import time
import json
import uuid
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from backend.core.retriever import ProductRetriever
from backend.core.generator import AnswerGenerator
from backend.core.session import SessionManager
from backend.utils.intent import classify_intent


class ChatRequest(BaseModel):
    session_id: str | None = None
    query: str


class ProductItem(BaseModel):
    sku_id: str
    title: str
    price: float
    match_score: float


class ChatResponse(BaseModel):
    session_id: str
    answer: str
    products: list[ProductItem]
    latency_ms: int


router = APIRouter(prefix="/api")

_retriever = ProductRetriever()
_generator = AnswerGenerator()
_session_mgr = SessionManager()


def _do_retrieve(query: str, session_id: str):
    session = _session_mgr.get_or_create(session_id)
    history = session.get_history_text(max_turns=3)
    products = _retriever.retrieve(query, top_k=10)
    return products, history, session


def _build_product_items(products: list) -> list[ProductItem]:
    return [
        ProductItem(
            sku_id=p["sku_id"],
            title=p["title"],
            price=p["price"],
            match_score=p["match_score"],
        )
        for p in products
    ]


@router.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest):
    if not req.query or not req.query.strip():
        raise HTTPException(status_code=400, detail="query 不能为空")

    t0 = time.time()
    session_id = req.session_id or str(uuid.uuid4())

    products, history, session = _do_retrieve(req.query, session_id)
    intent = classify_intent(req.query)
    result = _generator.generate(req.query, products, history, intent=intent)

    session.add_turn(req.query, result["answer"])
    _session_mgr.save(session)

    latency_ms = int((time.time() - t0) * 1000)

    return ChatResponse(
        session_id=session_id,
        answer=result["answer"],
        products=_build_product_items(products),
        latency_ms=latency_ms,
    )


@router.post("/chat/stream")
def chat_stream(req: ChatRequest):
    if not req.query or not req.query.strip():
        raise HTTPException(status_code=400, detail="query 不能为空")

    session_id = req.session_id or str(uuid.uuid4())
    products, history, session = _do_retrieve(req.query, session_id)
    intent = classify_intent(req.query)

    def event_stream():
        yield f"data: {json.dumps({'type': 'session_id', 'content': session_id}, ensure_ascii=False)}\n\n"
        yield f"data: {json.dumps({'type': 'intent', 'content': intent}, ensure_ascii=False)}\n\n"
        yield f"data: {json.dumps({'type': 'products', 'content': [p.dict() for p in _build_product_items(products)]}, ensure_ascii=False)}\n\n"

        full_answer = ""
        for token in _generator.generate_stream(req.query, products, history, intent=intent):
            full_answer += token
            yield f"data: {json.dumps({'type': 't', 'content': token}, ensure_ascii=False)}\n\n"

        session.add_turn(req.query, full_answer)
        _session_mgr.save(session)
        yield f"data: {json.dumps({'type': 'done'}, ensure_ascii=False)}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")
