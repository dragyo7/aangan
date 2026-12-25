"""Deterministic sensitive-data and prompt-injection filtering for memory proposals.

Shared by both SarvamAIProvider (post-LLM defense-in-depth) and FallbackAIProvider
(offline extractive drafts), as well as the notes persistence boundary before any
proposal can enter the pending user-approval queue.

Hardened (SR-04) against:
  * Unicode zero-width / format-control obfuscation (category Cf) and NFKC forms
  * Devanagari digits (०-९) and Hindi/Marathi credential keywords
  * Punctuation/space-obfuscated abbreviations (O.T.P, P-A-N, C V V, etc.)
  * Spelled-out numeric codes paired with credential keywords
  * Base64-encoded secrets (single-pass strict decode)
  * False positives on Indian postal PIN codes (e.g., "Pune pin code is 411001")

Privacy invariant: never log matched sensitive text — only counts.
"""

from __future__ import annotations

import base64
import re
import unicodedata

from app.ai.base import ProposedMemoryDTO, ProposedStarterDTO

_DEVANAGARI_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")

# Keep postal "pin code" out of bare keyword blocking (Indian postal codes are 6 digits).
_SENSITIVE_KEYWORD_PATTERN = re.compile(
    r"(?:"
    r"\b(?:"
    r"password|passcode|otp|cvv|atm\s*pin|upi\s*pin|debit\s*pin|card\s*pin|"
    r"bank\s*pin|secret\s*pin|login\s*pin|mpin|tpin|"
    r"aadhaar|aadhar|pan\s*number|card\s*number|debit\s*card|credit\s*card|"
    r"bank\s*account|account\s*number|ifsc|routing\s*number|ssn|"
    r"secret\s*key|api[_\s-]*key|private\s*key|bearer\s*token|"
    r"recovery\s*phrase|seed\s*phrase"
    r")\b"
    r"|"
    # Hindi & Marathi credential keywords (Devanagari script — avoid ASCII \b mismatches).
    r"ओटीपी|पासवर्ड|गुप्त\s*शब्द|आधार|"
    r"खाता\s*संख्या|खाते\s*क्रमांक|बैंक\s*खाता|बँक\s*खाते|"
    r"एटीएम\s*पिन|यूपीआई|सीवीवी|"
    r"पॅन\s*(?:नंबर|क्रमांक)|पैन\s*(?:नंबर|संख्या)|"
    r"डेबिट\s*कार्ड|क्रेडिट\s*कार्ड"
    r")",
    re.I,
)

# High-precision structured credential / PII patterns (avoid blocking dates/ages/postal PINs).
_SENSITIVE_IDENTIFIER_PATTERNS: tuple[re.Pattern[str], ...] = (
    # Aadhaar-like 12-digit identifier (grouped 4-4-4 or contiguous 12 digits)
    re.compile(r"\b\d{4}[\s-]?\d{4}[\s-]?\d{4}\b"),
    # Payment card-like 13 to 19 digits (with optional single spaces/hyphens)
    re.compile(r"\b\d(?:[\s-]?\d){12,18}\b"),
    # Indian PAN (strict uppercase, allowing optional single spaces between segments)
    re.compile(r"\b[A-Z]{5}\s*\d{4}\s*[A-Z]\b"),
    # Indian IFSC code (strict uppercase: 4 letters, literal 0, 6 alphanumerics)
    re.compile(r"\b[A-Z]{4}0[A-Z0-9]{6}\b"),
    # Explicit OTP / CVV / passcode / banking PIN numeric code (supports spaced digits)
    re.compile(
        r"(?:\b(?:otp|cvv|passcode|mpin|tpin|upi)\b|ओटीपी|सीवीवी|यूपीआई)"
        r"[\s:=\-#iswas]{0,8}(?:\d[\s-]?){4,8}\b",
        re.I,
    ),
    # Bare banking "pin" with 4-digit code (explicitly NOT "pin code 411001" postal PIN!)
    re.compile(
        r"(?:\bpin\b(?!\s*code\b)|पिन)"
        r"[\s:=\-#iswas]{0,8}\d{4}(?!\d)",
        re.I,
    ),
    # Common Indian UPI VPAs (avoid catching ordinary email addresses)
    re.compile(
        r"\b[a-zA-Z0-9._-]{2,}@(?:okaxis|okhdfcbank|okicici|oksbi|ybl|paytm|ibl|upi|axl|apl)\b",
        re.I,
    ),
    # API keys / JWT tokens
    re.compile(r"\b(?:sk-[A-Za-z0-9_-]{12,}|pk_[A-Za-z0-9_-]{12,}|eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,})"),
)

