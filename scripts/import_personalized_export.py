"""Import the owner's downloaded calendar into the published site.

Only the JSON in #gift-data is read; the downloaded HTML is never executed.
Embedded media is written as static assets so the public page loads efficiently.
"""

import base64
import hashlib
import json
import re
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets" / "personalized"
SCRIPT = re.compile(r'(<script id="gift-data" type="application/json">)(.*?)(</script>)', re.S)
EXTENSIONS = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
    "image/gif": ".gif",
    "video/mp4": ".mp4",
    "application/pdf": ".pdf",
}


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("Usage: import_personalized_export.py <downloaded.html>")

    source = Path(sys.argv[1]).read_text(encoding="utf-8-sig")
    match = SCRIPT.search(source)
    if not match:
        raise SystemExit("No gift-data found in downloaded calendar")
    original_state = json.loads(match.group(2))
    state = original_state
    if not isinstance(state.get("days"), list) or len(state["days"]) != 25:
        raise SystemExit("Expected exactly 25 days")

    ASSETS.mkdir(parents=True, exist_ok=True)
    written = {}

    def externalize(value):
        if isinstance(value, dict):
            return {key: externalize(item) for key, item in value.items()}
        if isinstance(value, list):
            return [externalize(item) for item in value]
        if not isinstance(value, str) or not value.startswith("data:"):
            return value
        header, sep, payload = value.partition(",")
        if not sep or ";base64" not in header:
            raise ValueError("Unsupported embedded media")
        mime = header[5:].split(";", 1)[0].lower()
        extension = EXTENSIONS.get(mime)
        if not extension:
            raise ValueError(f"Unsupported media type: {mime}")
        raw = base64.b64decode(payload, validate=True)
        digest = hashlib.sha256(raw).hexdigest()
        # Reuse the recently updated day-11 printout when it is identical.
        if mime == "application/pdf" and raw == (ROOT / "assets/print/tiras-dia-11-a4.pdf").read_bytes():
            return "assets/print/tiras-dia-11-a4.pdf"
        filename = f"{digest[:20]}{extension}"
        path = ASSETS / filename
        if not path.exists():
            path.write_bytes(raw)
        written[filename] = (mime, len(raw))
        return f"assets/personalized/{filename}"

    state = externalize(state)
    page_path = ROOT / "index.html"
    page = page_path.read_text(encoding="utf-8")
    serialized = json.dumps(state, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    page, count = SCRIPT.subn(lambda m: m.group(1) + serialized + m.group(3), page, count=1)
    if count != 1:
        raise SystemExit("Published gift-data slot not found")
    page = page.replace(
        "if(saved&&Array.isArray(saved.days)&&saved.days.length===25)state=saved;",
        "if(saved&&Array.isArray(saved.days)&&saved.days.length===25&&(authorMode||!embedded))state=saved;",
        1,
    )
    published_state = json.loads(SCRIPT.search(page).group(2))

    def matches(original, published):
        if isinstance(original, dict):
            return isinstance(published, dict) and original.keys() == published.keys() and all(
                matches(original[key], published[key]) for key in original
            )
        if isinstance(original, list):
            return isinstance(published, list) and len(original) == len(published) and all(
                matches(a, b) for a, b in zip(original, published)
            )
        if isinstance(original, str) and original.startswith("data:"):
            raw = base64.b64decode(original.partition(",")[2], validate=True)
            return isinstance(published, str) and (ROOT / published).read_bytes() == raw
        return original == published

    if not matches(original_state, published_state):
        raise SystemExit("Published data did not match the downloaded calendar")
    page_path.write_text(page, encoding="utf-8")

    total_bytes = sum(size for _, size in written.values())
    print(f"Imported 25 days, {len(written)} unique media files, {total_bytes} media bytes")
    print(f"Day 1 title: {state['days'][0]['title']}")
    print(f"Day 2 collage photos: {len(state['days'][1].get('collageImages', []))}")
    print(f"Day 11 PDF: {state['days'][10].get('printPdf', '<missing>')}")


if __name__ == "__main__":
    main()
