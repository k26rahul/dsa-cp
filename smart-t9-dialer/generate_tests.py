from pathlib import Path
import random
from solve import solve_text

BASE_DIR = Path(__file__).resolve().parent
TESTS_DIR = BASE_DIR / "tests"


def format_case(
    contacts: list[tuple[int, str, str]],
    call_log: list[int],
    queries: list[str],
) -> str:
    lines = [str(len(contacts))]
    for cid, phone, name in contacts:
        lines.append(str(cid))
        lines.append(phone)
        lines.append(name)
    lines.append(str(len(call_log)))
    if call_log:
        lines.append(" ".join(str(x) for x in call_log))
    lines.append(str(len(queries)))
    lines.extend(queries)
    return "\n".join(lines) + "\n"


def build_sample_1() -> tuple[list[tuple[int, str, str]], list[int], list[str]]:
    contacts = [
        (101, "+91 98765-43210", "R. Sharma"),
        (102, "724-8500", "Rahul"),
        (103, "555 0199", "Riya (Work)"),
        (104, "800 7248", "Amit Patel"),
        (105, "12-7248-99", "Zara"),
        (106, "749-0000", "Kiran"),
    ]
    call_log = [103, 101, 103, 105]
    queries = ["7248", "749", "77", "019", "999"]
    return contacts, call_log, queries


def build_sample_2() -> tuple[list[tuple[int, str, str]], list[int], list[str]]:
    contacts = [
        (205, "12-1212", "sam"),
        (201, "(555) 010-2020", "Sam"),
        (203, "999-8888", "anna"),
        (204, "333-4444", "Team #2 (Ops)"),
    ]
    call_log = []
    queries = ["212", "726", "66", "62"]
    return contacts, call_log, queries


