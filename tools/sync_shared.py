#!/usr/bin/env python3
"""Copy shared/ files into every skill, so each skill folder works on its own when uploaded.

Run after editing anything in shared/:  python tools/sync_shared.py
`--check` exits 1 if any copy is out of date (used by the tests).
"""
import filecmp
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COPIES = {
    "shared/grad.py": "scripts/grad.py",
    "shared/cliches.json": "scripts/cliches.json",
    "shared/drive.md": "references/drive.md",
}


def main() -> int:
    check = "--check" in sys.argv
    stale = []
    for skill in sorted((ROOT / "skills").iterdir()):
        if not (skill / "SKILL.md").exists():
            continue
        for src, rel in COPIES.items():
            dst = skill / rel
            if dst.exists() and filecmp.cmp(ROOT / src, dst, shallow=False):
                continue
            stale.append(str(dst.relative_to(ROOT)))
            if not check:
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(ROOT / src, dst)
    if check and stale:
        print("out of date (run python tools/sync_shared.py):\n  " + "\n  ".join(stale))
        return 1
    print("updated:\n  " + "\n  ".join(stale) if stale else "all skills up to date")
    return 0


if __name__ == "__main__":
    sys.exit(main())
