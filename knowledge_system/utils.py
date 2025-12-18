import re
from typing import Iterable

def normalize_tags(tags: Iterable[str]) -> list[str]:
    cleaned: list[str] = []
    for t in tags:
        t = (t or "").strip().lower()
        if not t:
            continue
        t = re.sub(r"\s+", "-", t)
        cleaned.append(t)
    seen = set()
    out: list[str] = []
    for t in cleaned:
        if t not in seen:
            seen.add(t)
            out.append(t)
    return out
