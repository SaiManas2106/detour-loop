"""Opt-in public model download. Run once before offline verification, never from the desk."""
from pathlib import Path
import sys
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from semantic_models import MODELS, checked_file

TARGET = ROOT / "artifacts" / "semantic-models"


def install():
    for key, (model, revision, files) in MODELS.items():
        folder = TARGET / key
        folder.mkdir(parents=True, exist_ok=True)
        for name, (size, _) in files.items():
            dest = folder / Path(name).name
            if not dest.exists():
                url = f"https://huggingface.co/{model}/resolve/{revision}/{name}"
                with urllib.request.urlopen(url, timeout=120) as response:
                    if response.status != 200 or not response.geturl().startswith("https://"):
                        raise ValueError("Check the model download")
                    raw = checked_file(response.read(size+1), key, name)
                with dest.open("xb") as out:
                    out.write(raw)
            checked_file(dest.read_bytes(), key, name)
            print(key, dest.name, "verified")


if __name__ == "__main__":
    install()
