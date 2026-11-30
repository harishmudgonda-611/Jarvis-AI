# JARVIS-AI

Personal Android-first AI assistant: voice interface, chat, task planning, memory, safe tools, and verification. Designed for mobile use and local-first operation.

## Status

**MVP scaffold in progress.** The current version provides a mobile PWA, a FastAPI backend, SQLite memory, a safe command router, browser voice input/output, and tests. AI provider integration is configurable and optional.

## Quick start

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn backend.app:app --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000`.

## Android

Run the backend on a device or computer reachable from your phone, then open its address in Chrome. Voice input requires browser support and microphone permission. Speech output uses the browser's speech synthesis.

## Safety

- No financial/trading execution.
- No sending messages, publishing, deleting, purchases, or other sensitive actions without explicit confirmation.
- Tool execution is allowlisted.
- Never place API keys in frontend code or commit secrets.

## Configuration

Optional OpenAI-compatible API settings are read from environment variables:

- `JARVIS_LLM_BASE_URL`
- `JARVIS_LLM_API_KEY`
- `JARVIS_LLM_MODEL`

Without them, JARVIS uses its built-in local command/planning fallback.

## Roadmap

See [ROADMAP.md](ROADMAP.md).
