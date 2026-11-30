from __future__ import annotations

import os
import sqlite3
from pathlib import Path
from typing import Any

import httpx
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = Path(os.getenv("JARVIS_DB_PATH", ROOT / "jarvis_memory.sqlite3"))
FRONTEND = ROOT / "frontend"

app = FastAPI(title="JARVIS AI", version="0.1.0", description="Personal, safety-first assistant API")
app.mount("/static", StaticFiles(directory=FRONTEND), name="static")


def db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with db() as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS memories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            content TEXT NOT NULL,
            category TEXT NOT NULL DEFAULT 'note',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )""")
        conn.execute("""CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )""")


@app.on_event("startup")
def startup() -> None:
    init_db()


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)


class MemoryRequest(BaseModel):
    content: str = Field(min_length=1, max_length=2000)
    category: str = Field(default="note", max_length=50)


class TaskRequest(BaseModel):
    title: str = Field(min_length=1, max_length=500)


def fallback_reply(message: str) -> str:
    text = message.strip()
    lower = text.lower()
    if any(word in lower for word in ("hello", "hi jarvis", "hey jarvis")):
        return "Online. What would you like me to do?"
    if "help" in lower or "what can you do" in lower:
        return "I can chat, create tasks, save notes to memory, help plan workflows, and run safe built-in commands. Sensitive actions require your approval."
    if lower.startswith(("remember ", "save this ", "memory:")):
        note = text.split(":", 1)[1].strip() if ":" in text else text.split(" ", 1)[1].strip()
        with db() as conn:
            conn.execute("INSERT INTO memories(content, category) VALUES (?, ?)", (note, "user-note"))
        return "Saved that to JARVIS memory."
    if lower in ("show my tasks", "show tasks", "list tasks", "my tasks", "tasks"):
        with db() as conn:
            rows = conn.execute("SELECT title, status FROM tasks ORDER BY id DESC LIMIT 20").fetchall()
        if not rows:
            return "You have no tasks yet. Say 'add task followed by the task name' to create one."
        return "Your tasks:\\n" + "\\n".join(f"- {r['title']} [{r['status']}]" for r in rows)
    if lower in ("show my memories", "show memories", "list memories", "my memory", "memory"):
        items = get_memories(limit=20)
        if not items:
            return "Your memory is empty. Say 'remember ...' to save a note."
        return "Saved memories:\\n" + "\\n".join(f"- {m['content']}" for m in items)
    if lower.startswith(("add task ", "task:")):
        title = text.split(":", 1)[1].strip() if ":" in text else text[9:].strip()
        if not title:
            return "Please tell me the task title."
        with db() as conn:
            conn.execute("INSERT INTO tasks(title) VALUES (?)", (title,))
        return f"Task added: {title}"
    if lower.startswith("open "):
        app_name = text[5:].strip()
        return f"I can help you open {app_name}. Android app launching is not connected yet; this is planned for the automation integration."
    return "I understood your message. The AI provider is not configured yet, so I'm using the basic command mode. You can ask me to 'help', 'remember ...', or 'add task ...'."


async def llm_reply(message: str) -> str | None:
    base = os.getenv("JARVIS_LLM_BASE_URL", "").strip()
    model = os.getenv("JARVIS_LLM_MODEL", "").strip()
    key = os.getenv("JARVIS_LLM_API_KEY", "").strip()
    if not base or not model:
        return None
    # API keys stay server-side. Only allow configured provider URLs.
    if not base.startswith(("http://127.0.0.1", "http://localhost", "https://")):
        raise HTTPException(status_code=400, detail="Provider URL must be localhost or HTTPS.")
    memories = get_memories(limit=10)
    context = "\n".join(f"- {m['content']}" for m in memories)
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": "You are JARVIS, a helpful personal assistant. Be concise. Never claim to have executed an action unless a tool result confirms it. Ask for confirmation before sensitive actions. Do not execute trades."},
            {"role": "user", "content": f"Relevant memory:\n{context}\n\nUser message: {message}"}
        ],
        "temperature": 0.4
    }
    headers = {"Authorization": f"Bearer {key}"} if key else {}
    try:
        async with httpx.AsyncClient(timeout=45) as client:
            response = await client.post(base.rstrip("/") + "/chat/completions", json=payload, headers=headers)
            response.raise_for_status()
            data = response.json()
            return data["choices"][0]["message"]["content"]
    except Exception:
        return None


def get_memories(limit: int = 50) -> list[dict[str, Any]]:
    with db() as conn:
        rows = conn.execute("SELECT id, content, category, created_at FROM memories ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    return [dict(row) for row in rows]


@app.get("/")
def home() -> FileResponse:
    return FileResponse(FRONTEND / "index.html")


@app.get("/sw.js")
def service_worker() -> FileResponse:
    return FileResponse(FRONTEND / "sw.js", media_type="application/javascript")


@app.get("/api/health")
def health() -> dict[str, Any]:
    return {"status": "ok", "name": "JARVIS", "version": app.version, "llm_configured": bool(os.getenv("JARVIS_LLM_BASE_URL") and os.getenv("JARVIS_LLM_MODEL"))}


@app.post("/api/chat")
async def chat(request: ChatRequest) -> dict[str, str]:
    answer = await llm_reply(request.message)
    if answer is None:
        answer = fallback_reply(request.message)
    return {"reply": answer, "mode": "llm" if os.getenv("JARVIS_LLM_BASE_URL") and os.getenv("JARVIS_LLM_MODEL") else "fallback"}


@app.get("/api/memory")
def memory_list() -> dict[str, Any]:
    return {"items": get_memories()}


@app.post("/api/memory")
def memory_add(request: MemoryRequest) -> dict[str, Any]:
    with db() as conn:
        cur = conn.execute("INSERT INTO memories(content, category) VALUES (?, ?)", (request.content, request.category))
        item_id = cur.lastrowid
    return {"id": item_id, "saved": True}


@app.delete("/api/memory/{memory_id}")
def memory_delete(memory_id: int) -> dict[str, bool]:
    with db() as conn:
        cur = conn.execute("DELETE FROM memories WHERE id = ?", (memory_id,))
    if cur.rowcount == 0:
        raise HTTPException(status_code=404, detail="Memory not found")
    return {"deleted": True}


@app.get("/api/tasks")
def tasks_list() -> dict[str, Any]:
    with db() as conn:
        rows = conn.execute("SELECT id, title, status, created_at FROM tasks ORDER BY id DESC").fetchall()
    return {"items": [dict(row) for row in rows]}


@app.post("/api/tasks")
def task_add(request: TaskRequest) -> dict[str, Any]:
    with db() as conn:
        cur = conn.execute("INSERT INTO tasks(title) VALUES (?)", (request.title,))
    return {"id": cur.lastrowid, "title": request.title, "status": "pending"}


@app.patch("/api/tasks/{task_id}")
def task_complete(task_id: int) -> dict[str, bool]:
    with db() as conn:
        cur = conn.execute("UPDATE tasks SET status='done' WHERE id=?", (task_id,))
    if cur.rowcount == 0:
        raise HTTPException(status_code=404, detail="Task not found")
    return {"updated": True}
