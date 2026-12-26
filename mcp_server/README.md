# Aangan MCP Server (Model Context Protocol)

Connect your private Aangan family space to **Claude Desktop**, **Cursor**, **Antigravity**, **Gemini CLI**, or **Google ADK (`MCPToolset`)** over stdio.

## Setup (2 minutes)

```bash
cd mcp_server
python -m venv .venv
.venv\Scripts\activate   # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

Set your environment variables (never commit tokens):

```bash
set AANGAN_API_URL=http://127.0.0.1:8000
set AANGAN_ACCESS_TOKEN=<your-bearer-token>
python aangan_mcp.py
```

## Client config example (Claude Desktop / Cursor / Antigravity)

```json
{
  "mcpServers": {
    "aangan": {
      "command": "python",
      "args": ["d:/Apnapan/Call-Family-More/mcp_server/aangan_mcp.py"],
      "env": {
        "AANGAN_API_URL": "https://dragyo7-aangan.vercel.app",
        "AANGAN_ACCESS_TOKEN": "<paste-your-session-token>"
      }
    }
  }
}
```

## Exposed Tools (Scoped & Human-in-the-Loop)
- `list_family_relatives` — directory + deterministic relationship labels
- `get_relative_prep_card` — approved memories, upcoming dates, & starters
- `explain_kinship_path` — deterministic two-person relationship explorer
- `search_family_memories` — source-cited multilingual search
- `list_due_reminders` — active/due call reminders
- `propose_note_from_summary` — saves a note and drafts **pending** proposals (never auto-approves!)
- `create_gentle_reminder` — schedules a recurring check-in reminder
