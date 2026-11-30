"""CareerBuddy FastAPI backend."""

import os
import uuid
from pathlib import Path

from dotenv import load_dotenv

# Must run before the agent creates its Anthropic client. Read once at startup:
# restart the server after editing .env.
load_dotenv(Path(__file__).resolve().parent / ".env", override=True)
if not os.getenv("ANTHROPIC_API_KEY", "").strip() or "your-" in os.getenv("ANTHROPIC_API_KEY", ""):
    raise RuntimeError("ANTHROPIC_API_KEY is missing in backend/.env")

from fastapi import FastAPI, HTTPException  # noqa: E402
from fastapi.middleware.cors import CORSMiddleware  # noqa: E402
from langchain_core.messages import AIMessage, HumanMessage  # noqa: E402
from pydantic import BaseModel  # noqa: E402

from agent import agent  # noqa: E402

app = FastAPI(title="CareerBuddy")

origins = [o.strip() for o in os.getenv("FRONTEND_ORIGIN", "http://localhost:5173").split(",")]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatRequest(BaseModel):
    thread_id: str
    message: str


def _config(thread_id: str) -> dict:
    return {"configurable": {"thread_id": thread_id}}


def _text(msg) -> str:
    """Plain text of a message, skipping tool-call and thinking blocks."""
    return msg.text.strip() if isinstance(msg.text, str) else msg.text().strip()


@app.post("/new-chat")
def new_chat():
    return {"thread_id": str(uuid.uuid4())}


@app.post("/chat")
def chat(req: ChatRequest):
    if not req.message.strip():
        raise HTTPException(status_code=400, detail="Message is empty.")
    try:
        result = agent.invoke(
            {"messages": [{"role": "user", "content": req.message}]},
            config=_config(req.thread_id),
        )
    except Exception as e:  # surface model/API failures to the frontend
        raise HTTPException(status_code=502, detail=f"Agent error: {e}") from e
    reply = _text(result["messages"][-1])
    return {"reply": reply}


@app.get("/history/{thread_id}")
def history(thread_id: str):
    state = agent.get_state(_config(thread_id))
    messages = state.values.get("messages", []) if state and state.values else []
    out = []
    for m in messages:
        if isinstance(m, HumanMessage):
            role = "user"
        elif isinstance(m, AIMessage):
            role = "assistant"
        else:
            continue  # tool results
        content = _text(m)
        if content:  # skip AI turns that only call a tool
            out.append({"role": role, "content": content})
    return out
