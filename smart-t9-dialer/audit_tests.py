from pathlib import Path
import re

BASE_DIR = Path(__file__).resolve().parent
TESTS_DIR = BASE_DIR / "tests"
PROBLEM_MD = BASE_DIR / "PROBLEM.md"

T9_GROUPS = {
    "a": "2", "b": "2", "c": "2",
    "d": "3", "e": "3", "f": "3",
    "g": "4", "h": "4", "i": "4",
    "j": "5", "k": "5", "l": "5",
    "m": "6", "n": "6", "o": "6",
    "p": "7", "q": "7", "r": "7", "s": "7",
    "t": "8", "u": "8", "v": "8",
    "w": "9", "x": "9", "y": "9", "z": "9",
}


def indep_phone_match(phone: str, query: str) -> tuple[int, int] | None:
    """Direct original-string scan (completely independent algorithm from solve.py)."""
    n = len(phone)
    m = len(query)
    for start in range(n):
        if not ("0" <= phone[start] <= "9"):
            continue
        qi = 0
        end = start
        while end < n and qi < m:
            ch = phone[end]
            if "0" <= ch <= "9":
                if ch != query[qi]:
                    break
                qi += 1
                if qi == m:
                    return (start, end)
            end += 1
    return None


def indep_name_match(name: str, query: str) -> tuple[int, int] | None:
    """Direct original-string scan (completely independent algorithm from solve.py)."""
    n = len(name)
    m = len(query)
    for start in range(n):
        ch0 = name[start].lower()
        if ch0 not in T9_GROUPS:
            continue
        qi = 0
        end = start
        while end < n and qi < m:
            ch = name[end].lower()
            if ch in T9_GROUPS:
                if T9_GROUPS[ch] != query[qi]:
                    break
                qi += 1
                if qi == m:
                    return (start, end)
            end += 1
    return None


def parse_and_validate_input(raw: str, label: str) -> tuple[list[dict], list[int], list[str]]:
    assert raw.endswith("\n"), f"{label}: input must end with newline"
    assert "\r" not in raw, f"{label}: CRLF found"
    lines = raw.split("\n")[:-1]
    idx = 0

    assert re.fullmatch(r"\d+", lines[idx]), f"{label}: bad N line: {lines[idx]!r}"
    n = int(lines[idx])
    idx += 1
    assert 1 <= n <= 100, f"{label}: N={n} out of [1, 100]"

    contacts = []
    seen_ids = set()
    for ci in range(n):
        cid_str = lines[idx]
        phone = lines[idx + 1]
        name = lines[idx + 2]
        idx += 3

        assert re.fullmatch(r"-?\d+", cid_str), f"{label}: bad id {cid_str!r}"
        cid = int(cid_str)
        assert cid not in seen_ids, f"{label}: duplicate id {cid}"
        seen_ids.add(cid)

        assert 1 <= len(phone) <= 20, f"{label}: contact {cid} |phone|={len(phone)} out of [1, 20]"
        assert 1 <= len(name) <= 60, f"{label}: contact {cid} |name|={len(name)} out of [1, 60]"
        assert phone == phone.strip(), f"{label}: contact {cid} phone has leading/trailing whitespace: {phone!r}"
        assert name == name.strip(), f"{label}: contact {cid} name has leading/trailing whitespace: {name!r}"
        assert all(32 <= ord(ch) <= 126 for ch in phone), f"{label}: contact {cid} phone non-printable ASCII: {phone!r}"
        assert all(32 <= ord(ch) <= 126 for ch in name), f"{label}: contact {cid} name non-printable ASCII: {name!r}"

        contacts.append({"id": cid, "phone": phone, "name": name})

    assert re.fullmatch(r"\d+", lines[idx]), f"{label}: bad L line: {lines[idx]!r}"
    log_len = int(lines[idx])
    idx += 1
    assert 0 <= log_len <= 500, f"{label}: L={log_len} out of [0, 500]"

    call_log: list[int] = []
    if log_len > 0:
        log_tokens = lines[idx].split(" ")
        assert len(log_tokens) == log_len, f"{label}: expected {log_len} log entries, got {len(log_tokens)}"
        for tok in log_tokens:
            assert re.fullmatch(r"-?\d+", tok), f"{label}: bad log id {tok!r}"
            val = int(tok)
            assert val in seen_ids, f"{label}: log id {val} not in contacts"
            call_log.append(val)
        idx += 1

    assert re.fullmatch(r"\d+", lines[idx]), f"{label}: bad T line: {lines[idx]!r}"
    t = int(lines[idx])
    idx += 1
    assert 1 <= t <= 100, f"{label}: T={t} out of [1, 100]"

    queries = lines[idx:]
    assert len(queries) == t, f"{label}: expected {t} queries, got {len(queries)}"
    for q in queries:
        assert 1 <= len(q) <= 15, f"{label}: |Q|={len(q)} out of [1, 15]"
        assert re.fullmatch(r"[0-9]+", q), f"{label}: invalid query {q!r}"

    return contacts, call_log, queries


