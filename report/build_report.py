"""Render report/report.md to a single PDF.

    python report/build_report.py                      # -> Mercy_Capstone_Final_Package.pdf (team name "Mercy")
    python report/build_report.py --team "OtherName"   # -> OtherName_Capstone_Final_Package.pdf

Requires markdown-it-py and a Chromium-based browser (Microsoft Edge or Google Chrome) for
headless print-to-PDF. Pass --browser PATH if it is not found automatically. With --team, the
"[TEAM NAME — TO CONFIRM]" placeholder in the report is replaced as well.
"""
from __future__ import annotations

import argparse
import base64
import re
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

from markdown_it import MarkdownIt

HERE = Path(__file__).resolve().parent
CANDIDATES = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
]

CSS = """
@page { size: Letter; margin: 16mm 15mm 16mm 15mm; }
body { font-family: "Segoe UI", system-ui, -apple-system, Roboto, Arial, sans-serif; font-size: 10.2pt;
       line-height: 1.42; color: #191919; }
h1 { font-size: 19pt; margin: 0 0 4pt; color: #14213d; line-height: 1.2; }
h2 { font-size: 13.2pt; color: #14213d; border-bottom: 1.5px solid #c9d1de; padding-bottom: 2pt;
     margin: 16pt 0 6pt; break-after: avoid; }
h3 { font-size: 11pt; margin: 11pt 0 4pt; break-after: avoid; }
p { margin: 4pt 0 6pt; }
blockquote { margin: 8pt 0; padding: 7pt 10pt; background: #f2f5fa; border-left: 4px solid #14213d; }
blockquote p { margin: 2pt 0; }
table { border-collapse: collapse; width: 100%; margin: 6pt 0 8pt; font-size: 9pt; break-inside: avoid; }
th, td { border: 1px solid #d6dbe3; padding: 3pt 5pt; vertical-align: top; text-align: left; }
th { background: #eef1f6; }
img { max-width: 100%; display: block; margin: 6pt auto; break-inside: avoid; }
p:has(> img) { break-inside: avoid; }
code { font-family: Consolas, Menlo, monospace; font-size: 8.8pt; background: #f3f3f3; padding: 0 2px; }
a { color: #1a55a8; }
ol, ul { margin: 3pt 0 6pt 16pt; padding-left: 6pt; }
li { margin: 1.5pt 0; }
"""


def embed_images(html: str, base: Path) -> str:
    def repl(m):
        src = m.group(1)
        if src.startswith(("http", "data:")):
            return m.group(0)
        data = base64.b64encode((base / src).resolve().read_bytes()).decode()
        return f'src="data:image/png;base64,{data}"'

    return re.sub(r'src="([^"]+)"', repl, html)


def find_browser(explicit: str | None) -> str:
    for c in ([explicit] if explicit else []) + CANDIDATES + [shutil.which("msedge") or "", shutil.which("chrome") or "",
                                                               shutil.which("google-chrome") or "", shutil.which("chromium") or ""]:
        if c and Path(c).exists():
            return c
    raise SystemExit("No Edge/Chrome found. Install one or pass --browser PATH. The HTML is in report/_build/report.html.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--team", default="Mercy", help="Team name (used in the filename and title block)")
    ap.add_argument("--browser")
    a = ap.parse_args()
    md_text = (HERE / "report.md").read_text(encoding="utf-8")
    if a.team:
        md_text = md_text.replace("**Team Mercy:**", f"**Team {a.team}:**")
    md = MarkdownIt("commonmark", {"html": False, "linkify": False}).enable("table")
    body = embed_images(md.render(md_text), HERE)
    title = "Who Gets Flagged? A Machine Learning Fairness Audit Inspired by Mercy"
    html = f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>{title}</title><style>{CSS}</style></head><body>{body}</body></html>'
    build = HERE / "_build"
    build.mkdir(exist_ok=True)
    src = build / "report.html"
    src.write_text(html, encoding="utf-8")
    safe = re.sub(r"[^A-Za-z0-9_-]+", "", a.team) if a.team else None
    out = HERE / (f"{safe}_Capstone_Final_Package.pdf" if safe else "DRAFT-TeamName_Capstone_Final_Package.pdf")
    browser = find_browser(a.browser)
    if out.exists():
        out.unlink()
    profile = tempfile.mkdtemp(prefix="report-browser-")  # throwaway profile, outside the repo
    subprocess.run([browser, "--headless", "--disable-gpu", "--no-pdf-header-footer",
                    f"--user-data-dir={profile}", f"--print-to-pdf={out}", src.as_uri()],
                   timeout=180, capture_output=True)
    for _ in range(60):  # some launchers return before the PDF is flushed
        if out.exists() and out.stat().st_size > 0:
            break
        time.sleep(1)
    shutil.rmtree(profile, ignore_errors=True)
    if not out.exists():
        raise SystemExit(f"Browser did not write the PDF. Open {src} and print it to PDF manually.")
    print(f"PDF -> {out}")


if __name__ == "__main__":
    main()
