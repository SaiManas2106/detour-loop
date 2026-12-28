"""Bundle the approved-for-preview movie with the read-only replay. Does not publish."""
import base64
from html import escape
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import replay


def alternative():
    source = (ROOT / "docs/walkthrough.md").read_text(encoding="utf-8")
    headings = re.split(r"^## (.+)$", source.partition("## Optional 21-second")[0], flags=re.M)
    blocks = []
    for title, body in zip(headings[1::2], headings[2::2], strict=True):
        description = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", body).strip()
        blocks.append(f"<h3>{escape(title)}</h3><p>{escape(description)}</p>")
    if len(blocks) != 15:
        raise ValueError("Check movie chapters against the text alternative.")
    return "".join(blocks)


def build(movie):
    if movie[4:8] != b"ftyp" or b"moov" not in movie or b"mdat" not in movie:
        raise ValueError("Render the local walkthrough before packaging.")
    data = base64.b64encode(movie).decode("ascii")
    player = f"""
    <video id="film" aria-label="Silent walkthrough with on-screen text" controls
        playsinline preload="metadata" src="data:video/mp4;base64,{data}"></video>
    <details id="transcript"><summary>Read the walkthrough instead</summary>{alternative()}</details>"""
    style = """<style>
    #guide{width:900px;max-width:94vw}
    #film{width:100%;max-height:52vh;aspect-ratio:16/9;display:block;background:#f5f6f4;border-radius:10px}
    #transcript{margin:12px auto;font-size:15px;max-width:78ch}
    #transcript h3{margin:18px 0 2px}
    #transcript summary{color:#065ba7;font-weight:650}
    @media(max-width:500px){#guide{padding:14px}#guide h2{font-size:23px}}
    </style>"""
    html = replay.page().replace("img-src data:;", "img-src data:; media-src data:;")
    if html.count('id="guideHead"') != 1 or 'id="recording"' not in html:
        raise ValueError("Expected the recorded desk and guide.")
    html = html.replace("</head>", style + "</head>")
    html = html.replace('<span aria-hidden="true">?</span> Quick tour',
                        '<span aria-hidden="true">▶</span> 76s tour')
    html = html.replace("share it.</h2>", "share it.</h2>" + player, 1)
    script = """<script>
    document.querySelector('#guide').addEventListener('close',()=>{
        document.querySelector('#film').pause();
    });
    </script>"""
    if html.count('id="film"') != 1 or "media-src data:" not in html:
        raise ValueError("Missing video.")
    return html.replace("</body>", script + "</body>")


if __name__ == "__main__":
    out = ROOT / "artifacts"
    page = build((out / "Detour-Loop.mp4").read_bytes())
    (out / "Detour-Loop-showcase.html").write_text(page, encoding="utf-8", newline="\n")
    print("Local preview only. Open artifacts/Detour-Loop-showcase.html and choose 76s tour.")
