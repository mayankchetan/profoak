"""Folded-stack interchange format: 'root;...;leaf COUNT' per line."""

FoldedProfile = dict[tuple[str, ...], int]


def parse_folded(text: str) -> FoldedProfile:
    profile: FoldedProfile = {}
    for lineno, line in enumerate(text.splitlines(), 1):
        line = line.strip()
        if not line:
            continue
        stack_part, sep, count_part = line.rpartition(" ")
        if not sep or not count_part.isdigit() or not stack_part:
            raise ValueError(f"malformed folded line {lineno}: {line!r}")
        stack = tuple(stack_part.split(";"))
        profile[stack] = profile.get(stack, 0) + int(count_part)
    return profile


def write_folded(profile: FoldedProfile) -> str:
    lines = [f"{';'.join(stack)} {count}" for stack, count in sorted(profile.items())]
    return "\n".join(lines) + ("\n" if lines else "")


def total_samples(profile: FoldedProfile) -> int:
    return sum(profile.values())