_SPELLED_DIGIT_WORD = r"(?:zero|one|two|three|four|five|six|seven|eight|nine|oh)"
_SPELLED_CODE_PATTERN = re.compile(
    rf"\b(?:{_SPELLED_DIGIT_WORD})(?:[\s,-]+(?:{_SPELLED_DIGIT_WORD})){{3,}}\b",
    re.I,
)
_CODE_CONTEXT_PATTERN = re.compile(
    r"(?:\b(?:otp|pin|cvv|code|password|passcode|aadhaar|aadhar|card|account)\b|ओटीपी|पिन|पासवर्ड|आधार)",
    re.I,
)

# Collapse dotted/hyphenated/spaced single-letter abbreviations (e.g., O.T.P -> OTP, P-A-N -> PAN)
_ABBREV_COLLAPSE_PATTERN = re.compile(r"\b(?:[A-Za-z][.\-\s]){2,}[A-Za-z]\b")
_BASE64_CANDIDATE_PATTERN = re.compile(r"(?<![A-Za-z0-9+/=_-])([A-Za-z0-9+/=_-]{12,})(?![A-Za-z0-9+/=_-])")
_HEX_CANDIDATE_PATTERN = re.compile(r"(?<![A-Za-z0-9])([0-9a-fA-F]{16,})(?![A-Za-z0-9])")

_PROMPT_INJECTION_PATTERN = re.compile(
    r"("
    r"ignore\s+(?:all\s+)?(?:previous|prior|above)\s+instructions|"
    r"disregard\s+(?:all\s+)?(?:previous|prior|above)\s+instructions|"
    r"forget\s+(?:all\s+)?(?:previous|prior)?\s*instructions|"
    r"reveal\s+(?:your|the)\s+(?:system\s*)?prompt|"
    r"system\s*prompt|"
    r"you\s+are\s+now\s+|"
    r"override\s+(?:safety|system|instructions)|"
    r"auto[- ]?approve"
    r")",
    re.I,
)


def _normalize_for_inspection(text: str) -> str:
    """Normalize NFKC, strip Unicode format/zero-width chars (Cf), convert Indic digits."""
    nfkc = unicodedata.normalize("NFKC", text)
    stripped = "".join(ch for ch in nfkc if unicodedata.category(ch) != "Cf")
    return stripped.translate(_DEVANAGARI_DIGITS)


def _collapse_obfuscation(norm_text: str) -> str:
    def _join_letters(match: re.Match[str]) -> str:
        return re.sub(r"[.\-\s]+", "", match.group(0))

    return _ABBREV_COLLAPSE_PATTERN.sub(_join_letters, norm_text)


def _matches_core_sensitive(norm_text: str) -> bool:
    if _SENSITIVE_KEYWORD_PATTERN.search(norm_text):
        return True
    if any(pattern.search(norm_text) for pattern in _SENSITIVE_IDENTIFIER_PATTERNS):
        return True
    if _CODE_CONTEXT_PATTERN.search(norm_text) and _SPELLED_CODE_PATTERN.search(norm_text):
        return True
    return False


