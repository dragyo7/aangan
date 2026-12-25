"""Deterministic kinship engine tests covering 25+ relationship paths."""

from app.kinship import EdgeInput, PersonInput, compute_generations, derive_kinship


def _build_family():
    people = [
        PersonInput("me", "Aarav", "male"),
        PersonInput("wife", "Priya", "female"),
        PersonInput("son", "Rohan", "male"),
        PersonInput("daughter", "Diya", "female"),
        PersonInput("son_wife", "Kavya", "female"),
        PersonInput("grandson_p", "Vihaan", "male"),
        PersonInput("granddaughter_m", "Mira", "female"),
        PersonInput("father", "Rajesh", "male"),
        PersonInput("mother", "Sunita", "female"),
        PersonInput("brother", "Karan", "male"),
        PersonInput("sister", "Meera", "female"),
        PersonInput("bhabhi", "Neha", "female"),
        PersonInput("nephew_b", "Arjun", "male"),
        PersonInput("niece_s", "Sana", "female"),
        PersonInput("dada", "Harish", "male"),
        PersonInput("dadi", "Kamla", "female"),
        PersonInput("pardada", "Ram", "male"),
        PersonInput("nana", "Devendra", "male"),
        PersonInput("nani", "Shanti", "female"),
        PersonInput("chacha", "Manoj", "male"),
        PersonInput("chachi", "Seema", "female"),
        PersonInput("bua", "Rekha", "female"),
        PersonInput("phupha", "Suresh", "male"),
        PersonInput("cousin_p_m", "Ankit", "male"),
        PersonInput("cousin_p_f", "Ritu", "female"),
        PersonInput("mama", "Vivek", "male"),
        PersonInput("mami", "Pooja", "female"),
        PersonInput("mausi", "Anita", "female"),
        PersonInput("cousin_m_m", "Kabir", "male"),
        PersonInput("cousin_m_f", "Nisha", "female"),
        PersonInput("fil", "Ashok", "male"),
        PersonInput("mil", "Geeta", "female"),
        PersonInput("sala", "Rahul", "male"),
        PersonInput("stranger", "Vikram", "male"),
        PersonInput("ambig_parent", "Sam", "unspecified"),
        PersonInput("ambig_gp", "Pat", "female"),
        PersonInput("overridden", "Auntie Ji", "female", override_label="Family Mentor"),
    ]
    edges = [
        # Core
        EdgeInput("father", "me", "parent"),
        EdgeInput("mother", "me", "parent"),
        EdgeInput("father", "mother", "spouse"),
        EdgeInput("me", "wife", "spouse"),
        EdgeInput("me", "son", "parent"),
        EdgeInput("me", "daughter", "parent"),
        EdgeInput("son", "son_wife", "spouse"),
        EdgeInput("son", "grandson_p", "parent"),
        EdgeInput("daughter", "granddaughter_m", "parent"),
        # Siblings
        EdgeInput("father", "brother", "parent"),
        EdgeInput("father", "sister", "parent"),
        EdgeInput("brother", "bhabhi", "spouse"),
        EdgeInput("brother", "nephew_b", "parent"),
        EdgeInput("sister", "niece_s", "parent"),
        # Paternal grandparents & extended
        EdgeInput("pardada", "dada", "parent"),
        EdgeInput("dada", "father", "parent"),
        EdgeInput("dadi", "father", "parent"),
        EdgeInput("dada", "chacha", "parent"),
        EdgeInput("dada", "bua", "parent"),
        EdgeInput("chacha", "chachi", "spouse"),
        EdgeInput("bua", "phupha", "spouse"),
        EdgeInput("chacha", "cousin_p_m", "parent"),
        EdgeInput("bua", "cousin_p_f", "parent"),
        # Maternal grandparents & extended
        EdgeInput("nana", "mother", "parent"),
        EdgeInput("nani", "mother", "parent"),
        EdgeInput("nana", "mama", "parent"),
        EdgeInput("nana", "mausi", "parent"),
        EdgeInput("mama", "mami", "spouse"),
        EdgeInput("mama", "cousin_m_m", "parent"),
        EdgeInput("mausi", "cousin_m_f", "parent"),
        # In-laws
        EdgeInput("fil", "wife", "parent"),
        EdgeInput("mil", "wife", "parent"),
        EdgeInput("fil", "sala", "parent"),
        # Ambiguous line
        EdgeInput("ambig_gp", "ambig_parent", "parent"),
    ]
    return people, edges


