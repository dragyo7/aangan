# Aangan Google ADK Companion Agent

An optional, standalone **Google Agent Development Kit (`google-adk`)** package that keeps Aangan's production FastAPI/Vercel bundle ultra-light while letting developers run an intelligent multi-model family agent locally with `adk web` or `adk run`.

## Quickstart

```bash
cd agents
python -m venv .venv
.venv\Scripts\activate   # macOS/Linux: source .venv/bin/activate
pip install -r aangan_adk/requirements.txt
```

Pick ANY model backend:

```bash
# Option A: Google Gemini
set GOOGLE_API_KEY=<your-key>
set AANGAN_ADK_MODEL=gemini-2.5-flash

# Option B: Sarvam 105B via LiteLLM (requires litellm>=1.112.0)
set SARVAM_API_KEY=<your-key>
set AANGAN_ADK_MODEL=litellm/sarvam/sarvam-105b

# Option C: 100% Local Ollama (zero cloud API key)
set AANGAN_ADK_MODEL=litellm/ollama_chat/gemma3:4b
```

Connect to your Aangan instance:

```bash
set AANGAN_API_URL=http://127.0.0.1:8000
set AANGAN_ACCESS_TOKEN=<your-session-token>
adk web .
```

> All memory updates remain **propose-only**: nothing enters a relative's profile until a human approves it inside Aangan.
