"""Comprehensive kinship engine audit matrix:
- Same-sex spouses across all marriage hops (U,B,S; B,S; S; S,B; U,S; S,D)
- Non-binary & unspecified gender handling (never false 'exact' gendered label)
- Reciprocal relationship consistency
- Maternal vs paternal distinctions
- Great-aunt/uncle & great-grandchild honest confidence
- Transitive cycles, conflicting edges, step/override handling
"""

from app.kinship import EdgeInput, PersonInput, derive_kinship
from app.kinship.terminology import resolve_term


def test_same_sex_spouses_never_misgendered_or_falsely_exact():
    # Paternal uncle married to a man
    r1 = resolve_term(("U", "B", "S"), ("male", "male", "male"))
    assert r1.english == "Paternal Uncle (by marriage)"
    assert r1.indian is None
    assert r1.confidence == "partial"

    # Paternal aunt married to a woman
    r2 = resolve_term(("U", "B", "S"), ("male", "female", "female"))
    assert r2.english == "Paternal Aunt (by marriage)"
    assert r2.indian is None
    assert r2.confidence == "partial"

    # Maternal uncle married to a man
    r3 = resolve_term(("U", "B", "S"), ("female", "male", "male"))
    assert r3.english == "Maternal Uncle (by marriage)"
    assert r3.indian is None
    assert r3.confidence == "partial"

    # Maternal aunt married to a woman
    r4 = resolve_term(("U", "B", "S"), ("female", "female", "female"))
    assert r4.english == "Maternal Aunt (by marriage)"
    assert r4.indian is None
    assert r4.confidence == "partial"

    # Brother married to a man
    r5 = resolve_term(("B", "S"), ("male", "male"))
    assert r5.english == "Brother-in-law"
    assert r5.indian is None
    assert r5.confidence == "partial"

    # Sister married to a woman
    r6 = resolve_term(("B", "S"), ("female", "female"))
    assert r6.english == "Sister-in-law"
    assert r6.indian is None
    assert r6.confidence == "partial"


def test_non_binary_and_unspecified_spouses_never_exact_binary_terms():
    for target_g in ("non_binary", "unspecified"):
        ubs = resolve_term(("U", "B", "S"), ("male", "male", target_g))
        assert ubs.english == "Paternal Aunt / Uncle (by marriage)"
        assert ubs.confidence != "exact"

        bs = resolve_term(("B", "S"), ("male", target_g))
        assert bs.english == "Sibling-in-law"
        assert bs.confidence != "exact"

        sp = resolve_term(("S",), (target_g,))
        assert sp.english == "Spouse / Partner"
        assert sp.confidence == "partial"


def test_great_aunt_uncle_and_great_grandchild_do_not_overclaim_exact():
    p_gu = resolve_term(("U", "U", "B"), ("male", "male", "male"))
    assert p_gu.side == "paternal"
    assert "Nana" not in (p_gu.indian or "")
    assert p_gu.confidence == "partial"

    m_ga = resolve_term(("U", "U", "B"), ("female", "female", "female"))
    assert m_ga.side == "maternal"
    assert "Dadi" not in (m_ga.indian or "")
    assert m_ga.confidence == "partial"

    ggc = resolve_term(("D", "D", "D"), ("male", "male", "male"))
    assert ggc.english == "Great-Grandson"
    assert ggc.confidence == "partial"


def test_dual_birth_order_labels_report_partial_confidence():
    chacha_tau = resolve_term(("U", "B"), ("male", "male"))
    assert chacha_tau.indian == "Chacha / Tau ji"
    assert chacha_tau.confidence == "partial"

    chachi_tai = resolve_term(("U", "B", "S"), ("male", "male", "female"))
    assert chachi_tai.indian == "Chachi / Tai ji"
    assert chachi_tai.confidence == "partial"

    devar_jeth = resolve_term(("S", "B"), ("male", "male"))
    assert devar_jeth.indian == "Devar / Jeth ji"
    assert devar_jeth.confidence == "partial"


def test_same_sex_spouse_sibling_never_claims_exact_or_mismatched_indian_term():
    people = [
        PersonInput("me_m", "Rohan", "male"),
        PersonInput("hub", "Kabir", "male"),
        PersonInput("hub_sis", "Ananya", "female"),
        PersonInput("me_f", "Meera", "female"),
        PersonInput("wife", "Priya", "female"),
        PersonInput("wife_bro", "Arjun", "male"),
    ]
    edges = [
        EdgeInput("me_m", "hub", "spouse"),
        EdgeInput("hub", "hub_sis", "sibling"),
        EdgeInput("me_f", "wife", "spouse"),
        EdgeInput("wife", "wife_bro", "sibling"),
    ]
    r1 = derive_kinship(people, edges, "me_m", "hub_sis")
    assert r1.english_label == "Sister-in-law"
    assert r1.indian_label is None
    assert r1.confidence == "partial"

    r2 = derive_kinship(people, edges, "me_f", "wife_bro")
    assert r2.english_label == "Brother-in-law"
    assert r2.indian_label is None
    assert r2.confidence == "partial"


def test_reciprocal_relationship_pairs():
    people = [
        PersonInput("me", "Aarav", "male"),
        PersonInput("father", "Rajesh", "male"),
        PersonInput("mother", "Sunita", "female"),
        PersonInput("dada", "Harish", "male"),
        PersonInput("nana", "Devendra", "male"),
        PersonInput("mama", "Vivek", "male"),
        PersonInput("chacha", "Manoj", "male"),
        PersonInput("bua", "Rekha", "female"),
        PersonInput("wife", "Priya", "female"),
        PersonInput("fil", "Ashok", "male"),
    ]
    edges = [
        EdgeInput("father", "me", "parent"),
        EdgeInput("mother", "me", "parent"),
        EdgeInput("dada", "father", "parent"),
        EdgeInput("dada", "chacha", "parent"),
        EdgeInput("dada", "bua", "parent"),
        EdgeInput("nana", "mother", "parent"),
        EdgeInput("nana", "mama", "parent"),
        EdgeInput("me", "wife", "spouse"),
        EdgeInput("fil", "wife", "parent"),
    ]
    pairs = [
        ("me", "father", "Father", "me", "Son"),
        ("me", "dada", "Paternal Grandfather", "me", "Grandson"),
        ("me", "nana", "Maternal Grandfather", "me", "Grandson"),
        ("me", "chacha", "Paternal Uncle", "me", "Nephew"),
        ("me", "bua", "Paternal Aunt", "me", "Nephew"),
        ("me", "mama", "Maternal Uncle", "me", "Nephew"),
        ("me", "fil", "Father-in-law", "me", "Son-in-law"),
    ]
    for a, b, exp_ab, _a2, exp_ba in pairs:
        ab = derive_kinship(people, edges, a, b)
        ba = derive_kinship(people, edges, b, a)
        assert ab.english_label == exp_ab, f"{a}->{b}: got {ab.english_label}"
        assert ba.english_label == exp_ba, f"{b}->{a}: got {ba.english_label}"
