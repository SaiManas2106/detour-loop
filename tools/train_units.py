"""Rebuild the unit-role supplement using only fictional instructions and controls."""
import argparse
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))

import copy_reader as reader
from mention_model import prob


def examples():
    for lead in ("승강기 61호기","엘리베이터 04호기","승강기 ７호기"):
        for request in ("를 사용하세요","를 이용해 주세요"," 이용 요망","를 탑승하십시오",
                        "를 사용하여 주시기 바랍니다"):
            yield lead+request,True
        for status in (" 운행 중지"," 점검 중","를 이용하지 마세요"," 사용 금지"," 안내",
                       " 운행 재개"," 수리"," 운행 불가","를 이용해 주세요 (정지 중)"):
            yield lead+status,False
    for lead in ("エレベーター31・32号機","エレベーター０５、０６号機"):
        for request in ("をご利用ください","を使用してください","をお使い下さい"):
            yield lead+request,True
        for status in ("運転停止","の保守点検","使用不可","の案内","を使用しないでください","をご利用ください（休止中）"):
            yield lead+status,False


def rebuild():
    items=[]
    for text,expected in examples():
        m,=reader.groups(text)
        keys=list(reader.terms(m))
        if expected and "request" not in keys:
            raise ValueError("Unrepresented request in training")
        items.append((keys,expected))
    weights={k:0. for k in ("bias","request","veto","works")}
    for _ in range(120):
        grad={k:0. for k in weights}
        for keys,y in items:
            error=y-prob(sum(weights[k] for k in keys))
            for k in keys:
                grad[k]+=error
        for k in weights:
            weights[k]+=0.05*(grad[k]-0.18*weights[k])
    return dict(examples=len(items),threshold=reader.THRESHOLD,
                weights={k:round(v,8) for k,v in weights.items()})


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record",action="store_true")
    args=parser.parse_args()
    saved=rebuild()
    if args.record:
        with reader.WEIGHTS.open("x", encoding="utf-8",newline="\n") as out:
            json.dump(saved,out,indent=2)
            out.write("\n")
    if json.loads(reader.WEIGHTS.read_bytes())!=saved:
        raise ValueError("Unit weights changed")
    print("Reproduced unit model from", saved["examples"], "fictional instructions and controls")
