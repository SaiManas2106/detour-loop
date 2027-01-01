"""Fetch the optional public CPU reranker into a local model directory. No model code is downloaded."""
import argparse
from hashlib import sha256
from pathlib import Path
import sys
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from passage_judge import MODEL, REVISION, FILES


def install(directory):
    folder = Path(directory) / "judge"
    folder.mkdir(parents=True, exist_ok=True)
    for name, (size, digest) in FILES.items():
        dest = folder / name
        if not dest.exists():
            url = f"https://huggingface.co/{MODEL}/resolve/{REVISION}/{name}"
            with urllib.request.urlopen(url, timeout=180) as r:
                if r.status != 200 or not r.geturl().startswith("https://"):
                    raise ValueError("Check download")
                raw = r.read(size+1)
            if len(raw) != size or sha256(raw).hexdigest() != digest:
                raise ValueError("Unexpected download")
            with dest.open("xb") as out:
                out.write(raw)
            del raw
        if dest.stat().st_size != size or sha256(dest.read_bytes()).hexdigest() != digest:
            raise ValueError("Invalid local file")
        print(name, "verified", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--models", type=Path, default=ROOT / "artifacts" / "semantic-models")
    install(parser.parse_args().models)