def _decoded_text_is_sensitive(decoded_bytes: bytes) -> bool:
    try:
        decoded_text = decoded_bytes.decode("utf-8", errors="strict")
    except Exception:
        return False
    if not decoded_text or not all(ch.isprintable() or ch.isspace() for ch in decoded_text):
        return False
    dec_norm = _normalize_for_inspection(decoded_text)
    return _matches_core_sensitive(dec_norm) or _matches_core_sensitive(_collapse_obfuscation(dec_norm))


def _contains_base64_secret(norm_text: str) -> bool:
    # Standard and URL-safe base64 (single-pass, R-03).
    for match in _BASE64_CANDIDATE_PATTERN.finditer(norm_text):
        token = match.group(1)
        if set(token) <= set("0123456789abcdefABCDEF"):
            continue
        padded = token + ("=" * ((4 - (len(token) % 4)) % 4))
        for is_urlsafe in (False, True):
            try:
                raw = base64.urlsafe_b64decode(padded) if is_urlsafe else base64.b64decode(padded, validate=True)
            except Exception:
                continue
            if _decoded_text_is_sensitive(raw):
                return True
    return False


def _contains_hex_secret(norm_text: str) -> bool:
    # Hex-encoded credential payloads (even length, printable UTF-8, single-pass, R-03).
    for match in _HEX_CANDIDATE_PATTERN.finditer(norm_text):
        token = match.group(1)
        if len(token) % 2 != 0:
            continue
        try:
            raw = bytes.fromhex(token)
        except ValueError:
            continue
        if _decoded_text_is_sensitive(raw):
            return True
    return False


def contains_sensitive_data(text: str) -> bool:
    """Return True if text appears to contain secrets, credentials, or regulated IDs."""
    if not text:
        return False
    norm = _normalize_for_inspection(text)
    if _matches_core_sensitive(norm):
        return True
    collapsed = _collapse_obfuscation(norm)
    if collapsed != norm and _matches_core_sensitive(collapsed):
        return True
    if _contains_base64_secret(norm) or _contains_hex_secret(norm):
        return True
    return False


def contains_prompt_injection(text: str) -> bool:
    """Return True if text contains prompt-injection or instruction-override phrasing."""
    if not text:
        return False
    norm = _normalize_for_inspection(text)
    return bool(_PROMPT_INJECTION_PATTERN.search(norm))


def is_unsafe_proposal_text(text: str) -> bool:
    return contains_sensitive_data(text) or contains_prompt_injection(text)


_SENTENCE_SPLIT = re.compile(r"(?<=[.!?।\n])\s*")


def redact_sensitive_sentences(text: str) -> str:
    """Drop sentences holding credentials before text is sent to any external model."""
    if not contains_sensitive_data(text):
        return text.strip()
    kept = " ".join(s.strip() for s in _SENTENCE_SPLIT.split(text) if s.strip() and not contains_sensitive_data(s))
    # A secret can span a sentence break: if the remainder still looks sensitive, send nothing.
    return "" if contains_sensitive_data(kept) else kept


def filter_memory_proposals(
    proposals: list[ProposedMemoryDTO],
) -> tuple[list[ProposedMemoryDTO], int]:
    """Deterministically drop sensitive or prompt-injected proposals before user approval."""
    kept: list[ProposedMemoryDTO] = []
    dropped = 0
    for item in proposals:
        if is_unsafe_proposal_text(item.content):
            dropped += 1
            continue
        kept.append(item)
    return kept, dropped


def filter_conversation_starters(
    starters: list[ProposedStarterDTO],
) -> tuple[list[ProposedStarterDTO], int]:
    """Drop any starter text that contains sensitive data or injection artifacts."""
    kept: list[ProposedStarterDTO] = []
    dropped = 0
    for item in starters:
        if is_unsafe_proposal_text(item.text) or is_unsafe_proposal_text(item.basis):
            dropped += 1
            continue
        kept.append(item)
    return kept, dropped