def rich_contacts() -> list[tuple[int, str, str]]:
    """
    36 carefully engineered contacts covering:
    - id = 0 (falsy check)
    - Numeric ID sorting trap: 2, 9, 10, 100 on identical case-insensitive names
    - Classic T9 collisions: Home / Good / gone / Hood (4663) & Cat / bat / Act (228)
    - BOTH vs NUM ties in both alphabetical directions
    - Leftmost match spanning separators vs later contiguous match (phone & name)
    - Overlapping / backtracking patterns (222-223, Raaahul, 00-010012)
    - Digits and heavy symbols inside names (Team #2 (Ops), Floor 10 - Lab 01, Agent 007)
    - Letters / non-standard symbols inside phone (+1 (800) 555-0199x42, (022)--2400..88#)
    - Leading/trailing punctuation (NOT whitespace) on both phone and name
    - All 26 letters a-z/A-Z, especially 4-letter keys 7 (pqrs) and 9 (wxyz)
    - Consecutive separators (spaces, dots, hyphens, brackets, slashes)
    - Multi-word names and duplicate substrings within the same name/phone
    """
    return [
        # Identical names (case-insensitive) with IDs testing int sort (2 < 9 < 10 < 100) + falsy id=0
        (10, "555-2280", "alex"),
        (2, "555-2281", "Alex"),
        (100, "555-2282", "ALEX"),
        (9, "555-2283", "aLeX"),
        (0, "+91-7248-500", "Rahul (Home)"),
        # T9 collision cluster: 4663 (home / good / gone / hood)
        (11, "466-3100", "Home"),
        (12, "800-4663", "good"),
        (13, "(91) 777-8888", "Gone"),
        (14, "4663-9999", "Hood (Old)"),
        # T9 collision cluster: 228 (cat / bat / act)
        (15, "901-228-0", "Cat"),
        (16, "300-2289", "bat"),
        (17, "400-0228", "Act!"),
        # BOTH vs NUM tie-breakers in BOTH alphabetical directions
        # For query 7248:
        #   18: Aron (NUM, before Rahul)
        #   0:  Rahul (Home) (BOTH, in call log or uncalled)
        #   19: Zara (NUM, after Rahul)
        #   20: rahul verma (BOTH)
        (18, "724-8000", "Aron"),
        (19, "99 7248 11", "Zara"),
        (20, "00-7248-11", "rahul verma"),
        # For query 228:
        #   15: Cat (BOTH), 16: bat (BOTH), 17: Act! (BOTH), 21: alpha (NUM), 22: zebra (NUM)
        (21, "111-228-222", "alpha"),
        (22, "228-111-333", "zebra"),
        # Leftmost spanning separators vs later contiguous match
        (23, "12-1212", "A. B-AB"),
        (24, "555-5555", "Aa-aa (II)"),
        (25, "00-010012", "O.o-oo!"),
        # Overlapping / backtracking traps (naive greedy pointer reset fails)
        (26, "222-2230", "Raaahul"),
        (27, "777--7789", "S.ss-sh!"),
        # Consecutive separators & leading/trailing punctuation
        (28, "(022)--2400..88#", "[VIP] Dr. S.K. Rao (Retd.)"),
        (29, "+1 (800) 555-0199x42", "(Mrs.) E.J. Fox!"),
        (30, "{+44} 20/7946 0958", "O'Brien, P.Q. - R.S."),
        # Digits & heavy symbols inside names (must be ignored in T9 name matching)
        (31, "333-4444", "Team #2 (Ops)"),
        (32, "601-1010", "Floor 10 - Lab 01"),
        (33, "007-999-007", "Agent 007 (HQ)"),
        (34, "888-2539", "Alex 2nd [C++]"),
        # Boundary letters for all 8 keys (especially 7=pqrs and 9=wxyz)
        (35, "784-9269", "Quiz Box"),
        (36, "969-2542", "Waqar Zoya"),
        (37, "324-6200", "F.C. Goa"),
        (38, "378-4835", "Dr. Vivek"),
        (39, "576-6742", "J.P. Morgan"),
        # Case-insensitive alphabetical traps (lowercase vs Uppercase)
        (40, "612-3456", "alice"),
        (41, "612-3457", "Bob"),
        (42, "612-3458", "charlie"),
        (43, "612-3459", "David"),
        # Single-digit / very short internal strings
        (44, "7", "P"),
        (45, "0", "Q"),
        # Non-matching trap where name almost matches with '0' or '1' inside
        (46, "123-456-789", "N/A - 0123"),
    ]