def indep_solve(contacts: list[dict], call_log: list[int], queries: list[str]) -> tuple[str, dict]:
    first_seen = {}
    for pos, cid in enumerate(call_log):
        first_seen.setdefault(cid, pos)

    stats = {
        "none_queries": 0,
        "num_rows": 0,
        "name_rows": 0,
        "both_rows": 0,
        "phone_span_sep": 0,
        "name_span_sep": 0,
        "leftmost_over_later_clean_phone": 0,
        "leftmost_over_later_clean_name": 0,
        "num_beats_name_same_tier": 0,
        "num_above_both_alpha": 0,
        "both_above_num_alpha": 0,
        "recency_name_beats_uncalled_num": 0,
        "dup_log_preserved": 0,
        "freq_trap_beaten": 0,
        "case_alpha_differs_ascii": 0,
        "same_name_int_vs_str_id": 0,
        "last_log_beats_uncalled": 0,
        "idx0_beats_idx1": 0,
        "digits_in_name_ignored": 0,
        "query_with_0_or_1_matched": 0,
        "max_phone_len": max(len(c["phone"]) for c in contacts),
        "max_name_len": max(len(c["name"]) for c in contacts),
        "min_phone_len": min(len(c["phone"]) for c in contacts),
        "min_name_len": min(len(c["name"]) for c in contacts),
        "max_query_len": max(len(q) for q in queries),
        "min_query_len": min(len(q) for q in queries),
        "letters_seen": set(),
    }

    for c in contacts:
        for ch in c["name"]:
            if ch.isalpha():
                stats["letters_seen"].add(ch.lower())

    freq = {}
    for cid in call_log:
        freq[cid] = freq.get(cid, 0) + 1

    out_lines = []
    for q in queries:
        rows = []
        for c in contacts:
            pm = indep_phone_match(c["phone"], q)
            nm = indep_name_match(c["name"], q)
            if pm is None and nm is None:
                continue

            # Extra sanity check on bounds directly against original strings
            if pm is not None:
                ps, pe = pm
                assert 0 <= ps <= pe < len(c["phone"])
                assert "0" <= c["phone"][ps] <= "9" and "0" <= c["phone"][pe] <= "9"
                extracted = "".join(ch for ch in c["phone"][ps : pe + 1] if "0" <= ch <= "9")
                assert extracted == q
                if len(c["phone"][ps : pe + 1]) > len(q):
                    stats["phone_span_sep"] += 1
                    # Check if a later unseparated match exists
                    if q in c["phone"][pe + 1 :]:
                        stats["leftmost_over_later_clean_phone"] += 1

            if nm is not None:
                ns, ne = nm
                assert 0 <= ns <= ne < len(c["name"])
                assert c["name"][ns].lower() in T9_GROUPS and c["name"][ne].lower() in T9_GROUPS
                extracted = "".join(T9_GROUPS[ch.lower()] for ch in c["name"][ns : ne + 1] if ch.lower() in T9_GROUPS)
                assert extracted == q
                if len(c["name"][ns : ne + 1]) > len(q):
                    stats["name_span_sep"] += 1
                    # Check if a later unseparated match exists
                    mapped_tail = "".join(T9_GROUPS.get(ch.lower(), " ") for ch in c["name"][ne + 1 :])
                    if q in mapped_tail:
                        stats["leftmost_over_later_clean_name"] += 1

            # Check digits in name ignored
            if any(ch.isdigit() for ch in c["name"]):
                naive_with_digits = "".join(
                    ch if ch.isdigit() else T9_GROUPS.get(ch.lower(), "")
                    for ch in c["name"]
                )
                if q in naive_with_digits and nm is None:
                    stats["digits_in_name_ignored"] += 1

            if pm is not None and ("0" in q or "1" in q):
                stats["query_with_0_or_1_matched"] += 1

            tag = "BOTH" if (pm and nm) else ("NUM" if pm else "NAME")
            tier_rec = first_seen.get(c["id"], float("inf"))
            tier_type = 0 if pm is not None else 1
            rows.append((tier_rec, tier_type, c["name"].lower(), c["id"], tag, c["name"], pm, nm))

        if not rows:
            stats["none_queries"] += 1
            out_lines.append("None")
            continue

        rows.sort(key=lambda r: (r[0], r[1], r[2], r[3]))

        # Collect pairwise edge-case evidence
        for i in range(len(rows)):
            r1 = rows[i]
            if r1[4] == "NUM":
                stats["num_rows"] += 1
            elif r1[4] == "NAME":
                stats["name_rows"] += 1
            else:
                stats["both_rows"] += 1

            for j in range(i + 1, len(rows)):
                r2 = rows[j]
                if r1[0] == r2[0] == float("inf") and r1[1] == r2[1] == 0:
                    if r1[4] == "NUM" and r2[4] == "BOTH":
                        stats["num_above_both_alpha"] += 1
                    if r1[4] == "BOTH" and r2[4] == "NUM":
                        stats["both_above_num_alpha"] += 1
                if r1[0] == r2[0] == float("inf") and r1[1] == 0 and r2[1] == 1:
                    stats["num_beats_name_same_tier"] += 1
                if r1[0] < float("inf") and r2[0] == float("inf"):
                    if r1[4] == "NAME" and r2[4] in ("NUM", "BOTH"):
                        stats["recency_name_beats_uncalled_num"] += 1
                    if r1[0] == len(call_log) - 1:
                        stats["last_log_beats_uncalled"] += 1
                if r1[0] == 0 and r2[0] == 1:
                    stats["idx0_beats_idx1"] += 1
                if r1[0] < r2[0] < float("inf"):
                    # Did r1 appear more than once and its last occurrence was > r2's first?
                    last_r1 = len(call_log) - 1 - call_log[::-1].index(r1[3])
                    if last_r1 > r2[0]:
                        stats["dup_log_preserved"] += 1
                    if freq.get(r1[3], 0) < freq.get(r2[3], 0):
                        stats["freq_trap_beaten"] += 1
                if r1[0] == r2[0] and r1[1] == r2[1]:
                    if r1[2] != r2[2] and r1[5] > r2[5]:
                        stats["case_alpha_differs_ascii"] += 1
                    if r1[2] == r2[2] and str(r1[3]) > str(r2[3]):
                        stats["same_name_int_vs_str_id"] += 1

        out_lines.append(str(len(rows)))
        for r in rows:
            _, _, _, cid, tag, _, pm, nm = r
            if tag == "BOTH":
                assert pm and nm
                out_lines.append(f"{cid} BOTH {pm[0]} {pm[1]} {nm[0]} {nm[1]}")
            elif tag == "NUM":
                assert pm
                out_lines.append(f"{cid} NUM {pm[0]} {pm[1]}")
            else:
                assert nm
                out_lines.append(f"{cid} NAME {nm[0]} {nm[1]}")

    return "\n".join(out_lines) + "\n", stats


