"""Fetch the optional topic model once. No account or model code is required."""
import argparse
from pathlib import Path
import sys
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from topic_similarity import MODEL, REVISION, FILES, checked


def install(directory):
    folder = Path(directory) / "dense"
    folder.mkdir(parents=True, exist_ok=True)
    for name, (size, _) in FILES.items():
        dest = folder / Path(name).name
        if not dest.exists():
            url = f"https://huggingface.co/{MODEL}/resolve/{REVISION}/{name}"
            with urllib.request.urlopen(url, timeout=180) as response:
                if response.status != 200 or not response.geturl().startswith("https://"):
                    raise ValueError("Check the model download")
                raw = checked(response.read(size+1), name)
            with dest.open("xb") as out:
                out.write(raw)
        checked(dest.read_bytes(), name)
        print(dest.name, "verified")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--models", type=Path, default=ROOT / "artifacts" / "semantic-models")
    install(parser.parse_args().models)