def build_rich_edge_cases() -> tuple[list[tuple[int, str, str]], list[int], list[str]]:
    contacts = rich_contacts()
    # Carefully designed call log:
    # - id=0 is at index 0 (falsy id AND falsy index 0!)
    # - id=13 appears at index 1 and again at index 18 (must keep rank 1, not 18!)
    # - id=14 appears 10 times starting at index 5..14 (frequency trap: MUST lose to id=41 at index 4!)
    # - id=41 at index 4 (single call) beats id=14 (10 calls!)
    # - id=12 at index 2 and duplicated at index 19
    # - id=28 at index 3 (NAME match vs uncalled NUM trap)
    # - id=35 is the VERY LAST entry (index len-1) -> must still beat uncalled contacts!
    # - id=18, 19, 20, 21, 22, 2, 9, 10, 100 are NOT in call log (clean tie-breakers!)
    call_log = [
        0,   # idx 0: Rahul (Home) - BOTH id=0 and index=0 falsy checks!
        13,  # idx 1: Gone (duplicate later at 18)
        12,  # idx 2: good (duplicate later at 19)
        28,  # idx 3: [VIP] Dr. S.K. Rao (Retd.)
        41,  # idx 4: Bob (single call, beats id=14's 10 calls!)
        14, 14, 14, 14, 14, 14, 14, 14, 14, 14,  # idx 5..14: Hood (Old) x10
        16,  # idx 15: bat
        29,  # idx 16: (Mrs.) E.J. Fox!
        33,  # idx 17: Agent 007 (HQ)
        13,  # idx 18: duplicate of idx 1
        12,  # idx 19: duplicate of idx 2
        0,   # idx 20: duplicate of idx 0
        31,  # idx 21: Team #2 (Ops)
        35,  # idx 22: Quiz Box (VERY LAST call log entry)
    ]
    queries = [
        # 1. Primary ranking: falsy id=0 at idx=0, BOTH vs NUM tie in both alphabetical orders
        "7248",
        "72485",
        # 2. T9 collision + duplicate rank preservation + frequency trap
        "4663",
        "466",
        # 3. Classic cat/bat/act + BOTH vs NUM + punctuation
        "228",
        # 4. Identical names case-insensitive + integer ID sort (2 < 9 < 10 < 100)
        "2539",
        "253",
        # 5. Case-insensitive alphabetical (alice < Bob < charlie < David) + recency on Bob (idx 4)
        "612",
        "61234",
        # 6. Leftmost spanning separator vs later contiguous match (phone & name)
        "212",
        "22",
        "55",
        "0012",
        # 7. Overlapping / backtracking patterns
        "2223",
        "224",
        "7778",
        "7774",
        # 8. Consecutive separators & leading/trailing punctuation excluded
        "022240088",
        "240088",
        "775726",      # S.K. Rao -> S(7)K(5)R(7)a(2)o(6), wait D(3)r(7)S(7)K(5)R(7)a(2)o(6)
        "3775726",     # full "Dr. S.K. Rao" inside "[VIP] Dr. S.K. Rao (Retd.)"
        "84737757267383",  # full name from V to d, excluding [ and (.)
        "1800555019942",   # phone with 'x' in middle, excluding leading '+'
        "67735369",    # "Mrs.) E.J. Fox" excluding '(' and '!'
        "442079460958",    # phone with {}, space, /
        "6274367777",  # "O'Brien, P.Q. - R.S." full name across ', . - .'
        # 9. Digits & symbols inside names ignored
        "667",         # Team #2 (Ops) -> "m #2 (Op"
        "62",          # must NOT match Team #2!
        "1010",        # Floor 10 - Lab 01 phone only, NOT name
        "35667522",    # Floor(35667)Lab(522) skipping " 10 - " and " 01"
        "007",         # Agent 007 (HQ) phone only (occurs twice! leftmost [0, 2])
        "2436847",     # Agent(24368)HQ(47) skipping " 007 ("
        "253963",      # Alex(2539)nd(63) skipping " 2"
        # 10. All 4-letter keys & boundary letters
        "7849269",     # Quiz Box (BOTH!)
        "9692542",     # Waqar Zoya (Wait: W=9 a=2 q=7 a=2 r=7 Z=9 o=6 y=9 a=2)
        "927279692",   # Waqar Zoya name
        "32462",       # F.C. Goa (BOTH!)
        "3784835",     # Dr. Vivek (BOTH!)
        "5766742",     # J.P. Morgan (BOTH!)
        "7849",        # Quiz prefix (id=35 is at LAST log index!)
        # 11. Queries with 0 and 1 (name never matches)
        "0",
        "1",
        "0199",
        "100",
        "72415",       # almost Rahul (72485) but has '1' -> None
        "0123",        # N/A - 0123 has digits 0123 in name -> must NOT match name!
        # 12. Single-digit / single-letter / single-char queries
        "7",
        "9",
        "2",
        # 13. Non-matching / longer than contact strings
        "999999999999999",
        "72485000",
        "44444",
    ]
    return contacts, call_log, queries


def build_empty_call_log() -> tuple[list[tuple[int, str, str]], list[int], list[str]]:
    """Same rich contact list, but L = 0 (omitted line) so EVERY query exercises pure match-type & alphabetical tie-breaking."""
    contacts = rich_contacts()
    call_log: list[int] = []
    queries = [
        "7248",
        "4663",
        "228",
        "2539",
        "612",
        "212",
        "22",
        "55",
        "0012",
        "2223",
        "224",
        "7778",
        "667",
        "62",
        "007",
        "7849",
        "3784835",
        "5766742",
        "7",
        "0",
        "1",
        "987654321",
        "466",
        "37",
        "26",
        "77",
        "99",
    ]
    return contacts, call_log, queries


