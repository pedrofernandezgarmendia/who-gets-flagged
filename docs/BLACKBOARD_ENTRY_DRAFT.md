# Blackboard text entry: draft (copy, fill the ⟨…⟩ fields, paste)

Do not paste the commit SHA into any file inside the commit it identifies. Fill it in only in Blackboard.

---

**Team:** Mercy (Kamyl Mamri, Giel Grouwels, Pedro Fernandez, Rogelio Garza)
**Project:** Who Gets Flagged? A Machine Learning Fairness Audit Inspired by *Mercy*
**PDF:** Mercy_Capstone_Final_Package.pdf (attached)

**Repository URL:** ⟨https://github.com/OWNER/REPO⟩ (⟨private: instructor account added / public⟩)
**Final tag:** `v1.0-final` → commit ⟨40-character SHA from `git rev-parse v1.0-final^{commit}`⟩

**Demo (local; no hosted link):**
1. `git clone ⟨URL⟩ && cd ⟨REPO⟩ && git checkout v1.0-final`
2. `python -m venv .venv`, then activate it: `.\.venv\Scripts\Activate.ps1` on Windows or `source .venv/bin/activate` on macOS/Linux.
3. `python -m pip install -r requirements.txt`
4. `python -m audit.run_audit`. This downloads and checksum-verifies the public ProPublica file and regenerates all three analyses (pre-registered, Amendment 1 and the temporal check), every table and figure, and the demo, in about 1.5 minutes.
5. `python -m audit.selftest`. Expect four "OK" lines.
6. Open `outputs/audit_view.html` in any browser. It works offline. The committed copy can also be opened without running Python.

**Special access / setup notes:**
- Python 3.11 is required.
- Internet access is needed once, to download the data from GitHub (ProPublica's compas-analysis, commit bafff5d).
- Raw row-level data is intentionally **not** in the repository. The upstream source has no stated license and contains personal identifiers. The download command retrieves it.

---

## Commands to create and verify the final reference (run by the team)

```powershell
git remote add origin <REPOSITORY_URL>
git push -u origin main
git tag -a v1.0-final -m "Final System & Evidence Package"
git push origin v1.0-final
git rev-parse "v1.0-final^{commit}"
git ls-remote origin "refs/tags/v1.0-final^{}"
```

**Check:** the SHA printed by `git rev-parse` and the one printed by `git ls-remote` must be identical. Paste that value into Blackboard.

If you change anything after tagging, run `git tag -d v1.0-final`, push the deletion with `git push origin :refs/tags/v1.0-final`, re-tag and re-check. Moving a tag after submission is not allowed.

The local candidate tag created during the AI session, `v1.0-candidate`, is for reference only. Create `v1.0-final` yourselves after items 1–5 of `TEAM_TODO.md` are done.
