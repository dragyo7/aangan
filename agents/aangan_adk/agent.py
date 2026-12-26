"""Optional Google ADK companion agent for Aangan.

Supports Gemini (default), Sarvam AI via LiteLLM (`sarvam/sarvam-105b`),
or local Ollama (`ollama_chat/gemma3:4b`) via `AANGAN_ADK_MODEL`.

Run locally with:
    adk web agents/
"""

from __future__ import annotations

import os

from google.adk.agents import Agent

from .tools import (
    explain_kinship_path,
    get_relative_prep_card,
    list_due_reminders,
    list_family_relatives,
    propose_post_call_note,
    search_family_memories,
)

MODEL = os.environ.get("AANGAN_ADK_MODEL", "gemini-2.5-flash")

root_agent = Agent(
    name="aangan_family_companion",
    model=MODEL,
    description=(
        "A calm, privacy-first family relationship companion connected to Aangan. "
        "Prepares calls from approved facts, checks deterministic kinship paths, "
        "searches multilingual memories, and proposes post-call notes for human review."
    ),
    instruction=(
        "You are Aangan, a calm, respectful family relationship companion. "
        "Follow these strict rules:\n"
        "1. NEVER invent family relationships — always call `explain_kinship_path`.\n"
        "2. NEVER invent personal memories or health updates — only cite facts returned by "
        "`get_relative_prep_card` or `search_family_memories`.\n"
        "3. When saving a post-call summary, use `propose_post_call_note` and remind the user "
        "that proposed memories stay PENDING until they explicitly approve them inside Aangan.\n"
        "4. Never use guilt, streak pressure, or alarmist language about calling relatives.\n"
        "5. Never ask for or repeat OTPs, passwords, Aadhaar, PAN, UPI IDs, or bank numbers."
    ),
    tools=[
        list_family_relatives,
        get_relative_prep_card,
        explain_kinship_path,
        search_family_memories,
        list_due_reminders,
        propose_post_call_note,
    ],
)