def verify_problem_md_samples() -> None:
    text = PROBLEM_MD.read_text(encoding="utf-8")
    blocks = re.findall(r"### (Input|Output)\s+```text\n(.*?)```", text, flags=re.S)
    assert len(blocks) == 4, f"Expected 4 sample code blocks in PROBLEM.md, got {len(blocks)}"
    for idx in (0, 1):
        in_tag, in_body = blocks[idx * 2]
        out_tag, out_body = blocks[idx * 2 + 1]
        assert in_tag == "Input" and out_tag == "Output"
        contacts, call_log, queries = parse_and_validate_input(in_body, f"PROBLEM.md Sample {idx + 1}")
        expected, _ = indep_solve(contacts, call_log, queries)
        assert expected == out_body, (
            f"PROBLEM.md Sample {idx + 1} mismatch!\nExpected:\n{expected}\nGot:\n{out_body}"
        )
        file_name = f"0{idx + 1}_sample_{idx + 1}"
        assert (TESTS_DIR / f"{file_name}.in").read_text(encoding="utf-8") == in_body, (
            f"{file_name}.in differs from PROBLEM.md"
        )
        assert (TESTS_DIR / f"{file_name}.out").read_text(encoding="utf-8") == out_body, (
            f"{file_name}.out differs from PROBLEM.md"
        )
    print("PASS: PROBLEM.md Sample 1 & Sample 2 match generated files and independent solver verbatim.")


