"""Build the stand-alone GitHub Pages exercise from the frozen public fields."""
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from tools.volunteer import ITEMS


def build():
    original=json.loads((ROOT/'data/real-whole.json').read_bytes())
    rows=[]
    for index,key,options in ITEMS:
        notice=original[index]
        if notice['id']!=key:
            raise ValueError('The DL1 ordering has changed')
        rows.append(dict(text=notice['text'], choices=options))
    shell=(ROOT/'web/volunteer.html').read_text(encoding="utf-8")
    if shell.count('__EXAMPLES__')!=1:
        raise ValueError('Missing placeholder')
    packet=json.dumps(rows,ensure_ascii=True,separators=(',',':')).replace('<',r'\u003c')
    target=ROOT/'artifacts'/'volunteer'
    target.mkdir(exist_ok=True,parents=True)
    (target/'index.html').write_text(shell.replace('__EXAMPLES__',packet),encoding='utf-8',newline='\n')
    (target/'.nojekyll').write_bytes(b'')
    print('Built the six-notice volunteer page with no reference answers.')


if __name__=='__main__':
    build()
