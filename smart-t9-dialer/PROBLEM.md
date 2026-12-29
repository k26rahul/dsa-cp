# Smart T9 Dialer Search

## Problem Statement

When you open the dialer app on a phone, a classic T9 keypad appears. Each key from `2` to `9` is labeled with a group of letters, while `0` and `1` have no letters:

| Key | Letters |
|-----|---------|
| `0` | *(none)* |
| `1` | *(none)* |
| `2` | `a, b, c` |
| `3` | `d, e, f` |
| `4` | `g, h, i` |
| `5` | `j, k, l` |
| `6` | `m, n, o` |
| `7` | `p, q, r, s` |
| `8` | `t, u, v` |
| `9` | `w, x, y, z` |

Uppercase and lowercase letters map to the same digit (for example, both `R` and `r` map to `7`).

As the user types a string of digits `Q`:
- They might be typing part of a contact's **phone number** (start, middle, or end).
- Or they might be spelling part of a contact's **name** using the T9 keypad (for example, typing `72485` spells `RAHUL`, and even typing `724` matches the start of `Rahul`).

Given a contact list, a call log ordered from most recent to oldest, and multiple digit queries `Q`, return the matching contacts for each query in descending order of preference, along with the exact **0-indexed inclusive** highlight bounds `[start, end]` in the original strings.

---

## Matching Rules

A contact matches query `Q` if it satisfies **Number Matching**, **Name Matching**, or **both**. If it matches both, the contact is listed **only once** with both sets of bounds.

---

### Rule 1: Number Matching

1. Keep only digit characters (`0-9`) from the contact's `phone` string. Ignore everything else (spaces, `-`, `+`, `(`, `)`, etc.).
2. Check whether `Q` appears as a contiguous substring inside that filtered sequence of digits. A match is allowed to span across ignored characters.
3. If `Q` appears more than once, choose the **leftmost** occurrence (the one starting at the smallest index in the original `phone` string).
4. Return the **0-indexed inclusive** indices `[ns, ne]` in the **original** `phone` string:
   - `ns` is the original index of the **first matched digit**.
   - `ne` is the original index of the **last matched digit**.
   - Ignored characters **between** `ns` and `ne` are included in the highlight span.
   - Ignored characters **before** `ns` or **after** `ne` are **not** included.

#### Examples (Number Matching)

**Example 1A - Basic prefix, middle, and suffix matches**

Phone: `9876543210`

| Index | `0` | `1` | `2` | `3` | `4` | `5` | `6` | `7` | `8` | `9` |
|-------|-----|-----|-----|-----|-----|-----|-----|-----|-----|-----|
| Char  | `9` | `8` | `7` | `6` | `5` | `4` | `3` | `2` | `1` | `0` |

- Query `987` -> match `[0, 2]` (`"987"`)
- Query `654` -> match `[3, 5]` (`"654"`)
- Query `210` -> match `[7, 9]` (`"210"`)
- Query `984` -> no match (not contiguous)

**Example 1B - Matching across spaces, hyphens, and symbols**

Phone: `+91 98765-43210`

| Index | `0` | `1` | `2` | `3` | `4` | `5` | `6` | `7` | `8` | `9` | `10` | `11` | `12` | `13` | `14` |
|-------|-----|-----|-----|-----|-----|-----|-----|-----|-----|-----|------|------|------|------|------|
| Char  | `+` | `9` | `1` | ` ` | `9` | `8` | `7` | `6` | `5` | `-` | `4` | `3` | `2` | `1` | `0` |
| Kept? | no  | yes | yes | no  | yes | yes | yes | yes | yes | no  | yes | yes | yes | yes | yes |

Filtered digits: `919876543210`

- Query `543` -> match `[8, 11]` (`"5-43"`). The hyphen at index `9` is between matched digits `5` and `4`, so it is inside the span.
- Query `198` -> match `[2, 5]` (`"1 98"`). The space at index `3` is inside the span.
- Query `91` -> match `[1, 2]` (`"91"`). The leading `+` (index `0`) and trailing space (index `3`) are **not** included.
- Query `43210` -> match `[10, 14]` (`"43210"`). The preceding `-` (index `9`) is **not** included.

**Example 1C - Leading bracket and multiple separators**

Phone: `(555) 010-2020`

- Query `5550` -> match `[1, 6]` (`"555) 0"`). The opening `(` at index `0` is **not** included.

**Example 1D - Multiple occurrences (always pick leftmost)**

Phone: `12-1212`

| Index | `0` | `1` | `2` | `3` | `4` | `5` | `6` |
|-------|-----|-----|-----|-----|-----|-----|-----|
| Char  | `1` | `2` | `-` | `1` | `2` | `1` | `2` |

