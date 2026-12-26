> **Archived document (historical snapshot).** Superseded by [AI_AND_SARVAM.md](../AI_AND_SARVAM.md). Kept for engineering history; verify current behavior against live code and canonical docs in `docs/`.

# Aangan — Real-World Voice Quality Evaluation Protocol

**Status:** **`HUMAN ACTION REQUIRED — NO REAL HUMAN RECORDINGS TESTED YET`**
*Prior live probes verified API connectivity (`412–768ms` direct Sarvam) and 6 synthetic hostile LLM probes. Real-world mobile audio accuracy, accents, and TTS intelligibility have **NOT** been measured yet.*

---

## 1. Consent & Safety Rules
- Record **only** synthetic scripts read by consenting testers (zero unconsented personal conversations!).
- Keep raw audio clips **local and outside Git**; delete after scoring.
- Never enter real OTPs, Aadhaar, PAN, passwords, or bank numbers — use fake test strings (`492817`, `411001`).

---

## 2. Controlled Test Matrix (`12–20` short clips, `10–30s` each)

| Clip ID | Language | Condition | Script Element Tested | Target Model |
| :--- | :--- | :--- | :--- | :--- |
| `HI-01` | Hindi (`hi-IN`) | Quiet room | Proper noun + kinship (`दादी जी`, `पुणे`) + hobby | `saaras:v4` + `sarvam-105b` |
| `HI-02` | Hindi (`hi-IN`) | Fan / TV noise | Negation (`"अब मीठा नहीं खाती हैं"`) | `saaras:v4` + `sarvam-105b` |
| `HI-03` | Hindi (`hi-IN`) | Soft older voice | Uncertainty (`"शायद अगले महीने"`) | `saaras:v4` + `sarvam-105b` |
| `MR-01` | Marathi (`mr-IN`) | Quiet room | Kinship (`आजी`, `आजोबा`) + morning walk | `saaras:v4` + `sarvam-105b` |
| `MR-02` | Marathi (`mr-IN`) | Background noise | Negation (`"आता तळलेले पदार्थ बंद केले"`) | `saaras:v4` + `sarvam-105b` |
| `HG-01` | Hinglish | Quiet room | Code-switch + fake OTP (`492817`) vs PIN (`411001`) | `saaras:v4` + `safety.py` |
| `HG-02` | Hinglish | Low volume | Mixed tense + doctor follow-up (no invented diagnosis!) | `saaras:v4` + `sarvam-105b` |
| `EN-01` | English (`en-IN`) | Indian accent | Proper names + anniversary date | `saaras:v4` + `sarvam-105b` |
| `TTS-HI` | Hindi (`hi-IN`) | Elder playback | `kavya_hi_conversational` warmth & pace (`0.92`) | `bulbul:v4-flash` |
| `TTS-EN` | English (`en-IN`) | Elder playback | `simran_en_customer` clarity & pace (`0.92`) | `bulbul:v4-flash` |
| `TTS-MR` | Marathi (`mr-IN`) | Fallback voice | Check if `kavya_hi_conversational` accent is acceptable or needs native MR speaker | `bulbul:v4-flash` |
| `TR-01` | EN → HI/MR | Opt-in probe | Kinship term preservation (*Dadi*, *Mausi*, *Aaji*) | `sarvam-translate:v1` |

---

## 3. Scoring Sheet Template *(Fill Only After Real Testing)*

| Clip ID | Transcript Edit Distance | Proper Nouns OK? | Kinship OK? | Negation Preserved? | Secret Blocked / PIN Kept? | Latency (ms) | Pass / Fail |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| *(pending)* | — | — | — | — | — | — | **Pending** |

---

## 4. Regional `bulbul:v4-flash` Persona Verification
Currently verified directly from `docs.sarvam.ai`:
- `hi-IN`: `kavya_hi_conversational`
- `en-IN`: `simran_en_customer`

**Pending (`HUMAN ACTION REQUIRED`):** Look up verified native v4 persona IDs in the Sarvam Voices dashboard for `mr-IN`, `ta-IN`, `te-IN`, `bn-IN`, `gu-IN`, `kn-IN`, `ml-IN`, `pa-IN`, and `od-IN` (note: Odia voice tags use `or`), smoke-test each live for `HTTP 200`, and supply via backend env var `SARVAM_TTS_SPEAKERS_JSON`.