def build_minimal_and_boundaries() -> tuple[list[tuple[int, str, str]], list[int], list[str]]:
    """
    Tests exact lower/upper string length boundaries:
    - phone length = 1 and phone length = 20
    - name length = 1 and name length = 60
    - query length = 1 and query length = 15
    - L = 1 (single call log entry)
    - pure separator stretches around short matches
    """
    phone_max_20 = "+1-(800)-555-0199-88"  # len 20, digits: 1800555019988 (13 digits)
    phone_15_dig = "(12345)-67890-12345!"  # len 20, digits: 123456789012345 (15 digits)
    name_max_60 = "A.B-C(D)E#F1G2H3I/J'K:L;M,N O&P_Q+R=S*T?U!V@W$X%Y^Z [abcde]."  # len 60
    name_15_ltr = "[a-b-c-d-e-f-g-h-i-j-k-l-m-n-o]"  # len 31, 15 letters
    phone_all_sep = "(---###===***+++---)"  # len 20, 0 digits -> never matches phone
    name_all_sep = "1234567890!@#$%^&*()-=_+[]{};':,.<>?/"  # len 37, 0 letters -> never matches name
    assert len(phone_max_20) == 20
    assert len(phone_15_dig) == 20
    assert len(name_max_60) == 60
    assert len(phone_all_sep) == 20

    contacts = [
        (1, "7", "p"),
        (2, phone_max_20, name_max_60),
        (3, phone_15_dig, name_15_ltr),
        (4, phone_all_sep, name_all_sep),
        (5, "000000000000000", "zzzzzzzzzzzzzzz"),
        (6, "111-111-111-111-111", "S-S-S-S-S-S-S-S"),
    ]
    call_log = [5]  # L = 1
    queries = [
        "7",                # len 1: matches id=1 (BOTH 0 0 0 0), id=2 (NAME), id=6 (NAME), id=3 (NAME)
        "123456789012345",  # len 15 exact phone match on id=3 spanning separators
        "222333444555666",  # len 15 exact name match on id=3 spanning hyphens, excluding []
        "000000000000000",  # len 15 exact phone match on id=5
        "999999999999999",  # len 15 exact name match on id=5
        "111111111111111",  # len 15 phone match on id=6 spanning hyphens
        "77777777",         # len 8 name match on id=6 spanning hyphens
        "222333444555667",  # len 15 near-miss -> None
        "1800555019988",    # len 13 max-20 phone excluding '+'
        "22233344455566",   # len 14 prefix on id=2 and id=3
        "9922233",          # YZabcde at end of len-60 name, excluding '].' and '['
        "889999",           # TUV... near end of len-60 name
        "0",                # matches id=5 (and id=2,3)
        "9",                # matches id=2 (WXYZ) and id=5
        "777777777",        # 9 sevens -> no match on 8 S's -> None
    ]
    return contacts, call_log, queries


def build_minimal_n1() -> tuple[list[tuple[int, str, str]], list[int], list[str]]:
    """Absolute minimum sizes: N = 1, L = 0, T = 2."""
    contacts = [(42, "9", "Z")]
    call_log: list[int] = []
    queries = ["9", "8"]
    return contacts, call_log, queries


