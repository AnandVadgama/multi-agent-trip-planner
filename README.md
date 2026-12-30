# Yatra Saathi — Multi-Agent AI Travel Planner

> **A production-structured multi-agent travel planning system built with LangGraph, Model Context Protocol (MCP), FastAPI, Groq, and PostgreSQL — featuring dynamic supervisor routing, input guardrails, live MCP tool integrations, and Human-in-the-Loop (HITL) approval.**

---

## Why This Project Stands Out (10-Second Overview)

| Capability | Implementation |
| :--- | :--- |
| **Dynamic Supervisor + Guardrail** | Single-pass LLM classifier blocks off-topic/unsafe requests and routes only the required specialist agents (`flight`, `hotel`, `weather`, `budget`, `itinerary`). |
| **Multi-Server MCP Architecture** | Connects `MultiServerMCPClient` to **3 independent MCP servers**: Tavily (`streamable_http`), AviationStack (`stdio`), and a custom FastMCP OpenWeather server (`stdio`) with per-server fault isolation. |
| **Human-in-the-Loop (HITL)** | Uses LangGraph `interrupt()` to pause after drafting the itinerary, checkpoint state to PostgreSQL (`PostgresSaver`), and resume via `Command(resume=...)` with approval or revision feedback. |
| **Resilient & Modular Design** | Clean `tripmate/` package (`api/`, `graph/`, `mcp/`), lazy cached graph/LLM initialization, bounded context passing, and graceful fallbacks when live APIs are unavailable. |

---

## System Architecture

```mermaid
flowchart LR
    A[User Query] --> B[Supervisor & Guardrail]
    B -->|Blocked| X[Guardrail Blocked] --> E[END]
    B -->|Allowed: Dynamic Subset| C[Flight Agent<br/>AviationStack MCP]
    C --> D[Hotel Agent<br/>Tavily MCP]
    D --> W[Weather Agent<br/>Custom Weather MCP]
    W --> F[Budget Agent]
    F --> G[Itinerary Agent]
    G --> H{Human Approval<br/>LangGraph interrupt}
    H -->|Approved / Revision Feedback| I[Final Agent]
    I --> E
```

### How the Workflow Executes
1. **`supervisor`** ([`supervisor.py`](tripmate/graph/agents/supervisor.py)): Validates the request against the travel-planning guardrail and extracts `trip_constraints` + `selected_agents`.
2. **Specialist Agents** ([`routing.py`](tripmate/graph/routing.py)): Conditionally executes only the selected specialists in order (`flight_agent` → `hotel_agent` → `weather_agent` → `budget_agent` → `itinerary_agent`).
3. **`human_approval`** ([`approval.py`](tripmate/graph/agents/approval.py)): Pauses execution with `interrupt()` and returns the draft itinerary + `thread_id` to the UI. State is persisted in PostgreSQL via `PostgresSaver`.
4. **`final_agent`** ([`final.py`](tripmate/graph/agents/final.py)): Resumes the checkpointed thread and produces the polished final plan incorporating user approval or revision notes.

---

## Tech Stack

- **Orchestration:** LangGraph (`StateGraph`, `interrupt`, `Command`, `PostgresSaver`), LangChain Core
- **LLM Inference:** Groq (`langchain-groq`, configurable via `GROQ_MODEL`)
- **Tool Protocol:** Model Context Protocol (`mcp`, `langchain-mcp-adapters`)
  - **Hotels / Web:** Tavily MCP (`streamable_http`)
  - **Flights / Airports:** AviationStack MCP (`stdio` via `uvx aviationstack-mcp`)
  - **Weather / Forecast:** Custom FastMCP Server ([`weather_server.py`](tripmate/mcp/weather_server.py)) backed by OpenWeatherMap
- **Backend & Persistence:** FastAPI, Uvicorn, Pydantic v2, PostgreSQL (`psycopg` v3)
- **Frontend:** Vanilla HTML/CSS/JS, `marked.js` (Markdown rendering), `html2pdf.js` (PDF export)
- **Tooling & Packaging:** `uv`, `pyproject.toml`, Docker

---

## Project Structure

```text
multi-agent-trip-planner/
├── app.py                          # FastAPI entrypoint (`uvicorn app:app`)
├── pyproject.toml                  # Project metadata & dependencies (uv)
├── requirements.txt                # Pinned Python dependencies
├── Dockerfile                      # Containerized deployment
├── static/
│   ├── script.js                   # Frontend workflow, HITL review & PDF export
│   └── style.css                   # Editorial minimal UI styling
├── templates/
│   └── index.html                  # Single-page Yatra Saathi interface
├── tests/
│   └── test_structure.py           # Unit tests for routing, schemas, graph & serialization
└── tripmate/
    ├── config.py                   # Env loading, SSL certs, DB URL & path constants
    ├── llm.py                      # Cached ChatGroq client & JSON extraction helpers
    ├── api/
    │   ├── routes.py               # FastAPI factory & HTTP endpoints
    │   └── schemas.py              # Pydantic request models
    ├── graph/
    │   ├── state.py                # TravelState TypedDict & agent constants
    │   ├── routing.py              # Dynamic conditional edge routers
    │   ├── workflow.py             # Graph assembly, PostgresSaver & run/resume API
    │   └── agents/                 # Supervisor, specialists, HITL & finalizer nodes
    └── mcp/
        ├── client.py               # MultiServerMCPClient & isolated tool loaders
        └── weather_server.py       # Custom FastMCP stdio weather server
```

---

## Quick Start

### 1. Clone & Install with `uv`
```bash
git clone https://github.com/AnandVadgama/multi-agent-trip-planner.git
cd multi-agent-trip-planner

uv venv --python 3.13
uv sync
```

### 2. Configure `.env`
Create a `.env` file in the project root:

```env
GROQ_API_KEY=your_groq_api_key
DATABASE_URL=postgresql://postgres:your_password@localhost:5432/multi-agent?sslmode=disable

TAVILY_API_KEY=your_tavily_api_key
AVIATION_STACK_API_KEY=your_aviationstack_api_key
OPENWEATHER_API_KEY=your_openweather_api_key

# Optional: override the default Groq model
# GROQ_MODEL=llama-3.3-70b-versatile
```

> **Tip for local Docker Postgres:** Include `?sslmode=disable` in `DATABASE_URL` (for cloud Postgres like Render/Neon, `sslmode=require` is applied automatically).

### 3. Run the Application
```bash
uv run uvicorn app:app --reload
```
Open **http://127.0.0.1:8000** in your browser.

### Docker
```bash
docker build -t yatra-saathi .
docker run -p 8000:8000 --env-file .env yatra-saathi
```

---

## API Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/` | Serves the Yatra Saathi web interface |
| `POST` | `/api/travel` | Starts a travel-planning graph run and pauses at HITL approval |
| `POST` | `/api/travel/approve` | Resumes a paused `thread_id` with `approved: true/false` and optional `feedback` |
| `GET` | `/health` | Health check returning active features |

---

## Running Tests

```bash
.venv/bin/python -m unittest discover -s tests -v
```

---

## License

See [LICENSE](LICENSE) for details.
