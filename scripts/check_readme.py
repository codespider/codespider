"""Offline checks for the profile README and local Markdown references.

Run from the repository root: `just check` (or `python3 -I scripts/check_readme.py`).
"""
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote

root = Path.cwd().resolve()
errors = []

readme = root / "README.md"
if not readme.is_file():
    errors.append("README.md: missing")
elif not readme.read_text(encoding="utf-8", errors="replace").strip():
    errors.append("README.md: empty")

def slugs(text):
    seen, out = {}, set()
    for line in text.splitlines():
        m = re.match(r"^ {0,3}#{1,6}\s+(.*?)\s*#*\s*$", line)
        if not m:
            continue
        s = re.sub(r"[^\w\- ]", "", m.group(1).lower()).replace(" ", "-")
        n = seen.get(s, 0)
        seen[s] = n + 1
        out.add(s if n == 0 else f"{s}-{n}")
    return out

tracked = subprocess.run(
    ["git", "ls-files", "-z", "--", "*.md"],
    capture_output=True, check=True,
).stdout.decode().split("\0")
for name in filter(None, tracked):
    path = root / name
    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        errors.append(f"{name}: not valid UTF-8")
        continue
    fences = [l for l in text.splitlines() if re.match(r"^ {0,3}(```|~~~)", l)]
    if len(fences) % 2:
        errors.append(f"{name}: unbalanced code fence")
    prose = re.sub(r"(?ms)^ {0,3}(```|~~~).*?^ {0,3}\1", "", text)
    prose = re.sub(r"`[^`\n]*`", "", prose)
    targets = re.findall(r"\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)", prose)
    targets += re.findall(r"(?m)^ {0,3}\[[^\]]+\]:\s*<?(\S+?)>?(?:\s|$)", prose)
    targets += re.findall(r"""(?i)\b(?:src|href)\s*=\s*["']([^"']+)["']""", prose)
    anchors = slugs(text)
    for target in targets:
        if re.match(r"(?i)^([a-z][a-z0-9+.-]*:|//)", target):
            continue  # external or other scheme: not checked offline
        ref, _, frag = target.partition("#")
        ref = unquote(ref.split("?", 1)[0])
        if not ref:
            if frag and frag.lower() not in anchors:
                errors.append(f"{name}: missing anchor #{frag}")
            continue
        base = root if ref.startswith("/") else path.parent
        resolved = (base / ref.lstrip("/")).resolve()
        if root not in resolved.parents and resolved != root:
            errors.append(f"{name}: reference outside repository: {target}")
        elif not resolved.exists():
            errors.append(f"{name}: missing local file: {target}")

for e in errors:
    print(f"::error title=Profile README::{e}")
print(f"Checked {len(list(filter(None, tracked)))} Markdown file(s); {len(errors)} problem(s).")
sys.exit(1 if errors else 0)
