"""Read one outage notice from standard input with a standalone model."""
import argparse
import json
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import map_reader
import bulletin_reader
import transit_reader
import layout_reader
import group_reader
import structured_reader
import mention_model
import mention_llama
from outage_mentions import mentions
import lift_classifier as fit
import local_reader as local
import outage_reader as role
from outage_tokens import EXPANDED


def read(text, method):
    if not text.strip() or len(text) > 16000:
        raise ValueError("Provide one nonempty notice up to 16,000 characters.")
    started = time.monotonic()
    evidence = {}
    extractors = {"map": map_reader.contextualize, "bulletin": bulletin_reader.contextualize, "transit": transit_reader.contextualize, "layout": layout_reader.contextualize,
                  "structured": structured_reader.contextualize, "groups": group_reader.contextualize,
                  "mention-llama": mentions, "mention-linear": mentions}
    if method in extractors:
        groups = list(extractors[method](text))
        for m in groups:
            for code, start, end in m.codes:
                evidence.setdefault(code, []).append([start, end])
    else:
        for code, (start, end), _ in fit.events(text, EXPANDED):
            evidence.setdefault(code, []).append([start, end])
    if method in ("map", "bulletin", "transit", "layout", "groups"):
        reader = {"map": map_reader, "bulletin": bulletin_reader, "transit": transit_reader,
                  "layout": layout_reader, "groups": group_reader}[method]
        result = reader.predict(text, reader.load())
        detail, failed = result["scores"], False
    elif method == "structured":
        result = structured_reader.predict(text, structured_reader.load())
        detail, failed = result["scores"], False
    elif method == "mention-linear":
        result = mention_model.predict(text, mention_model.load())
        detail, failed = result["scores"], False
    elif method == "mention-llama":
        local.identity()
        result = mention_llama.infer(text)
        detail, failed = {}, result["failure"]
        for m, vote in zip(groups, result["votes"], strict=True):
            for code, _, _ in m.codes:
                detail.setdefault(code, []).append(vote)
    elif method == "llama":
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
    report = dict(method=method, recommended_ids=result["model"], failed=failed,
                candidates=detail, source_spans=evidence,
                offsets="Unicode code points, zero based, end exclusive",
                elapsed_ms=round((time.monotonic() - started) * 1000),
                review="Check the original notice. No output confirms a working lift or an accessible route.")
    if method in ("map", "bulletin", "transit", "layout", "groups"):
        report["source_forms"] = {key: text[a:b] for key, (a, b) in result["evidence"].items()}
        report["range_warning"] = "Read grouped labels in context. No individual members inferred."
    if method == "map":
        report["mention_groups"] = [dict(ids=[k for k, _, _ in m.codes], spans=[[a, b] for _, a, b in m.codes])
                                    for m in groups]
    if method in ("map", "bulletin"):
        report["conflicts"] = result["conflicts"]
        if result["conflicts"]:
            report["review"] = ("Hold for review. The same ID appears in an affected field and a recommendation. "
                                "Check both source positions. Do not rely on this as travel guidance.")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", choices=["linear", "llama", "mention-linear", "mention-llama", "structured", "groups", "layout", "transit", "bulletin", "map"], required=True)
    args = parser.parse_args()
    try:
        text = sys.stdin.buffer.read(64004).decode("utf-8-sig")
        report = read(text, args.model)
    except (ValueError, local.LocalError) as error:
        parser.exit(2, f"{error}\n")
    print(json.dumps(report, indent=2))
    if report["failed"]:
        raise SystemExit(1)
