"""Exploratory external policies. Standalone program for the same JSONL interface."""

import json
import sys

# The first unrestricted four-cell and endpoint-constrained five-cell designs
# with maximal coverage, chosen on ideal signatures before panel scoring.
PANELS = {
    "free_four": ("000", "011", "101", "110"),
    "endpoint_five": ("000", "111", "011", "101", "110"),
    "one_outlier": ("000", "111", "001", "010", "011", "100", "101", "110"),
}


def relation(observed, robust):
    if not observed:
        return "unknown"
    minority = sum(min(sum(v), len(v) - sum(v)) for v in observed.values())
    if minority > int(robust):
        return "intermittent"
    choices = None
    for cell, values in observed.items():
        x, y, e = map(int, cell)
        models = {
            "x": x,
            "y": y,
            "joint": x * y,
            "either": x | y,
            "context": e,
            "x_context": x * e,
            "y_context": y * e,
            "clear": 0,
            "persistent": 1,
        }
        allowed = {k for k, v in models.items() if v == int(sum(values) >= 3)}
        choices = allowed if choices is None else choices & allowed
    if not choices:
        return "other"
    return next(iter(choices)) if len(choices) == 1 else "unknown"


def serve(name):
    for line in sys.stdin:
        item = json.loads(line)
        if item["type"] == "start":
            seen = {}
            agreement = {}
        elif item["action"] == "agreement":
            agreement = item["value"] or {}
        else:
            seen[item["action"]] = item["value"]
        guess = relation(seen, name == "one_outlier")
        choice = next((k for k in PANELS[name] if k not in seen), "agreement")
        final = item.get("action") == "agreement"
        print(
            json.dumps(
                {
                    "id": item["id"],
                    "relation": guess,
                    "desk": agreement.get(guess),
                    "next": None if final else choice,
                },
                separators=(",", ":"),
            ),
            flush=True,
        )


if __name__ == "__main__":
    serve(sys.argv[1])