- Query `12` appears at `[0, 1]`, `[3, 4]`, and `[5, 6]`. Choose leftmost: `[0, 1]` (`"12"`).
- Query `212` appears at `[1, 4]` (`"2-12"`) and `[4, 6]` (`"212"`). Choose leftmost: `[1, 4]` (`"2-12"`), even though the later occurrence has no separator.

---

### Rule 2: Name Matching (T9)

1. Keep only alphabetic characters (`a-z`, `A-Z`) from the contact's `name` string (case-insensitive) and convert each letter to its T9 digit. Ignore everything else (spaces, `.`, `(`, `)`, `-`, `#`, digits inside the name, etc.).
2. Check whether `Q` appears as a contiguous substring inside that filtered T9 digit sequence. A match is allowed to span across ignored characters.
3. If `Q` appears more than once, choose the **leftmost** occurrence (the one starting at the smallest index in the original `name` string).
4. Return the **0-indexed inclusive** indices `[ms, me]` in the **original** `name` string:
   - `ms` is the original index of the **first matched letter**.
   - `me` is the original index of the **last matched letter**.
   - Ignored characters **between** `ms` and `me` are included in the highlight span.
   - Ignored characters **before** `ms` or **after** `me` are **not** included.

#### Examples (Name Matching)

**Example 2A - Basic T9 match (case-insensitive)**

Name: `Rahul`

| Index | `0` | `1` | `2` | `3` | `4` |
|-------|-----|-----|-----|-----|-----|
| Char  | `R` | `a` | `h` | `u` | `l` |
| Digit | `7` | `2` | `4` | `8` | `5` |

- Query `724` -> match `[0, 2]` (`"Rah"`)
- Query `248` -> match `[1, 3]` (`"ahu"`)
- Query `485` -> match `[2, 4]` (`"hul"`)
- Query `72485` -> match `[0, 4]` (`"Rahul"`)

**Example 2B - Matching across period and space**

Name: `R. Sharma`

| Index | `0` | `1` | `2` | `3` | `4` | `5` | `6` | `7` | `8` |
|-------|-----|-----|-----|-----|-----|-----|-----|-----|-----|
| Char  | `R` | `.` | ` ` | `S` | `h` | `a` | `r` | `m` | `a` |
| Digit | `7` | -   | -   | `7` | `4` | `2` | `7` | `6` | `2` |

Filtered T9 digits: `7742762`

- Query `77` -> match `[0, 3]` (`"R. S"`)
- Query `774` -> match `[0, 4]` (`"R. Sh"`)
- Query `427` -> match `[4, 6]` (`"har"`)

**Example 2C - Leading and trailing punctuation excluded**

Name: `(Dr.) John`

| Index | `0` | `1` | `2` | `3` | `4` | `5` | `6` | `7` | `8` | `9` |
|-------|-----|-----|-----|-----|-----|-----|-----|-----|-----|-----|
| Char  | `(` | `D` | `r` | `.` | `)` | ` ` | `J` | `o` | `h` | `n` |
| Digit | -   | `3` | `7` | -   | -   | -   | `5` | `6` | `4` | `6` |

- Query `37` -> match `[1, 2]` (`"Dr"`). The surrounding `(`, `.`, `)`, and space are **not** included.
- Query `75` -> match `[2, 6]` (`"r.) J"`). The characters between `r` and `J` are included.

**Example 2D - Digits and symbols inside a name are ignored**

Name: `Team #2 (Ops)`

| Index | `0` | `1` | `2` | `3` | `4` | `5` | `6` | `7` | `8` | `9` | `10` | `11` | `12` |
|-------|-----|-----|-----|-----|-----|-----|-----|-----|-----|-----|------|------|------|
| Char  | `T` | `e` | `a` | `m` | ` ` | `#` | `2` | ` ` | `(` | `O` | `p` | `s` | `)` |
| Digit | `8` | `3` | `2` | `6` | -   | -   | -   | -   | -   | `6` | `7` | `7` | -   |

The `2` at index `6` is ignored because it is not an alphabetic character.

- Query `667` -> match `[3, 10]` (`"m #2 (Op"`)
- Query `62` -> no match (the `2` in `Team #2` is ignored)

**Example 2E - Multiple occurrences (always pick leftmost)**

Name: `Ana (Anna)`

| Index | `0` | `1` | `2` | `3` | `4` | `5` | `6` | `7` | `8` | `9` |
|-------|-----|-----|-----|-----|-----|-----|-----|-----|-----|-----|
| Char  | `A` | `n` | `a` | ` ` | `(` | `A` | `n` | `n` | `a` | `)` |
| Digit | `2` | `6` | `2` | -   | -   | `2` | `6` | `6` | `2` | -   |

