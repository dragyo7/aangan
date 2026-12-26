> **Archived document (historical snapshot).** Superseded by [ARCHITECTURE.md](../ARCHITECTURE.md). Kept for engineering history; verify current behavior against live code and canonical docs in `docs/`.

# Aangan — Deep Kinship Engine Audit

**Date:** 2026-12-25
**Scope:** [backend/app/kinship/terminology.py](../../backend/app/kinship/terminology.py) & [backend/app/kinship/engine.py](../../backend/app/kinship/engine.py)
**Regression Tests:** [backend/tests/test_kinship.py](../../backend/tests/test_kinship.py) + [backend/tests/test_kinship_matrix.py](../../backend/tests/test_kinship_matrix.py) (**`34/34` backend tests pass**).

---

## 1. Systemic Audit Findings

| Area | Before Audit | Root Cause | Status |
| :--- | :--- | :--- | :---: |
| **Same-sex spouses: `("U", "B", "S")`** *(all 4 combinations)* | Male spouse of `Chacha` returned **`"Paternal Aunt (by marriage) · Chachi / Tai ji"`** with **`confidence="exact"`**! Same error for `Bua`+wife, `Mama`+husband, `Mausi`+wife. | Branched on `mid_g` (uncle/aunt's gender) instead of `target_g` (spouse's actual gender). | **FIXED** — branches on `(first_g, target_g)`; traditional Hindi term + `exact` only when opposite binary gender; gender-accurate English + `indian=None` + `confidence="partial"` for same-sex/non-binary. |
| **Same-sex spouses: `("B", "S")`** *(sibling's spouse)* | Male spouse of `Brother` returned **`"Sister-in-law · Bhabhi"`** (`exact`); female spouse of `Sister` returned **`"Brother-in-law · Jija ji"`** (`exact`). | Same root cause: ignored `target_g`. | **FIXED** — English derived from `target_g`; `"Bhabhi"` only for `(male, female)`, `"Jija ji"` only for `(female, male)`; else `None` + `partial`. |
| **Non-binary & unspecified spouses** | `("U", "B", "S")` and `("B", "S")` returned binary gendered Hindi terms marked **`exact`** even when `target_g` was `non_binary` or `unspecified`! | Same root cause. | **FIXED** — neutral English label, `indian=None`, `confidence="partial"`. |
| **Great-Aunt / Great-Uncle `("U", "U", "B")`** | Paternal great-uncle returned `"Dada / Nana Chacha"` (included **Nana** on paternal side!) with **`exact`** confidence. | Copy-paste string & ignored grandparent `path_genders[1]` lineage. | **FIXED** — side-clean Hindi label (`Dada ji` vs `Nana ji`) and `confidence="partial"` (since parent's maternal vs paternal grandparent isn't separated). |
| **Great-Grandchild `("D", "D", "D")`** | Returned dual `"Parpota / Parnaati"` with **`exact`** confidence! | `_pick_gendered` hardcodes `exact` for binary `target_g`. | **FIXED** — explicitly marked `confidence="partial"` until maternal/paternal sub-lineage is resolved. |
| **Dead code in `compute_generations()`** | 11 lines of unused `pair_types`/`parents_of`/`children_of` copy-pasted from `derive_kinship`. | Refactoring leftover. | **FIXED** — removed cleanly. |
| **Paternal vs. Maternal distinctions** | `U,U` (`Dada/Nana`), `D,D` (`Pota/Naati`), `U,B` (`Chacha/Bua` vs `Mama/Mausi`), `U,B,D` (`Chachera/Fufera/Mamera/Mausera`), `B,D` (`Bhatija/Bhanja`). | Verified against 33+ test matrix. | **PASS** (Hindi/North-Indian). |
| **Reciprocal relationships** | Verified `Father↔Son`, `Dada↔Grandson`, `Nana↔Grandson`, `Chacha↔Nephew`, `Bua↔Nephew`, `Mama↔Nephew`, `Sasur↔Son-in-law`. | Tested in `test_kinship_matrix.py`. | **PASS** |
| **Transitive cycles & conflicting edges** | Direct + multi-hop parent cycles rejected (`HTTP 400`); `parent` + `spouse` edge flagged `ambiguous`. | Verified in `test_security_and_edges.py` + live prod API. | **PASS** |
| **Same-sex spouse-sibling: `("S", "B")`** | Hindi `Devar/Jeth/Nanad` vs `Sala/Sali` assumed opposite-gender roles and returned `exact`. | `resolve_term` did not receive `from_id`'s gender. | **FIXED in `engine.py`** — when `from_id` and `spouse` share the same binary gender, clears mismatched `indian_label`, downgrades `exact` → `partial`, and suggests custom override. |
| **Age-order distinction (`Chacha` vs `Tau`, `Devar` vs `Jeth`)** | Dual labels (`Chacha / Tau ji`, `Chachi / Tai ji`, `Devar / Jeth ji`) now marked **`partial`** (previously `exact`). | Birth-date/elder-younger comparison not yet implemented. | **FIXED confidence / P2 enhancement** — add birth-order comparison when both birth dates exist. |
| **Adoption & Step-relations** | `("U", "S")` → `"Parent's Spouse"` (`partial`); `("S", "D")` → `"Spouse's Child"` (`partial`). No dedicated `adoptive`/`step` edge subtype. | Schema restricts `relation_type IN ('parent','spouse','sibling')`. Handled via `relationship_override`. | **DOCUMENTED (P2)** — zero hallucination. |
| **Regional Indian Dialects (Marathi, Tamil, Telugu, Bengali, Gujarati)** | **North-Indian / Hindi labels ONLY.** Calling a Marathi `Aaji` `"Dadi ji"` or `Kaka` `"Chacha ji"` feels wrong culturally. | Terminology table has single `indian` slot. | **OPEN (P2 — Roadmap Days 31–60)** — add optional `dialect` pack (`hi` | `mr` | `ta` | `bn` | `gu` | `en`). |

---

## 2. Automated Test Matrix Verification (`test_kinship_matrix.py`)
- `test_same_sex_spouses_never_misgendered_or_falsely_exact` — **6 cases PASS**
- `test_non_binary_and_unspecified_spouses_never_exact_binary_terms` — **6 cases PASS**
- `test_great_aunt_uncle_and_great_grandchild_do_not_overclaim_exact` — **3 cases PASS**
- `test_reciprocal_relationship_pairs` — **7 reciprocal pairs (14 assertions) PASS**
- Existing `test_kinship.py` — **33+ Hindi/English paths, ambiguity, override & generation order PASS**
