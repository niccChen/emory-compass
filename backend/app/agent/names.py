# THIS CODE IS OUR OWN WORK, IT WAS WRITTEN WITHOUT CONSULTING
# A TUTOR OR CODE WRITTEN BY OTHER STUDENTS OUTSIDE OF OUR TEAM.
# - Nicole Chen, Alice Li, Peter Chen, David Li, Lucy Li

"""Resolve faculty identities against the catalog, never against model guesses.

Automatic corrections require a close full-name match and an unambiguous margin.
Surname-only lookups can ask for clarification but never silently fuzzy-match.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

from app.models import NameCandidate, NameResolution, OpportunityRecord


WORDS = re.compile(r"[^\W\d_]+", re.UNICODE)
COMMANDS = {"find", "show", "me", "tell", "about", "professor", "professors", "prof", "dr", "faculty",
            "compare", "comparison", "and", "or", "vs", "versus", "please", "research", "emory",
            "look", "up", "for", "the", "of", "to", "with", "similar", "results", "who", "is"}
EXCLUSION = re.compile(r"\b(?:excluding|exclude|except|other than|apart from|besides|not including|not)\b|排除|不要", re.I)


def normalize(text: str) -> str:
    return unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().casefold()


def distance(left: str, right: str) -> int:
    """Optimal string alignment: one missing/extra/replaced/swapped letter is one edit."""
    matrix = [[0] * (len(right) + 1) for _ in range(len(left) + 1)]
    for i in range(len(left) + 1):
        matrix[i][0] = i
    for j in range(len(right) + 1):
        matrix[0][j] = j
    for i in range(1, len(left) + 1):
        for j in range(1, len(right) + 1):
            matrix[i][j] = min(matrix[i - 1][j] + 1, matrix[i][j - 1] + 1,
                               matrix[i - 1][j - 1] + (left[i - 1] != right[j - 1]))
            if i > 1 and j > 1 and left[i - 1] == right[j - 2] and left[i - 2] == right[j - 1]:
                matrix[i][j] = min(matrix[i][j], matrix[i - 2][j - 2] + 1)
    return matrix[-1][-1]


def candidate(record: OpportunityRecord) -> NameCandidate:
    return NameCandidate(record_id=record.id, title=record.title, department=record.department,
                         source_url=record.profile_url or record.source_url)


@dataclass
class Mention:
    start: int
    end: int
    resolution: NameResolution


def resolve_names(query: str, records: list[OpportunityRecord]) -> list[Mention]:
    faculty = [r for r in records if r.record_type == "faculty"]
    aliases: dict[tuple[str, ...], list[OpportunityRecord]] = {}
    pairs: list[tuple[str, str, OpportunityRecord]] = []
    surnames: dict[str, list[OpportunityRecord]] = {}
    for record in faculty:
        title = re.sub(r"\([^)]*\)", " ", record.title)
        parts = tuple(normalize(m.group()) for m in WORDS.finditer(title) if len(m.group()) > 1)
        if len(parts) < 2:
            continue
        for alias in {parts, (parts[0], parts[-1])}:
            aliases.setdefault(alias, []).append(record)
        pairs.append((parts[0], parts[-1], record))
        surnames.setdefault(parts[-1], []).append(record)

    # Keep spans in the original query so correction never rewrites a topic or a
    # second person by doing a global string replacement.
    words = [m for m in WORDS.finditer(query) if len(m.group()) > 1]
    tokens = [normalize(m.group()) for m in words]
    proposed: list[tuple[int, int, str, list[OpportunityRecord]]] = []
    for i in range(len(words)):
        for alias, matches in aliases.items():
            if tuple(tokens[i:i + len(alias)]) == alias:
                proposed.append((i, i + len(alias), "exact" if len(matches) == 1 else "ambiguous", matches))

    occupied: set[int] = set()
    accepted = []
    for start, end, status, matches in sorted(proposed, key=lambda row: (-(row[1] - row[0]), row[0])):
        if not occupied.intersection(range(start, end)):
            accepted.append((start, end, status, matches))
            occupied.update(range(start, end))

    # Full-name typo resolution is deliberately anchored to a near first AND
    # last name. "cell wall" cannot become Emily Wall; "deal with" is not Roger Deal.
    for i in range(len(words) - 1):
        if occupied.intersection({i, i + 1}) or tokens[i] in COMMANDS or tokens[i + 1] in COMMANDS:
            continue
        between = query[words[i].end():words[i + 1].start()]
        if re.search(r"[,;!?\n]|\b(?:and|or|vs)\b", between, re.I):
            continue
        scored = []
        for first, last, record in pairs:
            first_edits, last_edits = distance(tokens[i], first), distance(tokens[i + 1], last)
            max_last = 2 if min(len(tokens[i + 1]), len(last)) >= 7 else 1
            if (first_edits <= 1 and last_edits <= max_last
                    and (first_edits == 0 or last_edits == 0
                         or (min(len(first), len(last)) >= 4 and max(len(first), len(last)) >= 5
                             and min(len(tokens[i]), len(tokens[i + 1])) >= 3))
                    and first_edits + last_edits <= 2):
                score = (first_edits + last_edits) / max(len(first) + len(last), len(tokens[i]) + len(tokens[i + 1]))
                scored.append((score, first_edits + last_edits, record, first_edits == last_edits == 1))
        scored.sort(key=lambda row: (row[0], row[2].id))
        if not scored:
            continue
        best = scored[0][0]
        close = [row for row in scored if row[0] <= best + .06]
        # Two independent single-letter errors in a sufficiently long full name
        # (Jnho Cho -> Jinho Choi) still need a unique catalog candidate.
        confident = len(close) == 1 and (best <= .17 or (scored[0][3] and best <= .23))
        accepted.append((i, i + 2, "corrected" if confident else "ambiguous",
                         [scored[0][2]] if confident else [row[2] for row in close[:5]]))
        occupied.update({i, i + 1})

    meaningful = [token for i, token in enumerate(tokens) if i not in occupied and token not in COMMANDS]
    surname_request = bool(meaningful) and all(token in surnames for token in meaningful)
    for i, token in enumerate(tokens):
        if i in occupied or token not in surnames:
            continue
        explicit_title = i > 0 and tokens[i - 1] in {"professor", "prof", "dr"}
        named_slot = (words[i].group()[0].isupper() and i > 0
                      and tokens[i - 1] in {"find", "show", "compare", "and", "versus", "vs", "about"})
        # Surnames with three letters (Liu/Kim) are allowed when explicitly
        # requested, but a bare common topic word in prose is never a name.
        if not surname_request and not explicit_title and not named_slot:
            continue
        matches = surnames[token]
        accepted.append((i, i + 1, "exact" if len(matches) == 1 else "ambiguous", matches))
        occupied.add(i)

    # Do not silently discard an unknown second person in a clearly named list.
    if accepted:
        for part in re.finditer(r"(?:^|\band\b|\bversus\b|\bvs\b|[,;])\s*(.*?)(?=$|\band\b|\bversus\b|\bvs\b|[,;])", query, re.I):
            group_start = part.start(1)
            group_words = [(i, m) for i, m in enumerate(words) if group_start <= m.start() < part.end(1)]
            name_words = [(i, m) for i, m in group_words if tokens[i] not in COMMANDS]
            if len(name_words) == 2 and not any(i in occupied for i, _ in name_words):
                if all(m.group()[0].isupper() for _, m in name_words):
                    accepted.append((name_words[0][0], name_words[-1][0] + 1, "not_found", []))

    mentions = []
    for index, (start, end, status, matches) in enumerate(sorted(accepted, key=lambda row: row[0])):
        first, last = words[start], words[end - 1]
        resolved = matches[0] if status in {"exact", "corrected"} else None
        mentions.append(Mention(first.start(), last.end(), NameResolution(
            mention_id=f"name-{index}", input_text=query[first.start():last.end()], status=status,
            matched_record_id=resolved.id if resolved else None, matched_name=resolved.title if resolved else None,
            candidates=[candidate(record) for record in matches],
        )))
    return mentions


def corrected_query(query: str, mentions: list[Mention]) -> str:
    for mention in reversed(mentions):
        if mention.resolution.matched_name:
            query = query[:mention.start] + mention.resolution.matched_name + query[mention.end:]
    return query
