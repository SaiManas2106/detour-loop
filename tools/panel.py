"""Private DL1 agreement counts. No survey downloads, participant names or uploads."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

import status_reader
from tools import volunteer
from tools.context_eval import metrics


def digest(obj):
    raw=json.dumps(obj,sort_keys=True,ensure_ascii=True,separators=(",",":"))
    return hashlib.sha256(raw.encode()).hexdigest()


def frozen():
    notices=json.loads((ROOT/"data"/"real-whole.json").read_bytes())
    lock=json.loads((ROOT/"data"/"panel-freeze.json").read_bytes())
    texts=[]
    for i,k,_ in volunteer.ITEMS:
        if notices[i]["id"]!=k:
            raise ValueError("Check DL1 notice order")
        texts.append(notices[i]["text"])
    predictions=[status_reader.predict(t,status_reader.load())["model"] for t in texts]
    if lock!=dict(reader="dd08945",form="DL1",selection=digest(volunteer.ITEMS),
                  text=digest(texts),predictions=digest(predictions)):
        raise ValueError("DL1 inputs or reader changed. Recover the frozen release before comparing.")
    return {k:set(p) for (_,k,_),p in zip(volunteer.ITEMS,predictions,strict=True)}


def counts(lines):
    result=Counter()
    for i,line in enumerate(lines,1):
        try:
            result[volunteer.decode(line.rstrip("\r\n"))]+=1
        except ValueError:
            raise ValueError(f"Invalid volunteer code on line {i}. No partial scores.") from None
    return result


def compare(submissions,*,confirmed=False):
    """The caller must check distinct, eligible external senders before scoring."""
    n=sum(submissions.values())
    result=dict(received=n,distinct_patterns=len(submissions),same_pattern_repeats=n-len(submissions),
                participants=None,agreement=None,readers=None)
    if not confirmed or not n:
        result["status"]="verify participation" if n else "no responses"
        return result
    result.update(participants=n,status="insufficient reviewers")
    if n<2:
        return result
    agreed={}
    uncertain=disputed=definite=0
    for i,(_,k,_) in enumerate(volunteer.ITEMS):
        votes={answers[i] for answers in submissions}
        definite+=sum(copies for answers,copies in submissions.items() if answers[i] is not None)
        if None in votes:
            uncertain+=1
        elif len(votes)>1:
            disputed+=1
        else:
            agreed[k]=next(iter(votes))
    result.update(status="private descriptive pilot",agreement=dict(
        total=len(volunteer.ITEMS),agreed=len(agreed),uncertain=uncertain,disputed=disputed,
        definite_answers=definite,all_answers=len(volunteer.ITEMS)*n))
    if agreed:
        outputs=frozen()
        result["readers"]=dict(legacy=volunteer.reader_counts(agreed),
            standalone=metrics((set(answers),outputs[k]) for k,answers in agreed.items()))
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    source=parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--check",action="store_true",help="Verify form and model without any responses")
    source.add_argument("--file",type=Path,help="Local UTF-8 codes only, one per line")
    source.add_argument("--stdin",action="store_true",help="Read codes without creating a response file")
    parser.add_argument("--verified-external",action="store_true",
        help="One eligible, independently responding adult per line, confirmed by the author")
    args=parser.parse_args()
    try:
        if args.check:
            print("Frozen DL1 readings verified for",len(frozen()),"notices. No responses read.")
            return
        if args.file:
            with args.file.open(encoding="utf-8-sig") as file:
                submissions=counts(file)
        else:
            submissions=counts(sys.stdin)
        result=compare(submissions,confirmed=args.verified_external)
    except (OSError,UnicodeError):
        parser.error("Cannot read the private response input")
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps(result,indent=2))


if __name__=="__main__":
    main()
