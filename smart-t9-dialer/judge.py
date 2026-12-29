"""
Language-independent judge for Smart T9 Dialer Search.

Reads test pairs from ./tests/*.in and ./tests/*.out directly (never imports
or exposes the reference solution) and diagnoses failures per query.

Usage examples:
    python smart-t9-dialer/judge.py "python my_sol.py"
    python smart-t9-dialer/judge.py "./sol.exe"
    python smart-t9-dialer/judge.py "java Main" --test 03
    python smart-t9-dialer/judge.py "node sol.js" --timeout 3 --max-failures 5
"""

from __future__ import annotations

import argparse
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
import time
from dataclasses import dataclass

BASE_DIR = Path(__file__).resolve().parent
TESTS_DIR = BASE_DIR / "tests"

CHAR_TO_DIGIT = {
    ch: digit
    for digit, letters in {
        "2": "abc",
        "3": "def",
        "4": "ghi",
        "5": "jkl",
        "6": "mno",
        "7": "pqrs",
        "8": "tuv",
        "9": "wxyz",
    }.items()
    for ch in letters
}

ROW_RE = re.compile(r"^(-?\d+) (NUM|NAME|BOTH) (\d+) (\d+)(?: (\d+) (\d+))?$")
INT_RE = re.compile(r"^-?\d+$")
POS_INT_RE = re.compile(r"^[1-9]\d*$")


@dataclass
class Contact:
    cid: int
    phone: str
    name: str
    p_digits: str
    p_indices: list[int]
    n_digits: str
    n_indices: list[int]


@dataclass
class TestData:
    name: str
    in_path: Path
    out_path: Path
    raw_in: str
    raw_out: str
    contacts: dict[int, Contact]
    call_log: list[int]
    first_seen: dict[int, int]
    last_seen: dict[int, int]
    freq: dict[int, int]
    queries: list[str]
    expected_blocks: list[list[dict] | None]


@dataclass
class ParsedRow:
    raw: str
    cid: int
    tag: str
    pm: tuple[int, int] | None
    nm: tuple[int, int] | None


def split_command(cmd: str) -> list[str]:
    tokens = shlex.split(cmd, posix=(os.name != "nt"))
    cleaned: list[str] = []
    for tok in tokens:
        if len(tok) >= 2 and tok[0] == tok[-1] and tok[0] in ('"', "'"):
            cleaned.append(tok[1:-1])
        else:
            cleaned.append(tok)
    if not cleaned:
        raise ValueError("Empty command.")
    return cleaned


def build_contact(cid: int, phone: str, name: str) -> Contact:
    p_digits, p_indices = [], []
    for i, ch in enumerate(phone):
        if "0" <= ch <= "9":
            p_digits.append(ch)
            p_indices.append(i)
    n_digits, n_indices = [], []
    for i, ch in enumerate(name):
        mapped = CHAR_TO_DIGIT.get(ch.lower())
        if mapped is not None:
            n_digits.append(mapped)
            n_indices.append(i)
    return Contact(
        cid=cid,
        phone=phone,
        name=name,
        p_digits="".join(p_digits),
        p_indices=p_indices,
        n_digits="".join(n_digits),
        n_indices=n_indices,
    )


def parse_row(line: str) -> ParsedRow | None:
    m = ROW_RE.match(line)
    if not m:
        return None
    cid = int(m.group(1))
    tag = m.group(2)
    a, b = int(m.group(3)), int(m.group(4))
    c_str, d_str = m.group(5), m.group(6)
    if tag == "BOTH":
        if c_str is None or d_str is None:
            return None
        return ParsedRow(line, cid, tag, (a, b), (int(c_str), int(d_str)))
    if c_str is not None or d_str is not None:
        return None
    if tag == "NUM":
        return ParsedRow(line, cid, tag, (a, b), None)
    return ParsedRow(line, cid, tag, None, (a, b))


def parse_expected_blocks(raw_out: str, num_queries: int) -> list[list[dict] | None]:
    lines = raw_out.replace("\r\n", "\n").replace("\r", "\n").splitlines()
    blocks: list[list[dict] | None] = []
    idx = 0
    for _ in range(num_queries):
        head = lines[idx]
        idx += 1
        if head == "None":
            blocks.append(None)
            continue
        k = int(head)
        rows = []
        for _ in range(k):
            pr = parse_row(lines[idx])
            assert pr is not None, f"Corrupt .out file row: {lines[idx]!r}"
            rows.append(
                {
                    "raw": pr.raw,
                    "cid": pr.cid,
                    "tag": pr.tag,
                    "pm": pr.pm,
                    "nm": pr.nm,
                }
            )
            idx += 1
        blocks.append(rows)
    return blocks


