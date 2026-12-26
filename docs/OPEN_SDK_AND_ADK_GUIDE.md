# Open SDK, Google ADK & MCP Ecosystem Guide

Aangan is intentionally **open, modular, and zero-lock-in**. Its production FastAPI backend stays razor-thin (9 dependencies, fast Vercel cold starts), while supporting open LLM endpoints, open data standards, **Model Context Protocol (MCP)**, and **Google ADK (Agent Development Kit)**.

---

## 1. Open-Source AI & Agent SDK Comparison for Aangan

| SDK / Framework | Setup Effort | FastAPI / Serverless Fit | Multi-Model / Local | Role in Aangan |
| --- | --- | --- | --- | --- |
| **OpenAI-Compatible HTTP (`httpx`)** | **1 min** (3 env vars, **0 new deps**) | Excellent (tiny bundle) | Ollama, Gemini, Groq, OpenRouter, vLLM, LM Studio | **Built into backend** ([openai_compat.py](../backend/app/ai/openai_compat.py)) |
| **Sarvam AI (`sarvamai` / REST)** | **1 min** (1 API key) | Excellent (primary Indic stack) | `saaras:v4`, `sarvam-105b`, `bulbul:v4-flash`, `sarvam-translate:v1` | **Primary production provider** ([sarvam.py](../backend/app/ai/sarvam.py)) |
| **Model Context Protocol (`mcp` / FastMCP)** | **2 min** | Runs as local stdio bridge (zero backend bloat) | Works with Claude Desktop, Cursor, Antigravity, Gemini CLI, Google ADK | **Included** ([mcp_server/](../mcp_server/README.md)) |
| **Google ADK (`google-adk`)** | **3 min** (`adk web`) | Separate companion package (avoids bloating Vercel) | Gemini native + **LiteLLM** (`sarvam/sarvam-105b`, `ollama_chat/...`) | **Included** ([agents/aangan_adk/](../agents/aangan_adk/README.md)) |
| **PydanticAI** | Low (`pip install pydantic-ai`) | Very clean match with FastAPI/Pydantic | OpenAI, Gemini, Anthropic, Ollama, Groq | Recommended if refactoring multi-step tool-calling inside FastAPI later |
| **LiteLLM** | Low (`pip install litellm`) | Medium (adds large model registry) | 100+ providers incl. **Sarvam AI (`sarvam/sarvam-105b`)** | Used cleanly inside optional `agents/aangan_adk/` |
| **LangGraph** | High (state graphs + checkpointers) | Heavy for Aangan's linear review flows | Broad | **Skip for now** — unnecessary boilerplate for propose-and-approve notes |

---

## 2. Open Data Portability Standards (Zero Lock-In)

| Standard | Endpoint / Location | Compatible Open & Consumer Apps |
| --- | --- | --- |
| **RFC 5545 `.ics` Calendar Feed** | `GET /api/v1/calendar/feed/{token}.ics` (`?festivals=1`, `?alarms=0`, `?download=1`) | Google Calendar, Apple Calendar, Outlook, Thunderbird, Nextcloud |
| **RFC 6350 vCard `.vcf`** | Family page & Settings (`Import .vcf` / `Export .vcf` + Android Contact Picker) | Android Contacts, iPhone Contacts, Google Contacts, Thunderbird |
| **GEDCOM 5.5.1 UTF-8 `.ged`** | `GET /api/v1/relatives/export.ged` (Family Tree & Settings) | Gramps (open-source), FamilySearch, Ancestry, Webtrees, RootsMagic |
| **Full Account JSON Export** | `GET /api/v1/auth/export` (Settings → Export My Data) | Complete portable backup (minus secrets & token hashes) |

---

## 3. Quickstart: Run Aangan 100% Locally with Ollama (Zero Cloud Keys)

```bash
# 1. Start Ollama and pull a compact model
ollama pull gemma3:4b

# 2. Configure backend env (backend/.env.local)
AI_PROVIDER=openai_compat
OPENAI_COMPAT_BASE_URL=http://localhost:11434/v1
OPENAI_COMPAT_MODEL=gemma3:4b
# OPENAI_COMPAT_API_KEY not needed for Ollama

# 3. Start Aangan normally — notes, memory proposals, starters, and translation run locally!
```

To use **Google Gemini**, **Groq**, or **OpenRouter** through the exact same adapter:

```bash
# Example: Google Gemini OpenAI-compatible endpoint
AI_PROVIDER=openai_compat
OPENAI_COMPAT_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai/
OPENAI_COMPAT_API_KEY=<your-gemini-key>
OPENAI_COMPAT_MODEL=gemini-2.5-flash
```

---

## 4. Quickstart: MCP Server & Google ADK

- **MCP Server** (connect Claude Desktop / Cursor / Antigravity / Gemini CLI): see [mcp_server/README.md](../mcp_server/README.md).
- **Google ADK Agent** (run `adk web` with Gemini, Sarvam 105B via LiteLLM, or local Ollama): see [agents/aangan_adk/README.md](../agents/aangan_adk/README.md).

Both bridges strictly preserve Aangan's invariants:
- Deterministic kinship lookups (never LLM-guessed)
- Source-cited approved memories only
- **Propose-only** notes (humans explicitly approve every memory inside Aangan)
- Zero hardcoded tokens or secrets
