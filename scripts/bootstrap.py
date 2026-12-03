"""Import the verified production template once; never overwrite it."""
from pathlib import Path
from urllib.request import urlopen
import hashlib
ROOT = Path(__file__).resolve().parents[1]
BASE = "https://tw-daily-research.vercel.app/reports/"
DATE = "2026-12-01"
EXPECTED = "2106c371626072de5e50c9f4d0655b3ca5cc346f"
def main():
    target = ROOT / "templates" / "2026-12-01.html"
    data = target.read_bytes() if target.exists() else urlopen(BASE + DATE + ".html", timeout=30).read()
    if hashlib.sha1(data).hexdigest() != EXPECTED:
        raise SystemExit("Template SHA1 mismatch; refusing to publish.")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)
    history = ROOT / "public" / "reports" / (DATE + ".html")
    history.parent.mkdir(parents=True, exist_ok=True)
    if history.exists() and history.read_bytes() != data:
        raise SystemExit("Historical report changed.")
    history.write_bytes(data)
    print("Verified immutable original template:", EXPECTED)
if __name__ == "__main__":
    main()