def main() -> None:
    verify_problem_md_samples()

    in_files = sorted(TESTS_DIR.glob("*.in"))
    assert in_files, "No .in files found!"

    aggregate = {}
    all_letters = set()

    for in_path in in_files:
        out_path = in_path.with_suffix(".out")
        assert out_path.exists(), f"Missing {out_path.name}"

        raw_in = in_path.read_text(encoding="utf-8")
        raw_out = out_path.read_text(encoding="utf-8")
        assert raw_out.endswith("\n") and "\r" not in raw_out and "\n\n" not in raw_out

        contacts, call_log, queries = parse_and_validate_input(raw_in, in_path.name)
        indep_out, stats = indep_solve(contacts, call_log, queries)
        assert indep_out == raw_out, (
            f"MISMATCH in {in_path.name}!\n--- indep ---\n{indep_out[:500]}\n--- file ---\n{raw_out[:500]}"
        )

        # Verify output schema strictly
        out_lines = raw_out.split("\n")[:-1]
        oi = 0
        for _ in range(len(queries)):
            head = out_lines[oi]
            oi += 1
            if head == "None":
                continue
            assert re.fullmatch(r"[1-9]\d*", head), f"{in_path.name}: bad count {head!r}"
            k = int(head)
            seen_out_ids = set()
            for _ in range(k):
                row = out_lines[oi]
                oi += 1
                m = re.fullmatch(
                    r"(-?\d+) (NUM \d+ \d+|NAME \d+ \d+|BOTH \d+ \d+ \d+ \d+)", row
                )
                assert m, f"{in_path.name}: bad output row {row!r}"
                cid = int(m.group(1))
                assert cid not in seen_out_ids, f"{in_path.name}: duplicate contact {cid} in query output"
                seen_out_ids.add(cid)
        assert oi == len(out_lines), f"{in_path.name}: trailing output lines"

        all_letters |= stats.pop("letters_seen")
        for key, val in stats.items():
            if key.startswith("max_"):
                aggregate[key] = max(aggregate.get(key, val), val)
            elif key.startswith("min_"):
                aggregate[key] = min(aggregate.get(key, val), val)
            else:
                aggregate[key] = aggregate.get(key, 0) + val

        print(
            f"PASS: {in_path.name} "
            f"(N={len(contacts)}, L={len(call_log)}, T={len(queries)}, "
            f"None={stats['none_queries']}, NUM={stats['num_rows']}, "
            f"NAME={stats['name_rows']}, BOTH={stats['both_rows']})"
        )

    assert len(all_letters) == 26, f"Missing letters: {set('abcdefghijklmnopqrstuvwxyz') - all_letters}"
    print("\n--- Edge-Case Coverage Summary ---")
    for key, val in sorted(aggregate.items()):
        print(f"  {key}: {val}")

    # Assert every single critical edge case was actually triggered!
    must_trigger = [
        "none_queries",
        "num_rows",
        "name_rows",
        "both_rows",
        "phone_span_sep",
        "name_span_sep",
        "leftmost_over_later_clean_phone",
        "leftmost_over_later_clean_name",
        "num_beats_name_same_tier",
        "num_above_both_alpha",
        "both_above_num_alpha",
        "recency_name_beats_uncalled_num",
        "dup_log_preserved",
        "freq_trap_beaten",
        "case_alpha_differs_ascii",
        "same_name_int_vs_str_id",
        "last_log_beats_uncalled",
        "idx0_beats_idx1",
        "digits_in_name_ignored",
        "query_with_0_or_1_matched",
    ]
    missing = [k for k in must_trigger if aggregate.get(k, 0) == 0]
    assert not missing, f"Edge cases NOT triggered: {missing}"
    print("\nALL 20 EDGE-CASE ASSERTIONS AND ALL 26 LETTERS VERIFIED!")


if __name__ == "__main__":
    main()
