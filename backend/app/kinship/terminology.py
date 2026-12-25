"""Culturally aware English and Indian (Hindi/Hinglish) kinship terminology.

All rules here are deterministic and derived purely from structured graph paths
and optional gender metadata. When gender or lineage side is ambiguous, this
module explicitly returns lower confidence instead of fabricating a specific term.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class TermLabel:
    english: str
    indian: str | None
    side: str  # paternal | maternal | in_law | direct | extended | unknown
    confidence: str  # exact | partial | ambiguous | unknown


def _pick_gendered(
    gender: str,
    male: tuple[str, str | None],
    female: tuple[str, str | None],
    neutral: tuple[str, str | None],
    side: str,
) -> TermLabel:
    if gender == "male":
        return TermLabel(male[0], male[1], side, "exact")
    if gender == "female":
        return TermLabel(female[0], female[1], side, "exact")
    return TermLabel(neutral[0], neutral[1], side, "partial")


def resolve_term(steps: tuple[str, ...], path_genders: tuple[str, ...]) -> TermLabel:
    """Map a canonical directed step sequence to English & Indian kinship terms.

    Step alphabet:
      U = parent
      D = child
      B = sibling
      S = spouse / partner

    `path_genders` contains the gender of each node AFTER the start node
    (so `len(path_genders) == len(steps)`).
    """
    if not steps:
        return TermLabel("Self", "Aap / Self", "direct", "exact")

    target_g = path_genders[-1]
    first_g = path_genders[0]

    # ── Generation ±1 direct ─────────────────────────────────────────────────
    if steps == ("U",):
        return _pick_gendered(
            target_g, ("Father", "Papa / Pitaji"), ("Mother", "Maa / Mataji"), ("Parent", "Abhibhavak"), "direct"
        )
    if steps == ("D",):
        return _pick_gendered(
            target_g, ("Son", "Beta"), ("Daughter", "Beti"), ("Child", "Bachcha"), "direct"
        )
    if steps == ("S",):
        return _pick_gendered(
            target_g, ("Husband", "Pati"), ("Wife", "Patni"), ("Spouse / Partner", "Jeevan Saathi"), "direct"
        )
    if steps == ("B",):
        return _pick_gendered(
            target_g, ("Brother", "Bhai"), ("Sister", "Behen"), ("Sibling", "Bhai / Behen"), "direct"
        )

    # ── Grandparents (U, U) & Great-grandparents (U, U, U) ──────────────────
    if steps == ("U", "U"):
        if first_g == "male":
            return _pick_gendered(
                target_g,
                ("Paternal Grandfather", "Dada ji"),
                ("Paternal Grandmother", "Dadi ji"),
                ("Paternal Grandparent", "Dada / Dadi"),
                "paternal",
            )
        if first_g == "female":
            return _pick_gendered(
                target_g,
                ("Maternal Grandfather", "Nana ji"),
                ("Maternal Grandmother", "Nani ji"),
                ("Maternal Grandparent", "Nana / Nani"),
                "maternal",
            )
        return TermLabel(
            "Grandfather" if target_g == "male" else ("Grandmother" if target_g == "female" else "Grandparent"),
            "Dada ji / Nana ji" if target_g == "male" else ("Dadi ji / Nani ji" if target_g == "female" else "Dada-Dadi / Nana-Nani"),
            "unknown",
            "ambiguous",
        )

    if steps == ("U", "U", "U"):
        if first_g == "male":
            return _pick_gendered(
                target_g,
                ("Paternal Great-Grandfather", "Pardada ji"),
                ("Paternal Great-Grandmother", "Pardadi ji"),
                ("Paternal Great-Grandparent", "Pardada / Pardadi"),
                "paternal",
            )
        if first_g == "female":
            return _pick_gendered(
                target_g,
                ("Maternal Great-Grandfather", "Parnana ji"),
                ("Maternal Great-Grandmother", "Parnani ji"),
                ("Maternal Great-Grandparent", "Parnana / Parnani"),
                "maternal",
            )
        return TermLabel("Great-Grandparent", None, "unknown", "ambiguous")

    # ── Grandchildren (D, D) & Great-grandchildren (D, D, D) ────────────────
    if steps == ("D", "D"):
        if first_g == "male":
            return _pick_gendered(
                target_g, ("Grandson", "Pota"), ("Granddaughter", "Poti"), ("Grandchild", "Pota / Poti"), "paternal"
            )
        if first_g == "female":
            return _pick_gendered(
                target_g, ("Grandson", "Naati"), ("Granddaughter", "Naatin"), ("Grandchild", "Naati / Naatin"), "maternal"
            )
        return TermLabel(
            "Grandson" if target_g == "male" else ("Granddaughter" if target_g == "female" else "Grandchild"),
            "Pota / Naati" if target_g == "male" else ("Poti / Naatin" if target_g == "female" else None),
            "unknown",
            "ambiguous",
        )

    if steps == ("D", "D", "D"):
        return _pick_gendered(
            target_g,
            ("Great-Grandson", "Parpota / Parnaati"),
            ("Great-Granddaughter", "Parpoti / Parnaatin"),
            ("Great-Grandchild", None),
            "direct",
        )

    # ── Aunts & Uncles (U, B) and their spouses (U, B, S) ───────────────────
    if steps == ("U", "B"):
        if first_g == "male":
            return _pick_gendered(
                target_g,
                ("Paternal Uncle", "Chacha / Tau ji"),
                ("Paternal Aunt", "Bua ji"),
                ("Paternal Aunt / Uncle", "Chacha / Bua ji"),
                "paternal",
            )
        if first_g == "female":
            return _pick_gendered(
                target_g,
                ("Maternal Uncle", "Mama ji"),
                ("Maternal Aunt", "Mausi ji"),
                ("Maternal Aunt / Uncle", "Mama / Mausi ji"),
                "maternal",
            )
        return TermLabel(
            "Uncle" if target_g == "male" else ("Aunt" if target_g == "female" else "Aunt / Uncle"),
            "Chacha / Mama" if target_g == "male" else ("Bua / Mausi" if target_g == "female" else None),
            "unknown",
            "ambiguous",
        )

    if steps == ("U", "B", "S"):
        mid_g = path_genders[1]
        if first_g == "male":
            if mid_g == "male":
                return TermLabel("Paternal Aunt (by marriage)", "Chachi / Tai ji", "paternal", "exact")
            if mid_g == "female":
                return TermLabel("Paternal Uncle (by marriage)", "Phupha ji", "paternal", "exact")
            return TermLabel("Paternal Aunt / Uncle (by marriage)", None, "paternal", "ambiguous")
        if first_g == "female":
            if mid_g == "male":
                return TermLabel("Maternal Aunt (by marriage)", "Mami ji", "maternal", "exact")
            if mid_g == "female":
                return TermLabel("Maternal Uncle (by marriage)", "Mausa ji", "maternal", "exact")
            return TermLabel("Maternal Aunt / Uncle (by marriage)", None, "maternal", "ambiguous")
        return TermLabel("Aunt / Uncle (by marriage)", None, "unknown", "ambiguous")

    # ── First Cousins (U, B, D) ──────────────────────────────────────────────
    if steps == ("U", "B", "D"):
        parent_sib_g = path_genders[1]
        if first_g == "male" and parent_sib_g == "male":
            return _pick_gendered(
                target_g,
                ("Paternal First Cousin (Male)", "Chachera Bhai"),
                ("Paternal First Cousin (Female)", "Chacheri Behen"),
                ("Paternal First Cousin", "Chachera Cousin"),
                "paternal",
            )
        if first_g == "male" and parent_sib_g == "female":
            return _pick_gendered(
                target_g,
                ("Paternal First Cousin (Male)", "Fufera Bhai"),
                ("Paternal First Cousin (Female)", "Fuferi Behen"),
                ("Paternal First Cousin", "Fufera Cousin"),
                "paternal",
            )
        if first_g == "female" and parent_sib_g == "male":
            return _pick_gendered(
                target_g,
                ("Maternal First Cousin (Male)", "Mamera Bhai"),
                ("Maternal First Cousin (Female)", "Mameri Behen"),
                ("Maternal First Cousin", "Mamera Cousin"),
                "maternal",
            )
        if first_g == "female" and parent_sib_g == "female":
            return _pick_gendered(
                target_g,
                ("Maternal First Cousin (Male)", "Mausera Bhai"),
                ("Maternal First Cousin (Female)", "Mauseri Behen"),
                ("Maternal First Cousin", "Mausera Cousin"),
                "maternal",
            )
        return TermLabel("First Cousin", "Cousin Bhai / Behen", "extended", "ambiguous")

    # ── Nephews & Nieces (B, D) ──────────────────────────────────────────────
    if steps == ("B", "D"):
        if first_g == "male":
            return _pick_gendered(
                target_g, ("Nephew", "Bhatija"), ("Niece", "Bhatiji"), ("Nephew / Niece", "Bhatija / Bhatiji"), "direct"
            )
        if first_g == "female":
            return _pick_gendered(
                target_g, ("Nephew", "Bhanja"), ("Niece", "Bhanji"), ("Nephew / Niece", "Bhanja / Bhanji"), "direct"
            )
        return TermLabel(
            "Nephew" if target_g == "male" else ("Niece" if target_g == "female" else "Nephew / Niece"),
            "Bhatija / Bhanja" if target_g == "male" else ("Bhatiji / Bhanji" if target_g == "female" else None),
            "direct",
            "ambiguous",
        )

    # ── Great-Aunt / Great-Uncle (U, U, B) ───────────────────────────────────
    if steps == ("U", "U", "B"):
        side = "paternal" if first_g == "male" else ("maternal" if first_g == "female" else "unknown")
        return _pick_gendered(
            target_g,
            ("Great-Uncle", "Dada / Nana Chacha" if side == "paternal" else "Nana Mama" if side == "maternal" else None),
            ("Great-Aunt", "Dadi / Nani Bua" if side == "paternal" else "Nani Mausi" if side == "maternal" else None),
            ("Great-Aunt / Uncle", None),
            side,
        )

    # ── In-Laws ──────────────────────────────────────────────────────────────
    if steps == ("S", "U"):
        return _pick_gendered(
            target_g, ("Father-in-law", "Sasur ji"), ("Mother-in-law", "Saas ji"), ("Parent-in-law", "Saas / Sasur"), "in_law"
        )
    if steps == ("D", "S"):
        return _pick_gendered(
            target_g, ("Son-in-law", "Damad"), ("Daughter-in-law", "Bahu"), ("Child-in-law", "Damad / Bahu"), "in_law"
        )
    if steps == ("B", "S"):
        if first_g == "male":
            return TermLabel("Sister-in-law", "Bhabhi", "in_law", "exact")
        if first_g == "female":
            return TermLabel("Brother-in-law", "Jija ji", "in_law", "exact")
        return TermLabel("Sibling-in-law", "Bhabhi / Jija ji", "in_law", "ambiguous")
    if steps == ("S", "B"):
        spouse_g = path_genders[0]
        if spouse_g == "male":
            return _pick_gendered(
                target_g, ("Brother-in-law", "Devar / Jeth ji"), ("Sister-in-law", "Nanad"), ("Sibling-in-law", None), "in_law"
            )
        if spouse_g == "female":
            return _pick_gendered(
                target_g, ("Brother-in-law", "Sala"), ("Sister-in-law", "Sali"), ("Sibling-in-law", None), "in_law"
            )
        return TermLabel("Sibling-in-law", None, "in_law", "ambiguous")

    # ── Grand-nephew / Grand-niece (B, D, D) ─────────────────────────────────
    if steps == ("B", "D", "D"):
        return _pick_gendered(
            target_g, ("Grand-nephew", None), ("Grand-niece", None), ("Grand-nephew / niece", None), "extended"
        )

    # ── Second Cousins (U, U, B, D, D) ───────────────────────────────────────
    if steps == ("U", "U", "B", "D", "D"):
        return TermLabel("Second Cousin", "Door ke Cousin", "extended", "partial")

    # ── First Cousin Once Removed (U, B, D, D) or (U, U, B, D) ───────────────
    if steps in (("U", "B", "D", "D"), ("U", "U", "B", "D")):
        return TermLabel("First Cousin Once Removed", None, "extended", "partial")

    # ── Step-parent / Step-child (U, S) / (S, D) ─────────────────────────────
    if steps == ("U", "S"):
        return TermLabel("Parent's Spouse", None, "in_law", "partial")
    if steps == ("S", "D"):
        return TermLabel("Spouse's Child", None, "in_law", "partial")

    # ── Fallback for deeper or rare paths (never fabricate labels) ───────────
    return TermLabel(
        f"Extended relative ({len(steps)} steps)",
        None,
        "extended",
        "ambiguous",
    )
