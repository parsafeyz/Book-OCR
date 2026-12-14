"""Fetch only the five Ketab ONNX weights, pinned and checked."""
import hashlib
import shutil
import urllib.request
from pathlib import Path

REV = "56b6316847cb2594c9be07677fb039246844dbb7"
BASE = Path(__file__).resolve().parent / ".models" / REV
FILES = [
    ('models/v8.onnx', 23339549, '7ed63e8285d0fb311de0803cbcb6275e6320f659362fcd9e37d34ccc599ad3c1'),
    ('book/lines.onnx', 4826590, '6e58ad7b36ebe196f8dfabc26bb5a47e2dde247d8aba0c084149a00ef67af85e'),
    ('book/couplets.onnx', 7651657, 'dde9a28ca81d40702cce02293f76321425727a976eb74cddb74b15693f649139'),
    ('book/english.onnx', 7851242, '4fe33db7096d5f684c4432f857f395c82a6cdfae783bee493aff207ee1e888fb'),
    ('book/layout.onnx', 171722087, '64adb853ad237a360abba97dbebd40e57e6074368c1ad6673b11430e9d0a565d'),

]


def valid(path, size, digest):
    if not path.is_file() or path.stat().st_size != size:
        return False
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest() == digest


def ensure():
    for name, size, digest in FILES:
        path = BASE / name
        if valid(path, size, digest):
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        temp = path.with_suffix(".part")
        url = f"https://huggingface.co/iw4p/ketab-ocr/resolve/{REV}/{name}"
        print(f"Downloading {name} ({size / 1e6:.1f} MB)", flush=True)
        with urllib.request.urlopen(url, timeout=180) as response, temp.open("wb") as stream:
            shutil.copyfileobj(response, stream)
        if not valid(temp, size, digest):
            raise OSError(f"Invalid download: {name}. Run setup again.")
        temp.replace(path)
    return BASE


if __name__ == "__main__":
    print("Verified:", ensure())
