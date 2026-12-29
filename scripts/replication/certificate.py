"""Stop once both invariant singles have been contradicted. No other templates."""

from __future__ import annotations

import json
import sys

ORDER = ("000", "111", "001", "110", "010", "011", "100", "101")


def next_step(seen):
    possible = [
        slot
        for j, slot in enumerate(("x", "y"))
        if all(all(bit == int(cell[j]) for bit in bits) for cell, bits in seen.items())
    ]
    if not possible:
        return "unknown", None
    if len(seen) == 8:
        return possible[0], None
    return "unknown", next(s for s in ORDER if s not in seen)


def serve():
    for line in sys.stdin:
        item = json.loads(line)
        if item["type"] == "start":
            seen = {}
        elif item["action"] != "agreement":
            seen[item["action"]] = item["value"]
        guess, choice = next_step(seen)
        agreement = {}
        if guess != "unknown":
            if item.get("action") != "agreement":
                choice = "agreement"
            else:
                agreement = item["value"] or {}
        print(
            json.dumps(
                dict(
                    id=item["id"],
                    relation=guess,
                    next=choice,
                    desk=agreement.get(guess),
                )
            ),
            flush=True,
        )


if __name__ == "__main__":
    serve()
