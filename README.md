# StudyMate AI
Type a request and it gets done: add tasks, list deadlines, mark work complete, plan revision.

## Architecture
Browser → Flask → Claude (chooses a tool) → MCP → Graftcode Gateway → Python methods → SQLite

## Run
1. Install Docker.
2. `cp .env.example .env` and add your Anthropic API key (usage is billed).
3. `docker compose up --build`
4. Open http://localhost:5000. Graftcode Vision is at http://localhost:81.

## Note
Single-user demo with no login. Do not expose it to the internet.