def load_test(in_path: Path) -> TestData:
    out_path = in_path.with_suffix(".out")
    if not out_path.exists():
        raise FileNotFoundError(f"Missing expected output file: {out_path}")
    raw_in = in_path.read_text(encoding="utf-8")
    raw_out = out_path.read_text(encoding="utf-8")
    lines = raw_in.replace("\r\n", "\n").replace("\r", "\n").splitlines()
    idx = 0
    n = int(lines[idx].strip())
    idx += 1
    contacts: dict[int, Contact] = {}
    for _ in range(n):
        cid = int(lines[idx].strip())
        phone = lines[idx + 1]
        name = lines[idx + 2]
        idx += 3
        contacts[cid] = build_contact(cid, phone, name)
    log_len = int(lines[idx].strip())
    idx += 1
    call_log: list[int] = []
    first_seen: dict[int, int] = {}
    last_seen: dict[int, int] = {}
    freq: dict[int, int] = {}
    if log_len > 0:
        call_log = [int(tok) for tok in lines[idx].split()]
        idx += 1
        for pos, cid in enumerate(call_log):
            first_seen.setdefault(cid, pos)
            last_seen[cid] = pos
            freq[cid] = freq.get(cid, 0) + 1
    t = int(lines[idx].strip())
    idx += 1
    queries = lines[idx : idx + t]
    expected_blocks = parse_expected_blocks(raw_out, t)
    return TestData(
        name=in_path.stem,
        in_path=in_path,
        out_path=out_path,
        raw_in=raw_in,
        raw_out=raw_out,
        contacts=contacts,
        call_log=call_log,
        first_seen=first_seen,
        last_seen=last_seen,
        freq=freq,
        queries=queries,
        expected_blocks=expected_blocks,
    )


def safe_slice(text: str, bounds: tuple[int, int]) -> str:
    s, e = bounds
    if 0 <= s <= e < len(text):
        return repr(text[s : e + 1])
    if s > e:
        return f"<invalid reversed range [{s}, {e}] for len={len(text)}>"
    return f"<out of range [{s}, {e}] for len={len(text)}>"


def diagnose_bounds(
    kind: str,
    original: str,
    filtered: str,
    indices: list[int],
    query: str,
    exp: tuple[int, int],
    act: tuple[int, int],
) -> list[str]:
    hints: list[str] = []
    es, ee = exp
    as_, ae = act
    hints.append(
        f"{kind} bounds expected [{es}, {ee}] ({safe_slice(original, exp)}), "
        f"got [{as_}, {ae}] ({safe_slice(original, act)})"
    )
    if ae == ee + 1 and as_ == es:
        hints.append(f"  -> Hint: end index is +1 off (exclusive [start, end) instead of inclusive [start, end]?).")
    elif as_ == es + 1 and ae == ee + 1:
        hints.append(f"  -> Hint: both indices are +1 off (1-indexed instead of 0-indexed?).")
    elif as_ == es - 1 and ae == ee - 1:
        hints.append(f"  -> Hint: both indices are -1 off.")
    else:
        f_pos = filtered.find(query)
        if f_pos != -1 and (as_, ae) == (f_pos, f_pos + len(query) - 1):
            hints.append(
                f"  -> Hint: returned indices [{as_}, {ae}] into the FILTERED string "
                f"instead of the ORIGINAL {kind} string!"
            )
        elif as_ < es and ae >= ee:
            hints.append(
                f"  -> Hint: span starts too early and includes ignored leading character(s) "
                f"{original[as_:es]!r}."
            )
        elif as_ <= es and ae > ee:
            hints.append(
                f"  -> Hint: span ends too late and includes ignored trailing character(s) "
                f"{original[ee + 1 : ae + 1]!r}."
            )
        elif 0 <= as_ <= ae < len(original):
            extracted = (
                "".join(ch for ch in original[as_ : ae + 1] if "0" <= ch <= "9")
                if kind == "phone"
                else "".join(CHAR_TO_DIGIT.get(ch.lower(), "") for ch in original[as_ : ae + 1])
            )
            if extracted == query:
                if as_ > es:
                    hints.append(
                        f"  -> Hint: [{as_}, {ae}] is a valid match, but NOT the leftmost one "
                        f"(leftmost starts at {es}, not {as_})."
                    )
                elif as_ == es and ae > ee:
                    hints.append(
                        f"  -> Hint: trailing ignored character(s) {original[ee + 1 : ae + 1]!r} were included."
                    )
                elif as_ < es and ae == ee:
                    hints.append(
                        f"  -> Hint: leading ignored character(s) {original[as_:es]!r} were included."
                    )
    return hints