- Query `26` appears at `[0, 1]` (`"An"`) and `[5, 6]` (`"An"`). Choose leftmost: `[0, 1]` (`"An"`).
- Query `22` matches `[2, 5]` (`"a (A"`).

---

### Rule 3: Matching Both Number and Name

A contact can match **both** its phone number and its name for the same query.

- Example: Contact `102` has phone `724-8500` and name `Rahul`.
- Query: `7248`
  - Phone match: `[0, 4]` (`"724-8"`)
  - Name match: `[0, 3]` (`"Rahu"`)
  - Result tag: `BOTH 0 4 0 3` (listed once, with phone bounds first and name bounds second).

---

## Ranking Order (Descending Preference)

Sort all matching contacts from highest preference (printed first) to lowest preference using these 3 rules in order:

1. **Call log recency (highest priority)**
   - The call log is ordered from most recent (`index 0`) to oldest (`index L - 1`).
   - Any contact present in the call log ranks **strictly above** any contact not in the call log, regardless of match type.
   - Between two contacts in the call log, the one with the **smaller index of its first (most recent) occurrence** ranks higher.
   - Duplicates in the call log do **not** affect rank beyond a contact's earliest (most recent) index.

2. **Match type**
   - A contact with a **number match** (`NUM` or `BOTH`) ranks **strictly above** a contact with only a **name match** (`NAME`).
   - Having both a number match and a name match (`BOTH`) does **not** receive any extra priority over a number-only match (`NUM`). They are treated equally in this tier.

3. **Alphabetical tie-breaker**
   - Sort by `name` converted to lowercase in ascending **lexicographical (ASCII) order** (for example, `"amit"` comes before `"Bob"`, and characters like `[`, `(`, spaces, and punctuation are compared directly as part of the lowercased string - do **not** strip them when sorting).
   - If two contacts have identical lowercased names, break the tie by ascending **integer** `id` (for example, `2` comes before `10`).

#### Examples (Ranking)

- **Recency beats match type:**
  Contact `A` is in the call log at index `0` and has a `NAME` match. Contact `B` is not in the call log and has a `NUM` match.
  -> `A` ranks above `B`.

- **Duplicates in the call log:**
  Call log is `[103, 101, 103, 105]`.
  - `103` has recency index `0` (not `2`).
  - `101` has recency index `1`.
  - `105` has recency index `3`.
  -> Order among these three is `103`, then `101`, then `105`.

- **`NUM` and `BOTH` are tied at the same match-type tier:**
  Neither `Amit Patel` (`NUM`) nor `Rahul` (`BOTH`) is in the call log. Both qualify as number matches, so we fall through to alphabetical order.
  -> `Amit Patel` ranks above `Rahul`.

- **Identical names (case-insensitive):**
  Neither `205` (`"sam"`) nor `201` (`"Sam"`) is in the call log, and both have `NAME` matches. Their names tie ignoring case, so ascending `id` wins.
  -> `201` ranks above `205`.

---

## Input Format

```text
N
id_1
phone_1
name_1
id_2
phone_2
name_2
...
id_N
phone_N
name_N
L
log_0 log_1 ... log_{L-1}
T
query_1
query_2
...
query_T
```

- `N`: integer, number of contacts.
- Next `3 * N` lines (3 lines per contact):
  - `id`: unique integer contact identifier.
  - `phone`: phone number string (may contain spaces, hyphens, `+`, `(`, `)`, etc.).
  - `name`: contact name string (may contain spaces, periods, brackets, punctuation, digits, etc.).
- `L`: integer, number of entries in the call log.
  - If `L > 0`, the next line contains `L` space-separated contact `id`s ordered from most recent (`log_0`) to oldest (`log_{L-1}`). Duplicates are allowed.
  - If `L == 0`, this line is **omitted** and `T` appears on the very next line.
- `T`: integer, number of test queries.
- Next `T` lines: each line is a non-empty digit string `Q`.

---

## Output Format

For each query `i` from `1` to `T`:

- If **no** contact matches, output a single line:
  ```text
  None
  ```
- Otherwise, output a single integer `K` (number of matching contacts) on the first line, followed by `K` lines in ranked order. Each line uses one of these exact formats (single spaces between tokens):
  - Number match only:
    ```text
    <id> NUM <ns> <ne>
    ```
  - Name match only:
    ```text
    <id> NAME <ms> <me>
    ```
  - Both number and name match:
    ```text
    <id> BOTH <ns> <ne> <ms> <me>
    ```

Do **not** print blank lines between queries.

---

## Constraints

- `1 <= N <= 100`
- `0 <= L <= 500`
- `1 <= T <= 100`
- `1 <= |phone| <= 20`
- `1 <= |name| <= 60`
- `1 <= |Q| <= 15`
- Every `id` in the call log exists in the contact list.
- Every query `Q` contains only characters `'0'` through `'9'`.
- All contact `phone` and `name` strings are non-empty printable ASCII.

