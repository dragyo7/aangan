"""Zero-dependency GEDCOM 5.5.1 (UTF-8) family tree exporter.

Exports ONLY genealogy structure (names, sex M/F/U, birth dates, cities, and
parent/spouse/sibling family links) so trees open cleanly in Gramps,
FamilySearch, Ancestry, Webtrees, and RootsMagic.

Privacy invariant:
- Private notes, medical memories, reminders, phone numbers, and emails are NEVER exported.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timezone

from app.models import Relative, RelationshipEdge

_MONTHS = ("JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC")


def _clean_text(value: str) -> str:
    return value.replace("@", "@@").replace("\r\n", " ").replace("\n", " ").replace("\r", " ").strip()


def _ged_name(full_name: str) -> str:
    parts = _clean_text(full_name).split()
    if not parts:
        return "Unknown"
    if len(parts) == 1:
        return parts[0]
    return f"{' '.join(parts[:-1])} /{parts[-1]}/"


def _ged_sex(gender: str) -> str:
    if gender == "male":
        return "M"
    if gender == "female":
        return "F"
    return "U"


def export_gedcom(
    relatives: list[Relative],
    edges: list[RelationshipEdge],
    family_name: str = "Aangan Family",
) -> str:
    now = datetime.now(timezone.utc)
    ged_date = f"{now.day:02d} {_MONTHS[now.month - 1]} {now.year}"

    indi_ids = {r.id: f"@I{idx + 1}@" for idx, r in enumerate(relatives)}
    rel_by_id = {r.id: r for r in relatives}

    # Build spouse pairs and parent->children maps
    spouse_pairs: list[tuple[str, str]] = []
    seen_pairs: set[tuple[str, str]] = set()
    parents_of: dict[str, set[str]] = defaultdict(set)

    for e in edges:
        if e.from_relative_id not in indi_ids or e.to_relative_id not in indi_ids:
            continue
        if e.relation_type == "spouse":
            pair = tuple(sorted((e.from_relative_id, e.to_relative_id)))
            if pair not in seen_pairs:
                seen_pairs.add(pair)
                spouse_pairs.append(pair)  # type: ignore[arg-type]
        elif e.relation_type == "parent":
            parents_of[e.to_relative_id].add(e.from_relative_id)

    # Group children into FAM records by parent set (matching spouse pairs when possible).
    fam_members: list[tuple[tuple[str, ...], list[str]]] = []
    fam_index_by_partners: dict[tuple[str, ...], int] = {}

    for a, b in spouse_pairs:
        key = tuple(sorted((a, b)))
        fam_index_by_partners[key] = len(fam_members)
        fam_members.append((key, []))

    for child_id, parent_set in parents_of.items():
        if not parent_set:
            continue
        key = tuple(sorted(parent_set))
        idx = fam_index_by_partners.get(key)
        if idx is None:
            idx = len(fam_members)
            fam_index_by_partners[key] = idx
            fam_members.append((key, []))
        fam_members[idx][1].append(child_id)

    # Back-links for INDI records
    famc_by_indi: dict[str, list[str]] = defaultdict(list)
    fams_by_indi: dict[str, list[str]] = defaultdict(list)
    for fi, (partners, children) in enumerate(fam_members):
        fid = f"@F{fi + 1}@"
        for p in partners:
            fams_by_indi[p].append(fid)
        for c in children:
            famc_by_indi[c].append(fid)

    lines = [
        "0 HEAD",
        "1 SOUR AANGAN",
        "2 NAME Aangan Family Relationship Companion",
        "2 VERS 0.1.0",
        f"1 DATE {ged_date}",
        "1 GEDC",
        "2 VERS 5.5.1",
        "2 FORM LINEAGE-LINKED",
        "1 CHAR UTF-8",
        f"1 NOTE Exported from {_clean_text(family_name)} (structure only; private notes excluded).",
    ]

    for rel in relatives:
        iid = indi_ids[rel.id]
        lines.append(f"0 {iid} INDI")
        lines.append(f"1 NAME {_ged_name(rel.full_name)}")
        if rel.nickname and rel.nickname.strip():
            lines.append(f"2 NICK {_clean_text(rel.nickname)}")
        lines.append(f"1 SEX {_ged_sex(rel.gender)}")
        if rel.birth_date is not None:
            bd = rel.birth_date
            lines.append("1 BIRT")
            lines.append(f"2 DATE {bd.day:02d} {_MONTHS[bd.month - 1]} {bd.year}")
        if rel.city and rel.city.strip():
            lines.append("1 RESI")
            lines.append(f"2 PLAC {_clean_text(rel.city)}")
        for fid in fams_by_indi.get(rel.id, []):
            lines.append(f"1 FAMS {fid}")
        for fid in famc_by_indi.get(rel.id, []):
            lines.append(f"1 FAMC {fid}")

    for fi, (partners, children) in enumerate(fam_members):
        fid = f"@F{fi + 1}@"
        lines.append(f"0 {fid} FAM")
        for slot_idx, pid in enumerate(partners):
            r = rel_by_id.get(pid)
            if r is not None and r.gender == "male":
                tag = "HUSB"
            elif r is not None and r.gender == "female":
                tag = "WIFE"
            else:
                tag = "HUSB" if slot_idx == 0 else "WIFE"
            lines.append(f"1 {tag} {indi_ids[pid]}")
        for cid in children:
            lines.append(f"1 CHIL {indi_ids[cid]}")

    lines.append("0 TRLR")
    return "\n".join(lines) + "\n"