def diagnose_order_pair(
    td: TestData,
    exp_rows: list[dict],
    act_rows: list[ParsedRow],
) -> list[str]:
    exp_pos = {r["cid"]: i for i, r in enumerate(exp_rows)}
    exp_map = {r["cid"]: r for r in exp_rows}
    for i in range(len(act_rows)):
        c1 = act_rows[i].cid
        for j in range(i + 1, len(act_rows)):
            c2 = act_rows[j].cid
            if c1 not in exp_pos or c2 not in exp_pos:
                continue
            if exp_pos[c1] > exp_pos[c2]:
                # actual puts c1 before c2, but expected puts c2 before c1
                hi, lo = c2, c1  # hi should be before lo
                r_hi = exp_map[hi]
                r_lo = exp_map[lo]
                c_hi = td.contacts[hi]
                c_lo = td.contacts[lo]
                rec_hi = td.first_seen.get(hi)
                rec_lo = td.first_seen.get(lo)

                lines = [
                    f"Order mismatch: printed id={lo} ({c_lo.name!r}, {r_lo['tag']}) "
                    f"before id={hi} ({c_hi.name!r}, {r_hi['tag']}), but id={hi} should come first."
                ]
                if rec_hi != rec_lo:
                    lines.append(
                        f"  -> Call log recency: id={hi} first seen at index "
                        f"{rec_hi if rec_hi is not None else 'NONE'}, "
                        f"id={lo} first seen at index {rec_lo if rec_lo is not None else 'NONE'}."
                    )
                    if rec_hi == 0:
                        lines.append("  -> Hint: index 0 in the call log may be treated as falsy/uncalled!")
                    if hi == 0:
                        lines.append("  -> Hint: contact id 0 may be treated as falsy!")
                    if rec_hi is not None and rec_lo is not None:
                        if td.last_seen.get(hi, -1) > rec_lo:
                            lines.append(
                                f"  -> Hint: id={hi} appears again later at call log index {td.last_seen[hi]}; "
                                "duplicate entries must NOT overwrite its earliest index."
                            )
                        if td.freq.get(hi, 0) < td.freq.get(lo, 0):
                            lines.append(
                                f"  -> Hint: id={lo} has more calls ({td.freq[lo]} vs {td.freq[hi]}), "
                                "but ranking uses recency, NOT call frequency."
                            )
                    elif rec_hi is not None and r_hi["tag"] == "NAME" and r_lo["tag"] in ("NUM", "BOTH"):
                        lines.append(
                            "  -> Hint: call log recency ranks strictly above match type (NUM/BOTH)."
                        )
                    elif rec_hi == len(td.call_log) - 1:
                        lines.append(
                            "  -> Hint: contact is at the very last call log index (off-by-one boundary?)."
                        )
                else:
                    hi_is_num = r_hi["tag"] in ("NUM", "BOTH")
                    lo_is_num = r_lo["tag"] in ("NUM", "BOTH")
                    if hi_is_num and not lo_is_num:
                        lines.append(
                            "  -> Hint: within the same recency tier, number matches (NUM/BOTH) "
                            "must rank above NAME-only matches."
                        )
                    elif c_hi.name.lower() != c_lo.name.lower():
                        if r_hi["tag"] != r_lo["tag"] and hi_is_num and lo_is_num:
                            lines.append(
                                f"  -> Hint: BOTH and NUM share the exact same match-type priority "
                                f"(do not rank {r_lo['tag']} above {r_hi['tag']}); break ties alphabetically."
                            )
                        elif c_hi.name > c_lo.name:
                            lines.append(
                                f"  -> Hint: alphabetical tie-breaker is case-insensitive "
                                f"({c_hi.name.lower()!r} < {c_lo.name.lower()!r})."
                            )
                        else:
                            alpha_hi = "".join(ch.lower() for ch in c_hi.name if ch.isalnum())
                            alpha_lo = "".join(ch.lower() for ch in c_lo.name if ch.isalnum())
                            if alpha_hi > alpha_lo:
                                lines.append(
                                    "  -> Hint: sort by lowercased ASCII strings directly without stripping "
                                    "spaces or punctuation."
                                )
                    else:
                        if str(hi) > str(lo):
                            lines.append(
                                f"  -> Hint: identical names break ties by ascending INTEGER id "
                                f"({hi} < {lo}), not string order ({str(lo)!r} < {str(hi)!r})."
                            )
                        else:
                            lines.append(
                                f"  -> Hint: identical names break ties by ascending id ({hi} < {lo})."
                            )
                return lines
    return []


