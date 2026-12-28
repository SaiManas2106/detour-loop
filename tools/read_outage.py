"""Read one English outage notice from standard input with a standalone model."""
import argparse
import json
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import lift_classifier as fit
import local_reader as local
import outage_reader as role
from outage_tokens import EXPANDED


def read(text, method):
    if not text.strip() or len(text) > 16000:
        raise ValueError("Provide one nonempty notice up to 16,000 characters.")
    started = time.monotonic()
    evidence = {}
    for code, (start, end), _ in fit.events(text, EXPANDED):
        evidence.setdefault(code, []).append([start, end])
    if method == "llama":
        local.identity()
        result = role.infer(text, EXPANDED)
        detail = result["votes"]
        failed = result["failure"]
    elif method == "linear":
        saved = json.loads(fit.WEIGHTS.read_bytes())
        if saved["threshold"] != fit.THRESHOLD:
            raise ValueError("Check fitted classifier version.")
        result = fit.predict(text, saved["weights"], EXPANDED)
        detail = result["scores"]
        failed = False
    else:
        raise ValueError("Unknown method")
    return dict(method=method, recommended_ids=result["model"], failed=failed,
                candidates=detail, source_spans=evidence,
                offsets="Unicode code points, zero based, end exclusive",
                elapsed_ms=round((time.monotonic() - started) * 1000),
                review="Check the original notice. No output confirms a working lift or an accessible route.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", choices=["linear", "llama"], required=True)
    args = parser.parse_args()
    try:
        text = sys.stdin.buffer.read(64004).decode("utf-8-sig")
        report = read(text, args.model)
    except (ValueError, local.LocalError) as error:
        parser.exit(2, f"{error}\n")
    print(json.dumps(report, indent=2))
    if report["failed"]:
        raise SystemExit(1)
