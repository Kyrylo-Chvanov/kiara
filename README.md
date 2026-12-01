# Kiara

Kiara is a LLM Chat Bot.

## Run with adk web

```bash
uv sync
echo "GOOGLE_API_KEY=your-key" > .env
cd src
uv run adk web
```

## Run the API for the chat widget

```bash
uv sync
echo "GOOGLE_API_KEY=your-key" > .env
uv run uvicorn kiara.server:app --port 8000
```

It serves the agents (ADK endpoints such as `/run_sse`) and the operator panel endpoints:

- `GET /handoffs`: conversations waiting for a member of the team, and the ones already attended.
- `POST /handoffs/{number}/attend`: marks a handoff as attended.

Optional environment variables:

- `KIARA_ALLOWED_ORIGINS`: origins allowed to call the API, separated by commas (default `http://localhost:5173`).
- `KIARA_DB_PATH`: SQLite database for incidents and handoffs (default `src/kiara/kiara.db`).

## Run the tests

```bash
uv run pytest
```