def diagnose_extra_contact(td: TestData, query: str, cid: int) -> list[str]:
    if cid not in td.contacts:
        return [f"  - Extra unknown contact id={cid} (does not exist in input!)"]
    c = td.contacts[cid]
    notes = [f"  - Extra id={cid} ({c.name!r}, phone={c.phone!r}) should NOT match query {query!r}."]
    if any(ch.isdigit() for ch in c.name):
        naive = "".join(ch if ch.isdigit() else CHAR_TO_DIGIT.get(ch.lower(), "") for ch in c.name)
        if query in naive:
            notes.append(
                f"    -> Hint: digits inside name {c.name!r} must be ignored during T9 name matching."
            )
    if ("0" in query or "1" in query) and not (query in c.p_digits):
        notes.append(
            f"    -> Hint: query {query!r} contains '0' or '1', which have no T9 letters."
        )
    return notes


def judge_submission_output(
    td: TestData,
    raw_actual: str,
    max_failures: int,
) -> tuple[str, list[str]]:
    norm = raw_actual.replace("\r\n", "\n").replace("\r", "\n")
    if norm == "":
        return "PE", ["Empty stdout (expected output for " f"{len(td.queries)} queries)."]

    act_lines = norm.split("\n")
    if act_lines and act_lines[-1] == "":
        act_lines.pop()

    # Detect blank lines early (common mistake: blank lines between queries)
    blank_positions = [i + 1 for i, ln in enumerate(act_lines) if ln == ""]
    if blank_positions:
        return "PE", [
            f"Found unexpected blank line(s) at line {blank_positions[:5]} "
            "(do not print blank lines between queries)."
        ]

    # Walk expected and actual query-by-query
    idx = 0
    failures: list[str] = []
    verdict = "AC"

    for qi, (query, exp_block) in enumerate(zip(td.queries, td.expected_blocks), start=1):
        if idx >= len(act_lines):
            verdict = "PE" if verdict == "AC" else verdict
            failures.append(
                f"Query #{qi} ({query!r}): unexpected EOF at output line {idx + 1} "
                f"(expected {'None' if exp_block is None else f'{len(exp_block)} result line(s)'})."
            )
            break

        head = act_lines[idx]
        head_line_no = idx + 1
        idx += 1

        if head == "None":
            if exp_block is not None:
                verdict = "WA" if verdict == "AC" else verdict
                if len(failures) < max_failures:
                    sample_ids = ", ".join(str(r["cid"]) for r in exp_block[:5])
                    more = f" (+{len(exp_block) - 5} more)" if len(exp_block) > 5 else ""
                    failures.append(
                        f"Query #{qi} ({query!r}) [line {head_line_no}]: "
                        f"printed 'None', expected {len(exp_block)} match(es): ids [{sample_ids}{more}]."
                    )
            continue

        if head.lower() == "none":
            return "PE", [
                f"Query #{qi} ({query!r}) [line {head_line_no}]: "
                f"wrong casing {head!r} (must be exact 'None')."
            ]

        if not POS_INT_RE.match(head):
            if head == "0":
                return "PE", [
                    f"Query #{qi} ({query!r}) [line {head_line_no}]: "
                    "printed '0' (when there are no matches, print 'None', not '0')."
                ]
            return "PE", [
                f"Query #{qi} ({query!r}) [line {head_line_no}]: "
                f"expected a positive integer count or 'None', got {head!r}."
            ]

        k = int(head)
        if idx + k > len(act_lines):
            return "PE", [
                f"Query #{qi} ({query!r}) [line {head_line_no}]: "
                f"declared count K={k}, but only {len(act_lines) - idx} line(s) remain in output."
            ]

        act_rows: list[ParsedRow] = []
        for offset in range(k):
            row_line_no = idx + 1
            raw_row = act_lines[idx]
            idx += 1
            pr = parse_row(raw_row)
            if pr is None:
                hint = ""
                if re.search(r"\b(num|name|both)\b", raw_row):
                    hint = " (match tags must be uppercase: NUM, NAME, BOTH)"
                elif "  " in raw_row or raw_row != raw_row.strip():
                    hint = " (use single spaces with no leading/trailing spaces)"
                return "PE", [
                    f"Query #{qi} ({query!r}) [line {row_line_no}]: "
                    f"malformed contact row {raw_row!r}{hint}."
                ]
            act_rows.append(pr)

        if exp_block is None:
            verdict = "WA"
            if len(failures) < max_failures:
                lines = [
                    f"Query #{qi} ({query!r}) [line {head_line_no}]: "
                    f"expected 'None', got {k} match(es)."
                ]
                for pr in act_rows[:3]:
                    lines.extend(diagnose_extra_contact(td, query, pr.cid))
                failures.append("\n".join(lines))
            continue

        # Fast exact check
        if len(act_rows) == len(exp_block) and all(
            a.raw == e["raw"] for a, e in zip(act_rows, exp_block)
        ):
            continue

        verdict = "WA"
        if len(failures) >= max_failures:
            continue

        diag: list[str] = [f"Query #{qi} ({query!r}) [line {head_line_no}]:"]

        # Duplicate contact IDs inside actual output
        seen_cids: set[int] = set()
        dup_cids: list[int] = []
        for pr in act_rows:
            if pr.cid in seen_cids:
                dup_cids.append(pr.cid)
            seen_cids.add(pr.cid)
        if dup_cids:
            diag.append(
                f"  - Duplicate contact id(s) printed: {sorted(set(dup_cids))} "
                "(a contact matching both phone and name must appear ONCE as BOTH)."
            )

        exp_by_id = {r["cid"]: r for r in exp_block}
        act_first_by_id: dict[int, ParsedRow] = {}
        for pr in act_rows:
            act_first_by_id.setdefault(pr.cid, pr)

        missing = [r["cid"] for r in exp_block if r["cid"] not in act_first_by_id]
        extra = [pr.cid for pr in act_rows if pr.cid not in exp_by_id]

        if missing:
            diag.append(f"  - Missing expected contact(s) ({len(missing)}):")
            for cid in missing[:3]:
                r = exp_by_id[cid]
                c = td.contacts[cid]
                diag.append(
                    f"    * id={cid} ({c.name!r}, phone={c.phone!r}) -> expected `{r['raw']}`"
                )
            if len(missing) > 3:
                diag.append(f"    * ... and {len(missing) - 3} more missing")

        if extra:
            diag.append(f"  - Unexpected extra contact(s) ({len(extra)}):")
            for cid in extra[:3]:
                diag.extend("  " + ln for ln in diagnose_extra_contact(td, query, cid))
            if len(extra) > 3:
                diag.append(f"    * ... and {len(extra) - 3} more extra")

        # Ranking order diagnosis (only when relative order of shared contacts differs)
        shared_act = [pr for pr in act_rows if pr.cid in exp_by_id]
        dedup_shared = []
        seen_s = set()
        for pr in shared_act:
            if pr.cid not in seen_s:
                dedup_shared.append(pr)
                seen_s.add(pr.cid)
        order_notes = diagnose_order_pair(td, exp_block, dedup_shared)
        if order_notes:
            diag.append("  - " + order_notes[0])
            for note in order_notes[1:]:
                diag.append("  " + note)

        # Match type & bounds diagnosis for shared contacts
        detail_count = 0
        for r in exp_block:
            cid = r["cid"]
            if cid not in act_first_by_id:
                continue
            pr = act_first_by_id[cid]
            if pr.raw == r["raw"]:
                continue
            c = td.contacts[cid]
            if pr.tag != r["tag"]:
                diag.append(
                    f"  - Wrong match type for id={cid} ({c.name!r}, phone={c.phone!r}): "
                    f"expected `{r['raw']}`, got `{pr.raw}`."
                )
            else:
                if r["tag"] == "BOTH" and pr.pm == r["nm"] and pr.nm == r["pm"]:
                    diag.append(
                        f"  - Swapped BOTH bounds for id={cid} ({c.name!r}): "
                        f"expected `{r['raw']}`, got `{pr.raw}` "
                        "(phone bounds must come BEFORE name bounds)."
                    )
                else:
                    diag.append(
                        f"  - Wrong highlight bounds for id={cid} ({c.name!r}, phone={c.phone!r}):"
                    )
                    if r["pm"] is not None and pr.pm is not None and r["pm"] != pr.pm:
                        for h in diagnose_bounds(
                            "phone", c.phone, c.p_digits, c.p_indices, query, r["pm"], pr.pm
                        ):
                            diag.append("    " + h)
                    if r["nm"] is not None and pr.nm is not None and r["nm"] != pr.nm:
                        for h in diagnose_bounds(
                            "name", c.name, c.n_digits, c.n_indices, query, r["nm"], pr.nm
                        ):
                            diag.append("    " + h)
            detail_count += 1
            if detail_count >= 3:
                break

        failures.append("\n".join(diag))

    # Extra trailing lines after all T queries
    if idx < len(act_lines):
        if verdict == "AC":
            verdict = "PE"
        failures.append(
            f"Trailing extra output starting at line {idx + 1}: "
            f"{len(act_lines) - idx} unexpected line(s), first={act_lines[idx]!r}."
        )

    return verdict, failures


