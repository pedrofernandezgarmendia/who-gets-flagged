"""Pre-submission check: lists every open item before the package can be submitted.

    python -m audit.preflight

Checks (exit code 1 if any item is open):
  1. no team placeholders left in the report, AI log, contract sign-off or README;
  2. the final PDF exists, is named <Team>_Capstone_Final_Package.pdf, and is newer than report.md;
  3. the self-tests pass on the committed outputs;
  4. Git: clean working tree, tag v1.0-final on HEAD, and the same tag commit on the remote.
When everything passes it prints the 40-character SHA to paste into Blackboard.
"""
from __future__ import annotations

import re
import subprocess
import sys

from .core import ROOT

PLACEHOLDER = re.compile(r"\[[^\]]*TO (?:CONFIRM|COMPLETE|DECIDE|ADD)|TEAM TO|\[TEAM NAME|⟨")
FILES = ["report/report.md", "AI_USE.md", "docs/EVALUATION_CONTRACT.md", "README.md"]
TAG = "v1.0-final"


def git(*args: str) -> tuple[int, str]:
    r = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)
    return r.returncode, (r.stdout or r.stderr).strip()


def main() -> int:
    open_items: list[str] = []
    for f in FILES:
        for i, line in enumerate((ROOT / f).read_text(encoding="utf-8").splitlines(), 1):
            if PLACEHOLDER.search(line):
                open_items.append(f"{f}:{i}: placeholder: {line.strip()[:110]}")

    pdfs = [p for p in (ROOT / "report").glob("*_Capstone_Final_Package.pdf") if not p.name.startswith("DRAFT")]
    if not pdfs:
        open_items.append("report/: no <Team>_Capstone_Final_Package.pdf (run: python report/build_report.py --team <Team>)")
    elif max(p.stat().st_mtime for p in pdfs) < (ROOT / "report" / "report.md").stat().st_mtime:
        open_items.append("report/: the PDF is older than report.md; rebuild it")

    r = subprocess.run([sys.executable, "-m", "audit.selftest"], cwd=ROOT, capture_output=True, text=True)
    if r.returncode != 0:
        open_items.append("selftest fails: " + (r.stderr.strip().splitlines() or ["?"])[-1][:200])

    code, _ = git("rev-parse", "--is-inside-work-tree")
    sha = None
    if code != 0:
        open_items.append("not a Git repository: copy this folder into the team repository first")
    else:
        _, status = git("status", "--porcelain")
        if status:
            open_items.append(f"Git working tree not clean ({len(status.splitlines())} changed files): commit first")
        code, tag_sha = git("rev-parse", f"{TAG}^{{commit}}")
        _, head = git("rev-parse", "HEAD")
        if code != 0:
            open_items.append(f"tag {TAG} missing: git tag -a {TAG} -m 'Final System & Evidence Package'")
        elif tag_sha != head:
            open_items.append(f"tag {TAG} is not on HEAD")
        else:
            code, remote = git("ls-remote", "origin", f"refs/tags/{TAG}^{{}}")
            if code != 0 or not remote:
                open_items.append(f"tag {TAG} not on the remote: git push origin {TAG}")
            elif remote.split()[0] != tag_sha:
                open_items.append("remote tag points to a different commit")
            else:
                sha = tag_sha

    for item in open_items:
        print("OPEN ", item)
    if open_items:
        print(f"\npreflight: {len(open_items)} open item(s). Not ready to submit.")
        return 1
    print(f"preflight: READY. Paste into Blackboard -> tag {TAG}, commit {sha}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