---

## Sample Test Case 1

### Input

```text
6
101
+91 98765-43210
R. Sharma
102
724-8500
Rahul
103
555 0199
Riya (Work)
104
800 7248
Amit Patel
105
12-7248-99
Zara
106
749-0000
Kiran
4
103 101 103 105
5
7248
749
77
019
999
```

### Output

```text
3
105 NUM 3 6
104 NUM 4 7
102 BOTH 0 4 0 3
2
103 NAME 0 2
106 NUM 0 2
1
101 NAME 0 3
1
103 NUM 4 6
None
```

### Explanation

Call log recency indices: `103 -> 0`, `101 -> 1`, `105 -> 3` (`103` appears again at index `2`, which is ignored). Contacts `102`, `104`, and `106` are not in the call log.

1. **Query `7248`:**
   - `105` (recency `3`): phone `12-7248-99` matches at `[3, 6]` (`"7248"`) -> `NUM 3 6`.
   - `104` (not called): phone `800 7248` matches at `[4, 7]` (`"7248"`) -> `NUM 4 7`.
   - `102` (not called): phone `724-8500` matches at `[0, 4]` (`"724-8"`) and name `Rahul` (`72485`) matches at `[0, 3]` (`"Rahu"`) -> `BOTH 0 4 0 3`.
   - Order: `105` comes first because it is in the call log. Between `104` (`NUM`) and `102` (`BOTH`), `BOTH` has no priority over `NUM`, so alphabetical order puts `Amit Patel` (`104`) before `Rahul` (`102`).

2. **Query `749`:**
   - `103` (recency `0`): name `Riya (Work)` (`74929675`) matches at `[0, 2]` (`"Riy"`) -> `NAME 0 2`.
   - `106` (not called): phone `749-0000` matches at `[0, 2]` (`"749"`) -> `NUM 0 2`.
   - Order: `103` ranks above `106` because call log recency beats match type.

3. **Query `77`:**
   - `101`: name `R. Sharma` (`7742762`) matches at `[0, 3]` (`"R. S"`), spanning the period and space -> `NAME 0 3`.

4. **Query `019`:**
   - `103`: phone `555 0199` matches at `[4, 6]` (`"019"`) -> `NUM 4 6`.

5. **Query `999`:**
   - No contact matches -> `None`.

---

## Sample Test Case 2 (Edge Cases)

### Input

```text
4
205
12-1212
sam
201
(555) 010-2020
Sam
203
999-8888
anna
204
333-4444
Team #2 (Ops)
0
4
212
726
66
62
```

### Output

```text
1
205 NUM 1 4
2
201 NAME 0 2
205 NAME 0 2
2
203 NAME 1 2
204 NAME 3 9
1
203 NAME 2 3
```

### Explanation

`L = 0`, so there is no call log line between `0` and `4`.

1. **Query `212`:**
   - `205`: phone `12-1212` matches at `[1, 4]` (`"2-12"`) and `[4, 6]` (`"212"`). Always pick the leftmost occurrence: `[1, 4]`.

2. **Query `726`:**
   - `201` (`"Sam"`) and `205` (`"sam"`) both have `NAME 0 2`. Neither is in the call log, and their names tie case-insensitively, so ascending `id` puts `201` before `205`.

3. **Query `66`:**
   - `203` (`"anna"` -> `2662`) matches at `[1, 2]` (`"nn"`).
   - `204` (`"Team #2 (Ops)"` -> `8326677`) matches at `[3, 9]` (`"m #2 (O"`), skipping the space, `#`, `2`, space, and `(`.
   - Alphabetical order puts `"anna"` before `"Team #2 (Ops)"`.

4. **Query `62`:**
   - `203` (`"anna"` -> `2662`) matches at `[2, 3]` (`"na"`).
   - `204` does **not** match: the `2` inside `Team #2 (Ops)` is ignored during name matching, and its phone number is `333-4444`.

---

## Common Pitfalls

- Returning indices into the **filtered** digit/letter string instead of the **original** `phone` or `name` string.
- Using **exclusive** end indices (`[start, end)`) instead of **inclusive** end indices (`[start, end]`).
- Including leading or trailing ignored characters (spaces, `(`, `+`, `.`) in `[start, end]`.
- Overwriting a contact's earliest call log index when it appears again later in the log.
- Giving `BOTH` higher ranking priority than `NUM`.
- Listing a contact twice when it matches both number and name.
- Treating `name` matching as case-sensitive during the alphabetical tie-breaker.
- Reading an empty line after `L = 0` when the call log line is omitted.
