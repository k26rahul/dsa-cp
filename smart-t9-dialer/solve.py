from pathlib import Path
import sys

CHAR_TO_DIGIT = {}
for digit, letters in {
    "2": "abc",
    "3": "def",
    "4": "ghi",
    "5": "jkl",
    "6": "mno",
    "7": "pqrs",
    "8": "tuv",
    "9": "wxyz",
}.items():
    for ch in letters:
        CHAR_TO_DIGIT[ch] = digit


def build_phone_digits(phone: str) -> tuple[str, list[int]]:
    digits = []
    indices = []
    for idx, ch in enumerate(phone):
        if "0" <= ch <= "9":
            digits.append(ch)
            indices.append(idx)
    return "".join(digits), indices


def build_name_digits(name: str) -> tuple[str, list[int]]:
    digits = []
    indices = []
    for idx, ch in enumerate(name):
        mapped = CHAR_TO_DIGIT.get(ch.lower())
        if mapped is not None:
            digits.append(mapped)
            indices.append(idx)
    return "".join(digits), indices


def find_match(filtered: str, indices: list[int], query: str) -> tuple[int, int] | None:
    pos = filtered.find(query)
    if pos == -1:
        return None
    return indices[pos], indices[pos + len(query) - 1]


def solve_text(raw_input: str) -> str:
    lines = raw_input.splitlines()
    cursor = 0

    n = int(lines[cursor].strip())
    cursor += 1

    contacts = []
    for _ in range(n):
        cid = int(lines[cursor].strip())
        phone = lines[cursor + 1]
        name = lines[cursor + 2]
        cursor += 3
        p_digits, p_indices = build_phone_digits(phone)
        n_digits, n_indices = build_name_digits(name)
        contacts.append(
            {
                "id": cid,
                "phone": phone,
                "name": name,
                "name_lower": name.lower(),
                "p_digits": p_digits,
                "p_indices": p_indices,
                "n_digits": n_digits,
                "n_indices": n_indices,
            }
        )

    log_len = int(lines[cursor].strip())
    cursor += 1

    recency: dict[int, int] = {}
    if log_len > 0:
        log_ids = [int(tok) for tok in lines[cursor].split()]
        cursor += 1
        for idx, cid in enumerate(log_ids):
            if cid not in recency:
                recency[cid] = idx

    t = int(lines[cursor].strip())
    cursor += 1

    queries = lines[cursor : cursor + t]
    no_recency = log_len + 1

    out_lines: list[str] = []
    for query in queries:
        matches = []
        for c in contacts:
            pm = find_match(c["p_digits"], c["p_indices"], query)
            nm = find_match(c["n_digits"], c["n_indices"], query)
            if pm is None and nm is None:
                continue

            has_num = pm is not None
            rank_recency = recency.get(c["id"], no_recency)
            rank_type = 0 if has_num else 1
            sort_key = (rank_recency, rank_type, c["name_lower"], c["id"])

            if pm is not None and nm is not None:
                line = f"{c['id']} BOTH {pm[0]} {pm[1]} {nm[0]} {nm[1]}"
            elif pm is not None:
                line = f"{c['id']} NUM {pm[0]} {pm[1]}"
            else:
                assert nm is not None
                line = f"{c['id']} NAME {nm[0]} {nm[1]}"

            matches.append((sort_key, line))

        if not matches:
            out_lines.append("None")
        else:
            matches.sort(key=lambda item: item[0])
            out_lines.append(str(len(matches)))
            for _, line in matches:
                out_lines.append(line)

    return "\n".join(out_lines) + "\n"


def main() -> None:
    if len(sys.argv) == 2:
        raw = Path(sys.argv[1]).read_text(encoding="utf-8")
    else:
        raw = sys.stdin.read()
    sys.stdout.write(solve_text(raw))


if __name__ == "__main__":
    main()
