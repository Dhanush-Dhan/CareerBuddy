# CareerBuddy

An AI career coach for people moving into Data Science, AI and ML. It answers from a
knowledge source of career paths and remembers conversations across server restarts.

```
CareerBuddy/
├── knowledge/              # Knowledge source
│   └── career_paths.md     #   4 paths: Data Scientist, ML Engineer, AI Engineer, MLOps Engineer
├── backend/                # FastAPI + LangChain agent
│   ├── main.py             #   endpoints: POST /new-chat, POST /chat, GET /history/{thread_id}
│   ├── agent.py            #   create_agent + claude-haiku-5-5 + system prompt + SqliteSaver (memory.db)
│   ├── knowledge.py        #   search_career_paths(query) tool
│   ├── requirements.txt
│   └── .env.example        #   ANTHROPIC_API_KEY, FRONTEND_ORIGIN
└── frontend/               # React (Vite) chat UI
    └── src/App.jsx
```

## Run it

**Backend** (Python 3.10+):

```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate   # skip if .venv already exists
pip install -r requirements.txt
cp .env.example .env        # then put your Anthropic API key in .env
uvicorn main:app --reload --port 8000
```

**Frontend** (Node 18+), in a second terminal:

```bash
cd frontend
npm install
npm run dev                 # http://localhost:5173
```

The frontend calls `http://localhost:8000` by default; set `VITE_API_URL` in
`frontend/.env` to change it. CORS allows the origin in `FRONTEND_ORIGIN`.

## How it works

- **Knowledge search:** `search_career_paths` splits `knowledge/career_paths.md` at each
  `## ` heading into one section per path (plus the "Choosing a path" guide), scores each
  against the question — weighting the title and the **Keywords** line most — and returns
  the best-matching sections. Set `KNOWLEDGE_PATH` to load the file from elsewhere.
- **Coach behaviour:** the system prompt makes the agent search before advising, ask about
  the user's background when unknown, recommend one path with reasons, list skills they
  have vs. still need, suggest 2–3 next steps, and stay on career topics.
- **Memory:** `SqliteSaver` checkpoints every thread into `backend/memory.db`, keyed by
  `thread_id`. The browser keeps the current `thread_id` in `localStorage`, and on refresh
  reloads the conversation via `GET /history/{thread_id}` (user messages and agent replies only).