def build_stress_max_constraints() -> tuple[list[tuple[int, str, str]], list[int], list[str]]:
    """
    Exact upper constraints from PROBLEM.md:
    N = 100, L = 500, T = 100, |phone| <= 20, |name| <= 60, |Q| <= 15.
    Seeded deterministically with rich adversarial overlap:
    - 15 identical/near-identical names with scrambled numeric IDs (int vs str sort)
    - 20 T9-colliding contacts sharing common digit blocks
    - 65 realistic international contacts with mixed separators & punctuation
    - 500 call log entries with heavy duplicates (only 75 of 100 contacts called, 25 uncalled)
    - 100 queries mixing short, medium, max-len 15, overlapping, 0/1, and guaranteed-None
    """
    rng = random.Random(20261229)

    contacts: list[tuple[int, str, str]] = []
    used_ids: set[int] = set()

    def alloc_id(candidate: int) -> int:
        while candidate in used_ids:
            candidate += 1
        used_ids.add(candidate)
        return candidate

    # 1. Duplicate name cluster (12 contacts, tricky IDs like 1, 2, 10, 11, 100, 999)
    dup_ids = [100, 2, 11, 9, 1000, 1, 20, 10, 99, 19, 3, 21]
    dup_cases = ["Priya", "priya", "PRIYA", "pRiYa"]
    for i, cid in enumerate(dup_ids):
        cid = alloc_id(cid)
        phone = f"+91 {7000 + i * 37}-{1234 + (i % 4)}"
        name = dup_cases[i % len(dup_cases)]
        contacts.append((cid, phone, name))

    # 2. T9 collision cluster (16 contacts across 4663 / 228 / 7248 / 626)
    collision_specs = [
        ("Home", "466-3001"),
        ("good", "466-3002"),
        ("Gone (Old)", "(46) 6300-03"),
        ("hood #2", "900 4663"),
        ("Cat", "228-1111"),
        ("bat", "228-1112"),
        ("Act [HQ]", "111-228-2"),
        ("A.C.T.", "0228-999"),
        ("Rahul", "724-8501"),
        ("rahul.", "724-8502"),
        ("Sagit", "724-4800"),
        ("Paghu", "724-4899"),
        ("Mom", "666-0101"),
        ("Nno", "666-0102"),
        ("O.M.O.", "666-0103"),
        ("Man #1", "626-0104"),
    ]
    for idx, (name, phone) in enumerate(collision_specs):
        cid = alloc_id(50 + idx * 7)
        contacts.append((cid, phone, name))

    # 3. 72 realistic adversarial contacts (to reach N = 100)
    first_names = [
        "Aarav", "amit", "Ananya", "arjun", "Vikram", "kavya", "Rohan", "sneha",
        "Karan", "meera", "Dev", "Neha", "siddharth", "Pooja", "Nikhil", "divya",
        "Varun", "isha", "Tanya", "yash", "Zoya", "Waqar", "Xavier", "quinn",
        "Dr. A.K.", "(Mrs.) B.", "[VIP] C.", "Prof. E.F.", "S.R.", "M.N.",
    ]
    last_names = [
        "Sharma", "Verma", "Patel", "Nair", "Iyer", "Reddy", "Rao", "Khan",
        "Gupta", "Singh", "Mehta", "Joshi", "Bose", "Das", "Sen", "Fox",
        "O'Brien", "D'Souza", "(Work)", "(Home)", "#2 Ops", "Lab-01", "Ext.9", "C++",
    ]
    phone_formats = [
        lambda r: f"+91 {r.randint(70000, 99999)}-{r.randint(10000, 99999)}",
        lambda r: f"({r.randint(200, 999)}) {r.randint(100, 999)}-{r.randint(1000, 9999)}",
        lambda r: f"{r.randint(10, 99)}-{r.randint(10, 99)}-{r.randint(10, 99)}-{r.randint(10, 99)}",
        lambda r: f"{r.randint(1000, 9999)} {r.randint(1000, 9999)}",
        lambda r: f"+1-{r.randint(200, 999)}-{r.randint(100, 999)}x{r.randint(10, 99)}",
        lambda r: f"{r.randint(0, 9)}{r.randint(0, 9)}-{r.randint(0, 9)}{r.randint(0, 9)}{r.randint(0, 9)}#{r.randint(10, 99)}",
    ]

    while len(contacts) < 100:
        cid = alloc_id(rng.randint(0, 99999))
        phone = rng.choice(phone_formats)(rng)
        if len(phone) > 20:
            phone = phone[:20]
        # Avoid trailing whitespace if truncated
        phone = phone.rstrip()
        name = f"{rng.choice(first_names)} {rng.choice(last_names)}"
        if rng.random() < 0.25:
            name = f"[{rng.choice(['Team', 'Room', 'Ext', 'ID'])} #{rng.randint(0, 99)}] {name}"
        if len(name) > 60:
            name = name[:60].rstrip()
        contacts.append((cid, phone, name))

    rng.shuffle(contacts)
    all_ids = [c[0] for c in contacts]

    # Pick 75 contacts to appear in the call log (25 stay uncalled).
    # Bias heavily toward duplicates so recency-vs-frequency is strongly exercised.
    called_pool = rng.sample(all_ids, 75)
    call_log: list[int] = []
    # Guarantee every chosen ID appears at least once
    call_log.extend(called_pool)
    while len(call_log) < 500:
        # Skew toward repeating a subset many times
        if rng.random() < 0.6:
            call_log.append(rng.choice(called_pool[:20]))
        else:
            call_log.append(rng.choice(called_pool))
    rng.shuffle(call_log)
    assert len(call_log) == 500

    # 100 carefully mixed queries
    queries = [
        # Single digits (0-9)
        "0", "1", "2", "3", "4", "5", "6", "7", "8", "9",
        # High-collision T9 / BOTH queries
        "4663", "466", "228", "7248", "72485", "77492", "742762", "666", "626",
        "72448", "2281", "46630", "3725", "72835", "83762", "5426", "74644",
        # Case / ID / separator-spanning patterns
        "01", "10", "91", "200", "555", "794", "1234", "999", "000", "888",
        "22", "33", "44", "55", "66", "77", "88", "99", "11", "00",
        "23", "34", "45", "56", "67", "78", "89", "92", "37", "42",
        "62", "74", "84", "27", "52", "64", "76", "82", "96", "32",
        # Longer queries (5 to 15 chars)
        "9170001234", "9170371235", "7248501", "7248502", "4663001", "4663002",
        "2281111", "2281112", "6660101", "6660102", "6260104", "0228999",
        "724883762", "22728742762", "84572672835", "627436", "376892",
        # Max length 15 queries (some guaranteed None)
        "999999999999999",
        "123456789012345",
        "010101010101010",
        "724857248572485",
        "222222222222222",
        "466346634663466",
        "111111111111111",
        "876543210987654",
        # Guaranteed misses
        "9100998877",
        "60606060",
        "71717171",
        "53901",
        "292929",
        "303030",
        "414141",
        "808080",
    ]
    assert len(queries) == 100
    assert all(1 <= len(q) <= 15 and q.isdigit() for q in queries)
    return contacts, call_log, queries


def write_test_case(
    name: str,
    contacts: list[tuple[int, str, str]],
    call_log: list[int],
    queries: list[str],
) -> None:
    TESTS_DIR.mkdir(parents=True, exist_ok=True)
    raw_in = format_case(contacts, call_log, queries)
    raw_out = solve_text(raw_in)
    (TESTS_DIR / f"{name}.in").write_text(raw_in, encoding="utf-8")
    (TESTS_DIR / f"{name}.out").write_text(raw_out, encoding="utf-8")
    print(f"Wrote {name}.in / {name}.out (N={len(contacts)}, L={len(call_log)}, T={len(queries)})")


def main() -> None:
    cases = [
        ("01_sample_1", build_sample_1()),
        ("02_sample_2", build_sample_2()),
        ("03_edge_cases_rich", build_rich_edge_cases()),
        ("04_empty_call_log", build_empty_call_log()),
        ("05_minimal_n1", build_minimal_n1()),
        ("06_boundaries", build_minimal_and_boundaries()),
        ("07_stress_max_constraints", build_stress_max_constraints()),
    ]
    for name, (contacts, call_log, queries) in cases:
        write_test_case(name, contacts, call_log, queries)


if __name__ == "__main__":
    main()