def run_test(
    cmd_args: list[str],
    td: TestData,
    timeout: float,
    max_failures: int,
) -> tuple[str, float, list[str]]:
    start = time.perf_counter()
    try:
        proc = subprocess.run(
            cmd_args,
            input=td.raw_in,
            text=True,
            encoding="utf-8",
            errors="replace",
            capture_output=True,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        elapsed_ms = (time.perf_counter() - start) * 1000.0
        return "TLE", elapsed_ms, [f"Exceeded time limit of {timeout:.2f}s."]
    except FileNotFoundError as exc:
        return "RE", 0.0, [f"Could not execute command {cmd_args[0]!r}: {exc}"]

    elapsed_ms = (time.perf_counter() - start) * 1000.0
    if proc.returncode != 0:
        stderr_snip = proc.stderr.strip().splitlines()[:8]
        details = [f"Exited with non-zero code {proc.returncode}."]
        if stderr_snip:
            details.append("Stderr:")
            details.extend(f"  {ln}" for ln in stderr_snip)
        return "RE", elapsed_ms, details

    verdict, failures = judge_submission_output(td, proc.stdout, max_failures)
    return verdict, elapsed_ms, failures


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Diagnostic judge for Smart T9 Dialer Search."
    )
    parser.add_argument(
        "command",
        help='Command to run the solution, e.g. "python my_sol.py" or "./sol.exe"',
    )
    parser.add_argument(
        "--test",
        default=None,
        help="Run only test files whose name contains this substring (e.g. 03).",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=5.0,
        help="Per-test time limit in seconds (default: 5.0).",
    )
    parser.add_argument(
        "--max-failures",
        type=int,
        default=3,
        help="Max failed queries to print per test file (default: 3).",
    )
    parser.add_argument(
        "--show-all",
        action="store_true",
        help="Print every failed query per test file.",
    )
    parser.add_argument(
        "--tests-dir",
        type=Path,
        default=TESTS_DIR,
        help="Directory containing .in/.out test pairs (default: smart-t9-dialer/tests).",
    )
    args = parser.parse_args()

    try:
        cmd_args = split_command(args.command)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    in_files = sorted(args.tests_dir.glob("*.in"))
    if args.test:
        in_files = [p for p in in_files if args.test in p.name]
    if not in_files:
        print(f"No matching test files found in {args.tests_dir}", file=sys.stderr)
        return 2

    max_failures = 10**9 if args.show_all else max(1, args.max_failures)

    passed = 0
    total = len(in_files)
    all_details: list[tuple[str, str, list[str]]] = []

    print(f"Running {total} test suite(s) with: {args.command}\n")
    for in_path in in_files:
        td = load_test(in_path)
        verdict, elapsed_ms, details = run_test(cmd_args, td, args.timeout, max_failures)
        if verdict == "AC":
            passed += 1
        print(f"  [{verdict:>3}] {td.name:<28} {elapsed_ms:7.1f} ms  (N={len(td.contacts)}, L={len(td.call_log)}, T={len(td.queries)})")
        if verdict != "AC":
            all_details.append((td.name, verdict, details))

    print(f"\nResult: {passed}/{total} passed.")
    if all_details:
        print("\n=== Failure Diagnostics ===")
        for name, verdict, details in all_details:
            print(f"\n[{verdict}] {name}")
            for block in details:
                for line in block.splitlines():
                    print(f"  {line}")
        return 1

    print("All test cases accepted!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
