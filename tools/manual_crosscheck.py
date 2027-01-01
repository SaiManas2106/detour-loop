"""Manual cross-check for an unresolved question. Show the original decision and one reading priority."""
import argparse
import json
import re
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from aligned_evidence import Alignment
from complete_answer import decide, read_all
from context_guard import TIME, times, normal
from reading_order import inspect, crosscheck
from tools.alignment_review import STATIONS, check_station_file, cpu, private, recorded


def time_checks(q, lines):
    """Explain clock scope independently from ranking. No inference of actual availability."""
    requested = times(q)
    if len(requested) != 1:
        return {}
    point, = requested
    notes = {}
    for key, text in lines.items():
        s = normal(text)
        refs = list(TIME.finditer(s))
        values = times(text)
        if len(values) != len(refs) or not refs:
            continue
        lead = s[:refs[0].start()].rstrip()
        if len(values) == 1:
            edge, = values
            if re.search(r"\b(?:until|till|before|ends at)$", lead) and edge and point >= edge:
                notes[key] = "Check the cutoff. The requested time is at or past the stated end on the same day."
            elif re.search(r"\b(?:from|after|starts at)$", lead) and point <= edge:
                notes[key] = "Check the start. The requested time is at or before it on the same day."
            continue
        if len(values) != 2 or values[0] == values[1]:
            continue
        link = s[refs[0].end():refs[1].start()]
        if not (re.search(r"\b(?:until|till|to|through)\b", link)
                or re.search(r"\bbetween$", lead) and re.search(r"\band\b", link)):
            continue
        a, b = values
        if point in values:
            notes[key] = "Check whether the time boundary is inclusive."
        elif (a < point < b if a < b else point > a or point < b):
            notes[key] = "The stated interval includes this time. Check which service or restriction it describes."
        else:
            notes[key] = "The stated interval misses this time. Check the applicable rule."
    return notes


def review(q, lines, signals, labels, alignment, emit=print, *, include_weak=False):
    _, original = decide(q, lines, signals, labels)
    previous, priority = inspect(q, lines, signals, alignment)
    if original.line is not None:
        emit("Existing proposal / "+original.line)
    if original.line is None and not priority.strong and not include_weak:
        emit("Original decision remains / "+original.status)
        emit("No passage cleared the reading threshold. Review the draft independently.")
        return original, previous, None
    notes = time_checks(q, lines)
    if original.line is None and priority.line in notes:
        emit("Original decision remains / "+original.status)
        emit("Verify times before comparing these passages. No source was accepted.")
        for k, note in sorted(notes.items()):
            emit(k+" / "+note)
    else:
        crosscheck(original, priority, emit)
    return original, previous, priority


def example(part, emit=print, *, include_weak=False):
    check_station_file()
    q, lines, signals, labels, lead = recorded(part)
    alignment = dict(zip(lines, json.loads(STATIONS.read_bytes())[part], strict=True))
    emit("Fictional practice / recorded shortlist / no automatic approval")
    if lead:
        emit("Previous question for context / "+lead)
    emit("Question / "+q)
    original, _, priority = review(q, lines, signals, labels, alignment, emit, include_weak=include_weak)
    if priority is None:
        return
    k = original.line if original.line is not None else priority.line
    notes = time_checks(q, lines)
    for line in (sorted(notes) if original.line is None and k in notes else [k]):
        emit("Unverified text / "+line+" / "+lines[line])
    emit("Confirm the subject and conditions against the entire draft before using it.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--example", choices=[f"W{n:02}.{i}" for n in range(1,21) for i in (1,2)])
    source.add_argument("--stdin", action="store_true", help="JSON with question and current lines")
    parser.add_argument("--models", type=Path)
    parser.add_argument("--include-weak", action="store_true", help="Research only. Also show a low-score passage")
    args = parser.parse_args()
    if args.stdin:
        if not args.models:
            parser.error("Use --stdin with --models")
        q, lines, _ = private(sys.stdin)
        if len(lines) < 2:
            parser.error("At least two passages required")
        labels = read_all(q, lines)
        signals = cpu.Cpu(args.models)(q, lines)
        vectors = Alignment(args.models).read(q, list(lines.values()))
        review(q, lines, signals, labels, dict(zip(lines, vectors, strict=True)), include_weak=args.include_weak)
    elif args.models:
        parser.error("Do not provide models for recorded examples")
    else:
        example(args.example, include_weak=args.include_weak)


if __name__ == "__main__":
    main()
