# Public Test Cases - Smart T9 Dialer Search

All test cases are paired as `<name>.in` and `<name>.out` and follow the exact format and constraints in [../PROBLEM.md](../PROBLEM.md).

| Test File | `N` | `L` | `T` | What It Covers |
|-----------|-----|-----|-----|----------------|
| `01_sample_1` | 6 | 4 | 5 | Sample Test Case 1 from `PROBLEM.md` (recency beats match type, duplicate call log, `NUM` vs `BOTH`, punctuation span, `None`). |
| `02_sample_2` | 4 | 0 | 4 | Sample Test Case 2 from `PROBLEM.md` (`L = 0` omitted line, leftmost match across `-`, identical case-insensitive names, digit inside name ignored). |
| `03_edge_cases_rich` | 41 | 23 | 52 | Hand-crafted adversarial suite: `id = 0` and call log index `0` falsy traps, integer vs string ID sorting (`2, 9, 10, 100`), T9 collisions (`4663`, `228`), `BOTH` vs `NUM` in both alphabetical orders, frequency trap (10 calls at indices `5..14` losing to 1 call at index `4`), last call log index beating uncalled, leftmost spanning match beating later clean match, overlapping/backtracking patterns (`222-223`, `Raaahul`, `00-010012`), letters/symbols in phone numbers (`x42`, `#`), digits/symbols in names (`Team #2`, `Floor 10 - Lab 01`, `Agent 007`, `N/A - 0123`), leading/trailing punctuation excluded, all 26 letters (`pqrs`/`wxyz` boundaries), case-insensitive ASCII tie-breaking, queries with `0`/`1`, single-digit queries, and `None` cases. |
| `04_empty_call_log` | 41 | 0 | 27 | Same rich 41-contact list with `L = 0` (omitted call log line) to isolate match-type priority, lowercased ASCII sorting (including punctuation like `[`, `(`), and integer `id` tie-breaking. |
| `05_minimal_n1` | 1 | 0 | 2 | Absolute minimum size (`N = 1`, `L = 0`, 1-char phone/name): one `BOTH` match and one `None`. |
| `06_boundaries` | 6 | 1 | 15 | Exact length boundaries: `|phone|` in `[1, 20]`, `|name|` in `[1, 60]`, `|Q|` in `[1, 15]`, `L = 1`, separator-only phone/name (never matching their own field), and near-miss 15-digit queries. |
| `07_stress_max_constraints` | 100 | 500 | 100 | Exact maximum constraints from `PROBLEM.md` (`N = 100`, `L = 500`, `T = 100`) with heavy call-log duplicates, 12 identical-name contacts with scrambled numeric IDs, 16 T9-colliding contacts, mixed separator formats, and 100 queries including max-length 15-digit and `None` cases. |