def test_representative_indian_and_english_kinship_paths():
    people, edges = _build_family()
    cases = [
        ("me", "Self", "Aap / Self", "exact"),
        ("father", "Father", "Papa / Pitaji", "exact"),
        ("mother", "Mother", "Maa / Mataji", "exact"),
        ("wife", "Wife", "Patni", "exact"),
        ("son", "Son", "Beta", "exact"),
        ("daughter", "Daughter", "Beti", "exact"),
        ("son_wife", "Daughter-in-law", "Bahu", "exact"),
        ("grandson_p", "Grandson", "Pota", "exact"),
        ("granddaughter_m", "Granddaughter", "Naatin", "exact"),
        ("brother", "Brother", "Bhai", "exact"),
        ("sister", "Sister", "Behen", "exact"),
        ("bhabhi", "Sister-in-law", "Bhabhi", "exact"),
        ("nephew_b", "Nephew", "Bhatija", "exact"),
        ("niece_s", "Niece", "Bhanji", "exact"),
        ("dada", "Paternal Grandfather", "Dada ji", "exact"),
        ("dadi", "Paternal Grandmother", "Dadi ji", "exact"),
        ("pardada", "Paternal Great-Grandfather", "Pardada ji", "exact"),
        ("nana", "Maternal Grandfather", "Nana ji", "exact"),
        ("nani", "Maternal Grandmother", "Nani ji", "exact"),
        ("chacha", "Paternal Uncle", "Chacha / Tau ji", "partial"),
        ("chachi", "Paternal Aunt (by marriage)", "Chachi / Tai ji", "partial"),
        ("bua", "Paternal Aunt", "Bua ji", "exact"),
        ("phupha", "Paternal Uncle (by marriage)", "Phupha ji", "exact"),
        ("cousin_p_m", "Paternal First Cousin (Male)", "Chachera Bhai", "exact"),
        ("cousin_p_f", "Paternal First Cousin (Female)", "Fuferi Behen", "exact"),
        ("mama", "Maternal Uncle", "Mama ji", "exact"),
        ("mami", "Maternal Aunt (by marriage)", "Mami ji", "exact"),
        ("mausi", "Maternal Aunt", "Mausi ji", "exact"),
        ("cousin_m_m", "Maternal First Cousin (Male)", "Mamera Bhai", "exact"),
        ("cousin_m_f", "Maternal First Cousin (Female)", "Mauseri Behen", "exact"),
        ("fil", "Father-in-law", "Sasur ji", "exact"),
        ("mil", "Mother-in-law", "Saas ji", "exact"),
        ("sala", "Brother-in-law", "Sala", "exact"),
    ]
    assert len(cases) >= 20
    for target_id, exp_en, exp_in, exp_conf in cases:
        res = derive_kinship(people, edges, "me", target_id)
        assert res.english_label == exp_en, f"{target_id}: got {res.english_label}, expected {exp_en}"
        assert res.indian_label == exp_in, f"{target_id}: got {res.indian_label}, expected {exp_in}"
        assert res.confidence == exp_conf, f"{target_id}: got {res.confidence}, expected {exp_conf}"


def test_disconnected_and_ambiguous_paths_do_not_hallucinate():
    people, edges = _build_family()
    unconnected = derive_kinship(people, edges, "me", "stranger")
    assert unconnected.confidence == "unknown"
    assert unconnected.english_label == "Relationship not connected yet"

    # Connect ambig_parent as parent of a new child to verify ambiguous grandparent reporting
    people2 = people + [PersonInput("child_ambig", "Kiran", "unspecified")]
    edges2 = edges + [EdgeInput("ambig_parent", "child_ambig", "parent")]
    amb = derive_kinship(people2, edges2, "child_ambig", "ambig_gp")
    assert amb.confidence == "ambiguous"
    assert amb.indian_label == "Dadi ji / Nani ji"


def test_override_label_wins_while_preserving_explanation():
    people, edges = _build_family()
    res = derive_kinship(people, edges, "me", "overridden")
    assert res.confidence == "override"
    assert res.english_label == "Family Mentor"
    assert res.override_label == "Family Mentor"


def test_generation_layout_ordering():
    people, edges = _build_family()
    gens = compute_generations(people, edges, "me")
    assert gens["pardada"] < gens["dada"] < gens["father"] < gens["me"] < gens["son"] < gens["grandson_p"]
    assert gens["me"] == gens["brother"] == gens["sister"] == gens["wife"]
