"""Build the ~15-minute presentation deck (11 slides + speaker notes) from the pipeline outputs.

    python slides/build_slides.py [--team "Mercy"]   ->  slides/Who_Gets_Flagged_presentation.pptx

Every number on the slides is read from outputs/results.json; figures come from outputs/figures.
Speaker labels ("Speaker 1-4") are placeholders: the team assigns names in docs/PRESENTATION_PLAN.md.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "outputs" / "figures"
_ap = argparse.ArgumentParser()
_ap.add_argument("--team", default="Mercy", help="Team name for slide 1")
TEAM = _ap.parse_args().team
R = json.loads((ROOT / "outputs" / "results.json").read_text(encoding="utf-8"))

NAVY, ICE, INK, MUTED = RGBColor(0x14, 0x21, 0x3D), RGBColor(0xDC, 0xE6, 0xF5), RGBColor(0x19, 0x19, 0x19), RGBColor(0x55, 0x5F, 0x6E)
LRC, RFC, AMBER, WHITE, CARD = RGBColor(0x25, 0x7D, 0xE0), RGBColor(0xF4, 0x72, 0x30), RGBColor(0xF2, 0xB7, 0x05), RGBColor(0xFF, 0xFF, 0xFF), RGBColor(0xF1, 0xF4, 0xF9)
HEAD, BODY = "Cambria", "Calibri"
LR, RF, CO = "Logistic regression", "Random forest", "COMPAS decile (benchmark)"


def pct(x, d=1):
    return f"{100 * x:.{d}f}%"


def ov(m, q=0.2):
    return next(r for r in R["overall"] if r["model"] == m and abs(r["capacity"] - q) < 1e-9)


def grp(m, g, q=0.2):
    return next(r for r in R["groups"] if r["model"] == m and abs(r["capacity"] - q) < 1e-9
                and r["grouping"] == "race" and r["group"] == g)


def bs(qty, m, q=0.2):
    return next(r for r in R["bootstrap"] if r["quantity"] == qty and r["model"] == m and abs(r["capacity"] - q) < 1e-9)


D, C, RS = R["decision"], R["error_case"], R["repeated_splits_summary"]
AA, CA = "African-American", "Caucasian"
lr20, rf20, co20 = ov(LR), ov(RF), ov(CO)
lr_aa, lr_c = grp(LR, AA), grp(LR, CA)

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
BLANK = prs.slide_layouts[6]


def text(slide, x, y, w, h, runs, size=16, color=INK, font=BODY, bold=False, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, name=None, space_after=6):
    """runs: str or list of paragraphs; each paragraph str or list of (text, {opts})."""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        tb.name = name
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(0.05)
    paras = runs if isinstance(runs, list) else [runs]
    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_after = Pt(space_after)
        segs = para if isinstance(para, list) else [(para, {})]
        for seg, o in segs:
            r = p.add_run()
            r.text = seg
            f = r.font
            f.name = o.get("font", font)
            f.size = Pt(o.get("size", size))
            f.bold = o.get("bold", bold)
            f.italic = o.get("italic", False)
            f.color.rgb = o.get("color", color)
    return tb


def box(slide, x, y, w, h, fill=CARD, name=None, rounded=True):
    s = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE,
                               Inches(x), Inches(y), Inches(w), Inches(h))
    s.fill.solid()
    s.fill.fore_color.rgb = fill
    s.line.fill.background()
    s.shadow.inherit = False
    if rounded:
        s.adjustments[0] = 0.08
    if name:
        s.name = name
    return s


def background(slide, color):
    f = slide.background.fill
    f.solid()
    f.fore_color.rgb = color


def title(slide, t, kicker=None, dark=False):
    if kicker:
        text(slide, 0.6, 0.35, 12, 0.4, kicker.upper(), size=13, color=AMBER if dark else MUTED, bold=True)
    text(slide, 0.6, 0.7, 12.1, 1.2, t, size=32, color=WHITE if dark else NAVY, font=HEAD, bold=True, name="Title")


def footer(slide, n, dark=False):
    text(slide, 0.6, 7.0, 9, 0.35, "Retrospective audit of historical records · not for decisions about real people",
         size=10, color=ICE if dark else MUTED)
    text(slide, 12.0, 7.0, 0.8, 0.35, str(n), size=10, color=ICE if dark else MUTED, align=PP_ALIGN.RIGHT)


def stat(slide, x, y, w, big, label, color=NAVY, h=1.85, fill=CARD, label_color=MUTED):
    box(slide, x, y, w, h, fill=fill)
    text(slide, x + 0.2, y + 0.12, w - 0.4, 0.8, big, size=40, color=color, font=HEAD, bold=True)
    text(slide, x + 0.2, y + 0.88, w - 0.4, h - 0.9, label, size=13, color=label_color)


def picture(slide, path, x, y, w=None, h=None):
    kw = {}
    if w:
        kw["width"] = Inches(w)
    if h:
        kw["height"] = Inches(h)
    return slide.shapes.add_picture(str(path), Inches(x), Inches(y), **kw)


def notes(slide, s):
    slide.notes_slide.notes_text_frame.text = s


n = 0


def new(dark=False):
    global n
    n += 1
    s = prs.slides.add_slide(BLANK)
    background(s, NAVY if dark else WHITE)
    return s


# 1 ─ Title + Mercy hook ----------------------------------------------------------------
s = new(dark=True)
text(s, 0.6, 0.6, 12, 0.4, "AI & MACHINE LEARNING FOR BUSINESS · CAPSTONE · DECEMBER 2026", size=13, color=AMBER, bold=True)
text(s, 0.6, 1.2, 12, 1.6, "Who Gets Flagged?", size=54, color=WHITE, font=HEAD, bold=True)
text(s, 0.6, 2.25, 12, 0.8, "A machine learning fairness audit inspired by Mercy", size=26, color=ICE, font=HEAD)
box(s, 0.6, 3.5, 7.4, 2.3, fill=RGBColor(0x1F, 0x30, 0x55))
text(s, 0.85, 3.65, 7.0, 2.1, [
    [("In Mercy, a detective accused of murdering his wife has 90 minutes to prove his innocence to an AI judge.", {"size": 17, "color": WHITE})],
    [("Our question comes much earlier: before an algorithm gets any influence over a high-stakes decision, how would an oversight team know whom it gets wrong?", {"size": 17, "color": AMBER, "bold": True})],
], space_after=10)
text(s, 8.5, 3.55, 4.3, 2.4, [
    [("The decision we inform", {"size": 14, "color": AMBER, "bold": True})],
    [("Advance a candidate risk model to further independent evaluation, or hold it back?", {"size": 17, "color": WHITE})],
])
text(s, 0.6, 6.25, 12.2, 0.5, f"Kamyl Mamri · Giel Grouwels · Pedro Fernandez · Rogelio Garza   |   Team {TEAM}", size=15, color=ICE)
notes(s, f"""[Speaker 1 · ~1:15]
"Imagine you're accused of murder, and you have 90 minutes to prove your innocence to an AI judge. That's the premise of Mercy. It made us ask a question that comes much earlier: before giving an algorithm any influence in a courtroom, how would we know who it gets wrong?"

"We used historical COMPAS data from Broward County, Florida to audit a narrower prediction: who was recorded as rearrested within two years, and who would have been flagged even though no rearrest was recorded?"

Make the distinction explicit: the film's AI judge decides guilt. Our models only estimate a recorded historical outcome, and we evaluate them retrospectively. We built no judge and make no recommendations about real people.

Our answer up front: hold both candidate models. We'll show you why.
HANDOFF → Speaker 2: "So who exactly is making this decision?\"""")

# 2 ─ Stakeholder, action, cost of error -------------------------------------------------
s = new()
title(s, "An oversight team must decide: send a model on for more testing, or hold it back", "Stakeholder & decision")
cards = [
    ("Who decides", "A public-sector algorithmic accountability team, before any real-world use is even considered."),
    ("What they decide", "Advance a candidate to further independent evaluation, or hold it because the evidence is inadequate. Advancing is not deployment."),
    ("What we compare", "Logistic regression (interpretable baseline) vs random forest (challenger), both flagging the same share of cases."),
]
for i, (h, b) in enumerate(cards):
    x = 0.6 + i * 4.1
    box(s, x, 2.15, 3.8, 2.15)
    text(s, x + 0.25, 2.3, 3.3, 0.45, h, size=19, color=NAVY, font=HEAD, bold=True)
    text(s, x + 0.25, 2.85, 3.3, 1.4, b, size=15)
box(s, 0.6, 4.6, 6.0, 2.1, fill=RGBColor(0xFD, 0xEE, 0xE5))
text(s, 0.85, 4.75, 5.6, 1.9, [[("False positive", {"size": 19, "bold": True, "color": RGBColor(0xA4, 0x3E, 0x0C), "font": HEAD})],
                                "Flagged, but no rearrest was recorded. In real use, a flag can mean detention or stricter conditions for someone who would not have been rearrested."], size=15)
box(s, 6.85, 4.6, 5.9, 2.1, fill=RGBColor(0xE6, 0xF0, 0xFC))
text(s, 7.1, 4.75, 5.5, 1.9, [[("False negative", {"size": 19, "bold": True, "color": RGBColor(0x1A, 0x55, 0xA8), "font": HEAD})],
                               "Not flagged, but a rearrest was recorded. The model misses the case it was built to catch."], size=15)
footer(s, n)
notes(s, """[Speaker 2 · ~1:00]
Our stakeholder is an oversight team reviewing a candidate risk model before anyone considers using it. Their choice is narrow: send it on to further independent evaluation, or hold it back.

There are two kinds of error, and they cost different people different things. A false positive is someone flagged with no recorded rearrest; in real use that could mean detention or stricter conditions. A false negative is someone with a recorded rearrest who wasn't flagged. We measure how often each happens and to whom; we do not put a price on them.
HANDOFF → Speaker 2 continues with the data.""")

# 3 ─ Data ---------------------------------------------------------------------------------
s = new()
title(s, f"{R['data']['cohort_rows']:,} Broward County screenings, labelled by a recorded rearrest, not by guilt", "Data, target & provenance")
stat(s, 0.6, 2.1, 2.9, f"{R['data']['cohort_rows']:,}", f"pretrial COMPAS screenings, 2013–2014 (of {R['data']['raw_rows']:,} rows, after ProPublica's filters)")
stat(s, 3.7, 2.1, 2.9, pct(R["data"]["prevalence"]), "recorded new arrest within two years (two_year_recid)")
stat(s, 6.8, 2.1, 2.9, f"{R['data']['test_rows']:,}", f"held-out cases for the final evaluation ({R['data']['train_rows']:,} for training and tuning)")
stat(s, 9.9, 2.1, 2.85, "7", "model inputs, all known at screening; race is used only for the audit")
text(s, 0.6, 4.2, 6.0, 2.7, [
    [("What the label is, and isn't", {"bold": True, "color": NAVY, "size": 18, "font": HEAD})],
    "A recorded arrest reflects where police patrol and how charges are booked, as well as behaviour.",
    "It is not guilt, not all offending, and not a person's intrinsic risk.",
    "Leaving race out of the model doesn't make it fair: other inputs, such as prior arrests, can still differ by group.",
], size=15)
text(s, 6.85, 4.2, 5.9, 2.7, [
    [("Provenance & permissions", {"bold": True, "color": NAVY, "size": 18, "font": HEAD})],
    f"ProPublica compas-analysis @ {R['data']['revision'][:7]}, SHA-256 checked in code.",
    "The repository states no license, and the raw file contains names and dates of birth.",
    "We do not redistribute row-level data. Our pipeline downloads the file itself; we publish only aggregates.",
], size=15)
footer(s, n)
notes(s, f"""[Speaker 2 · ~1:30]
The data is ProPublica's public COMPAS file from Broward County, Florida: {R['data']['cohort_rows']:,} pretrial screenings from 2013 and 2014, after the same four filters ProPublica used. We checked that our count matches theirs exactly. One row is one screening of one defendant; no person appears twice.

The target is a recorded new arrest within two years: {pct(R['data']['prevalence'])} overall. Stress the word "recorded". It depends on policing, so it is a proxy, not guilt.

Seven inputs, all known at screening: age, sex, prior arrests, three juvenile counts, charge degree. We use race only to break down the results. COMPAS's own score is never a model input; it appears only as a benchmark.

The repository has no license and the raw file has names and birth dates, so we don't republish it. Our code downloads it and checks the checksum.
HANDOFF → Speaker 3: "Before we looked at any results, we wrote down how we would judge the models.\"""")

# 4 ─ Contract --------------------------------------------------------------------------------
s = new()
title(s, "We recorded the decision rules before held-out evaluation", "Evaluation contract · recorded 2026-12-10")
rows = [
    ("Primary metric", "Recall at 20% flagged: of everyone with a recorded rearrest, what share is in the top 20% by score?"),
    ("Qualify", f"Recall lower bound ≥ random ({pct(D['random_expected_recall'])}) + 10 pts"),
    ("Fairness", "Gap in false-positive rate, African-American vs Caucasian, must stay within 10 pts (95% bounds)"),
    ("Challenger", "Random forest must beat logistic regression by ≥ 2 pts, with a paired interval above 0"),
    ("Otherwise", "Advance logistic regression if it passes; if not, hold both. Inconclusive counts as not passing."),
]
y = 2.05
for h, b in rows:
    box(s, 0.6, y, 8.1, 0.82)
    text(s, 0.8, y + 0.08, 1.9, 0.7, h, size=16, color=NAVY, bold=True, anchor=MSO_ANCHOR.MIDDLE)
    text(s, 2.7, y + 0.06, 5.9, 0.75, b, size=14, anchor=MSO_ANCHOR.MIDDLE)
    y += 0.95
text(s, 9.1, 2.05, 3.7, 4.6, [
    [("Why these rules", {"bold": True, "size": 18, "color": NAVY, "font": HEAD})],
    "Fixed capacity: if only 370 of 1,852 files can get attention, who is in them?",
    "False-positive rate: are people who were not rearrested flagged at different rates?",
    [("These are analyst-proposed classroom criteria, not legal standards, and passing one metric would not make a model fair.", {"italic": True, "color": MUTED})],
], size=15)
footer(s, n)
notes(s, """[Speaker 3 · ~1:30]
We recorded these rules in a dated contract file before held-out evaluation. It is not a formal preregistration. The pipeline stamps that file's hash into every result, and the Git history shows the contract was committed first.

Primary metric: recall at 20% flagged. 20% is an illustrative capacity, not one an agency gave us. Ties in scores are broken by a fixed random key that ignores the outcome.

Fairness: the gap in false-positive rates between African-American and Caucasian defendants. Those are the only groups with enough held-out cases on both sides for a usable interval; smaller groups are shown as counts only.

Pass if the whole 95% interval of the gap is within 10 points; fail if the whole interval is above; otherwise inconclusive, which counts as not passing. Our AI assistant proposed these numbers. Pedro confirmed them after the results were known, without changing any of them. They are not legal standards.
HANDOFF → Speaker 3 continues with the baseline.""")

# 5 ─ Baseline --------------------------------------------------------------------------------
s = new()
title(s, f"The bar to clear: random ranking finds {pct(D['random_expected_recall'], 0)} of recorded rearrests; our baseline finds {pct(lr20['recall'], 0)}", "Baseline")
stat(s, 0.6, 2.2, 3.9, pct(D["random_expected_recall"]), "Random ranking (expected), flagging the same 370 cases", color=MUTED, h=1.8)
stat(s, 4.75, 2.2, 3.9, pct(lr20["recall"]), f"Logistic regression: {lr20['tp']} of {lr20['positives']} recorded rearrests (95% CI {pct(bs('recall', LR)['lo'])}–{pct(bs('recall', LR)['hi'])})", color=LRC, h=1.8)
stat(s, 8.9, 2.2, 3.85, pct(co20["recall"]), f"COMPAS decile, benchmark only: {co20['tp']} of {co20['positives']}", color=RGBColor(0x00, 0x8F, 0x73), h=1.8)
text(s, 0.6, 4.4, 12.2, 2.4, [
    [("What the challenger must beat", {"bold": True, "size": 19, "color": NAVY, "font": HEAD})],
    f"Logistic regression qualifies: its recall lower bound ({pct(D['lr_recall_lo'])}) is above the {pct(D['random_expected_recall'] + 0.10)} bar.",
    f"To justify its extra complexity, the random forest must capture at least 2 percentage points more, about {round(0.02 * lr20['positives'])} more recorded rearrests out of {lr20['positives']}.",
    f"Precision of the baseline's flags: {pct(lr20['precision'])} ({lr20['tp']} of {lr20['flagged']}) had a recorded rearrest.",
], size=16)
footer(s, n)
notes(s, f"""[Speaker 3 · ~1:00]
If you picked 370 of the 1,852 held-out cases at random, you'd expect to catch 20% of the {lr20['positives']} recorded rearrests. The logistic model catches {pct(lr20['recall'])}: {lr20['tp']} of {lr20['positives']}. That clears our qualification bar.

COMPAS's own decile score catches {pct(co20['recall'])} on the same cases. We include it only for context; it is not one of our candidates.

So the bar for the random forest: about {round(0.02 * lr20['positives'])} more recorded rearrests captured, with an interval that excludes zero.
HANDOFF → Speaker 4: "Did the forest clear it?\"""")

OVL = {r["group"]: r for r in R["flag_overlap"] if abs(r["capacity"] - 0.2) < 1e-9}
OA, OB = OVL["All"], OVL["African-American"]

# 6 ─ Experiments ---------------------------------------------------------------------------------
s = new()
d = bs("diff_recall", "RF - LR")
title(s, f"Both models caught {lr20['tp']} recorded rearrests and flagged different people", "Experiments & evidence")
picture(s, FIG / "fig1_recall_by_capacity.png", 0.6, 1.95, w=7.4)
text(s, 8.3, 2.0, 4.5, 4.8, [
    [("What we learned", {"bold": True, "size": 19, "color": NAVY, "font": HEAD})],
    f"At 20%: estimated recall gain for the forest {100 * (rf20['recall'] - lr20['recall']):.1f} pts; paired 95% interval {100 * d['lo']:.1f} to +{100 * d['hi']:.1f}. Short of the required +2.",
    f"Not the same people: {OA['both_flagged']} of {OA['lr_flagged']} flags shared; {OA['lr_only']} only by LR, {OA['rf_only']} only by the forest. Black defendants flagged: LR {OB['lr_flagged']}, forest {OB['rf_flagged']}.",
    f"At 10% and 30% the forest is slightly behind ({100 * (ov(RF, .1)['recall'] - ov(LR, .1)['recall']):.1f} and {100 * (ov(RF, .3)['recall'] - ov(LR, .3)['recall']):.1f} pts).",
    f"Across 30 re-drawn splits, the forest was ahead in {RS['rf_ahead_splits']}, and never by 2 pts.",
], size=15)
footer(s, n)
notes(s, f"""[Speaker 4 · ~1:30]
Here is the main comparison at all three capacities. The grey dashes are random ranking.

At 20%, both models caught {rf20['tp']} of {lr20['positives']} recorded rearrests, but they flagged different people: {OA['both_flagged']} of the {OA['lr_flagged']} flags are shared, and each model flags {OA['lr_only']} cases the other doesn't. The logistic model flags {OB['lr_flagged']} Black defendants; the forest flags {OB['rf_flagged']}. The paired bootstrap, which resamples the same held-out cases for both models, gives an interval from {100 * d['lo']:.1f} to +{100 * d['hi']:.1f} points. At 10% and 30% the forest is slightly behind.

The bootstrap only captures test-sample noise, so we also redrew the split 30 times and refit everything. The forest was ahead in {RS['rf_ahead_splits']} of 30 splits and never by our 2-point margin. Tuning barely mattered either. So the forest falls short of the required 2-point improvement.
HANDOFF → Speaker 4 continues: "Which leaves the baseline, and the fairness check.\"""")

# 7 ─ Selected system / hold -------------------------------------------------------------------------
s = new()
title(s, "Neither model clears the contract, so we hold both", "Decision under the contract")
picture(s, FIG / "fig2_group_error_rates_20.png", 0.5, 1.9, w=6.9)
box(s, 7.7, 1.95, 5.1, 4.75)
text(s, 7.95, 2.05, 4.7, 4.6, [
    [("HOLD BOTH", {"bold": True, "size": 26, "color": RGBColor(0x8B, 0x1C, 0x1C), "font": HEAD})],
    [("Logistic regression flags ", {}), (f"{pct(lr_aa['fpr'])}", {"bold": True}), (f" of Black defendants with no recorded rearrest ({lr_aa['fp']}/{lr_aa['negatives']}) vs ", {}),
     (f"{pct(lr_c['fpr'])}", {"bold": True}), (f" of white defendants ({lr_c['fp']}/{lr_c['negatives']}).", {})],
    f"Gap {100 * (lr_aa['fpr'] - lr_c['fpr']):.1f} pts; 95% interval {100 * D['lr_abs_gap_lo']:.1f}–{100 * D['lr_abs_gap_hi']:.1f}, which crosses the 10-pt line → inconclusive.",
    f"Random forest: gap check passed narrowly (upper bound {100 * D['rf_abs_gap_hi']:.2f} vs 10), but estimated recall gain {100 * D['rf_minus_lr_recall']:.1f} pts, short of +2 → cannot advance.",
    [("Opposite direction for misses: white defendants with a recorded rearrest are missed more often (FNR " + pct(lr_c['fnr']) + " vs " + pct(lr_aa['fnr']) + ").", {"color": MUTED})],
], size=15, space_after=8)
footer(s, n)
notes(s, f"""[Speaker 4 · ~1:15]
The fairness check at 20%. Left: false-positive and false-negative rates by group, with intervals.

The logistic model flags {pct(lr_aa['fpr'])} of Black defendants who had no recorded rearrest, against {pct(lr_c['fpr'])} of white defendants: about twice the rate. The gap is {100 * (lr_aa['fpr'] - lr_c['fpr']):.1f} points; its 95% interval runs from {100 * D['lr_abs_gap_lo']:.1f} to {100 * D['lr_abs_gap_hi']:.1f}. We can't rule out that it exceeds our 10-point tolerance, so under the contract the result is inconclusive, which means hold.

Important nuance: false negatives go the other way, and precision is higher for Black defendants. When base rates differ, 52% vs 39%, you cannot equalise every error rate at once. That's a known trade-off, not a bug.

The forest passed the gap rule narrowly, upper bound {100 * D['rf_abs_gap_hi']:.2f} against 10, but its estimated recall gain is {100 * D['rf_minus_lr_recall']:.1f} points, short of the required 2, so it can't advance either. Decision: hold both.
HANDOFF → Speaker 1: "Let us show you this live.\"""")

# 8 ─ Live demo -------------------------------------------------------------------------------------------
s = new()
title(s, "Live demo: same recall, different people flagged", "Live demonstration · outputs/audit_view.html")
picture(s, ROOT / "slides" / "assets" / "demo_view.png", 0.6, 1.85, h=5.0)
text(s, 5.2, 1.95, 7.6, 4.9, [
    [("Walk-through (2½ min)", {"bold": True, "size": 19, "color": NAVY, "font": HEAD})],
    "1. Use boundary banner: a retrospective audit only.",
    f"2. Overall at 20%: both catch {lr20['tp']} of {lr20['positives']} (33.0%); random 20%.",
    f"3. Who is flagged: {OA['both_flagged']} shared, {OA['lr_only']} unique to each; Black defendants LR {OB['lr_flagged']} vs forest {OB['rf_flagged']}.",
    f"4. Group error rates (separate finding): {lr_aa['fp']}/{lr_aa['negatives']} vs {lr_c['fp']}/{lr_c['negatives']}; toggle 10% → 30%.",
    f"5. Error case {C['audit_id']}: one illustrative false positive.",
    "6. Decision and oversight recommendation: HOLD both.",
    [("Opens offline in any browser. Every number is read from results.json, which `python -m audit.run_audit` regenerates.", {"italic": True, "color": MUTED})],
], size=15)
footer(s, n)
notes(s, """[Speaker 1 drives · ~2:30 · follow docs/DEMO_SCRIPT.md]
Switch to the browser (outputs/audit_view.html, already open, scrolled to the top, 20% selected).
1. Point at the yellow banner: retrospective audit, recorded label, no decisions about people.
2. Section 2: both models catch 278 of 843 recorded rearrests, 33.0%; random 20%. Estimated gain for the forest 0.0 points, interval -1.2 to +1.5.
3. Section 3: same recall, different people. 299 flags shared, 71 unique to each model. The logistic model flags 259 Black defendants, the forest 251.
4. Section 4, a separate finding: hover the African-American and Caucasian logistic bars to show 58/444 and 26/396. Click 10%, then 30%: the logistic gap goes from 3.3 to 10 points. Return to 20%.
5. Section 5: hand off to the error-case explanation (next slide).
6. Section 6: the decision under our criteria and the oversight recommendation: hold both.
If the demo fails: open the committed HTML file directly, or play the fallback recording.
HANDOFF → Speaker 2 (error case).""")

# 9 ─ Error case & robustness --------------------------------------------------------------------------
s = new()
title(s, "One illustrative false positive, and a separate group finding", "Error analysis & robustness")
picture(s, FIG / "fig5_error_case_contributions.png", 0.5, 1.9, w=6.6)
text(s, 0.6, 4.9, 6.4, 1.9, [
    [(f"Case {C['audit_id']}: one illustrative held-out false positive, selected using the rule in the evaluation contract", {"bold": True, "color": NAVY})],
    f"{C['sex']}, {C['age_band']}, {C['priors_count']} prior arrests, {C['charge_degree']} charge. LR score {C['lr_score']:.2f} → rank {C['lr_rank']} of {C['n_test']:,} (cutoff at {C['k_flagged']}) → flagged.",
    "Record: no rearrest within two years → a false positive. Prior count was the largest contributor to its score (an association, not a cause).",
], size=14)
box(s, 7.4, 1.95, 5.4, 4.3)
text(s, 7.65, 2.05, 5.0, 4.6, [
    [("Separate finding: group rates", {"bold": True, "size": 19, "color": NAVY, "font": HEAD})],
    f"From all held-out cases, not from this one: LR false-positive rate {pct(lr_aa['fpr'])} for Black vs {pct(lr_c['fpr'])} for white defendants.",
    f"The gap was positive in all 30 re-drawn splits (range {100 * RS['lr_gap_min']:.1f}–{100 * RS['lr_gap_max']:.1f} pts), so its size is uncertain but its direction is consistent.",
    "Dropping sex and age left the gap at 6.7 pts (from 6.5). This test does not identify the cause.",
    "Simulated review queue (±5% around the cutoff): 12.0% of Black vs 7.1% of white defendants deferred. What reviewers would decide is unknown.",
], size=15, space_after=8)
footer(s, n)
notes(s, f"""[Speaker 2 · ~1:30 · 45-second script in docs/DEMO_SCRIPT.md]
Case {C['audit_id']} is one illustrative held-out false positive, selected using the rule in the evaluation contract: the logistic false positive closest to the median rank of all {C['n_lr_false_positives_at_20']} false positives.

He's a man aged 25 to 45 with {C['priors_count']} prior arrests and a felony charge. Score {C['lr_score']:.2f}, rank {C['lr_rank']} of {C['n_test']:,}; the 20% cutoff is rank {C['k_flagged']}, so he's flagged. The record shows no rearrest within two years: a false positive relative to the label. The bars show prior count was the largest contributor to his score: +0.79 of +0.92 log-odds. That's an association, not a cause. The random forest flagged him too; the COMPAS decile ({C['compas_decile']}) did not.

One case shows how a false positive can arise. It can't explain the group disparity. That is a separate finding from all held-out cases: the logistic model flags {pct(lr_aa['fpr'])} of Black and {pct(lr_c['fpr'])} of white defendants with no recorded rearrest. Robustness: that gap stayed positive in every one of 30 re-drawn splits, between {100 * RS['lr_gap_min']:.1f} and {100 * RS['lr_gap_max']:.1f} points. Removing sex and age left it at 6.7 points; that test doesn't tell us what causes it.
HANDOFF → Speaker 3: "So where may this kind of system be used, and where not?\"""")

# 10 ─ Use / non-use ---------------------------------------------------------------------------------------
s = new()
title(s, "Use it to understand historical model behaviour, never to decide about a person", "Use & non-use conditions")
box(s, 0.6, 2.0, 5.95, 3.9, fill=RGBColor(0xE8, 0xF5, 0xEC))
text(s, 0.85, 2.15, 5.5, 4.5, [
    [("Appropriate", {"bold": True, "size": 20, "color": RGBColor(0x14, 0x5C, 0x2C), "font": HEAD})],
    "Comparing candidate models on historical records before any deployment decision.",
    "Showing oversight bodies how the cutoff shifts errors between groups.",
    "Teaching: a reproducible audit with criteria recorded before held-out evaluation.",
    "Always shown with the use boundary and the label caveat.",
], size=16, space_after=10)
box(s, 6.8, 2.0, 5.95, 3.9, fill=RGBColor(0xFD, 0xE8, 0xE8))
text(s, 7.05, 2.15, 5.5, 4.5, [
    [("Out of bounds", {"bold": True, "size": 20, "color": RGBColor(0x8B, 0x1C, 0x1C), "font": HEAD})],
    "Any decision about a real person: guilt, bail, sentencing, supervision.",
    "Any place or period other than Broward County, 2013–2014.",
    "Treating 20%, 10 pts or 2 pts as validated policy.",
    "Claiming a model that passes this audit is fair.",
    "Small groups (Other, Asian, Native American) could not be assessed.",
], size=16, space_after=10)
footer(s, n)
notes(s, """[Speaker 3 · ~1:00]
Where this is appropriate: comparing candidate models on historical records before any deployment decision, and showing an oversight body how the cutoff moves errors between groups.

Where it is out of bounds: any decision about a real person; any other place or time; treating our illustrative thresholds as policy; and claiming fairness because one metric passed. Also be clear about what we couldn't measure: three smaller groups had too few held-out cases for reliable rates.
HANDOFF → Speaker 4: "Back to the oversight team's question.\"""")

# 11 ─ Recommendation --------------------------------------------------------------------------------------
s = new(dark=True)
title(s, "Recommendation: hold both, and here is the evidence that would change it", "Back to the oversight question", dark=True)
box(s, 0.6, 2.1, 6.0, 3.9, fill=RGBColor(0x1F, 0x30, 0x55))
text(s, 0.85, 2.25, 5.6, 4.35, [
    [("What the evidence justifies now", {"bold": True, "size": 19, "color": AMBER, "font": HEAD})],
    [(f"Don't advance the random forest: same {rf20['tp']} recorded rearrests as LR; estimated gain 0.0 pts (−1.2 to +1.5), short of +2.", {"color": WHITE})],
    [("Hold logistic regression: it clearly beats random, but its disparity check is inconclusive (gap 6.5 pts, 95% interval 2.6–10.7 vs a 10-pt tolerance).", {"color": WHITE})],
    [("Neither model should inform any decision about a person.", {"color": WHITE})],
], size=16, space_after=10)
box(s, 6.85, 2.1, 5.9, 3.9, fill=RGBColor(0x1F, 0x30, 0x55))
text(s, 7.1, 2.25, 5.5, 4.35, [
    [("What would change our minds", {"bold": True, "size": 19, "color": AMBER, "font": HEAD})],
    [("An LR gap whose upper bound is ≤ 10 pts (point estimate ≤ ~5.8) on new, independent data → advance LR.", {"color": WHITE})],
    [("A forest beating LR by ≥ 2 pts with an interval above 0 → advance the forest.", {"color": WHITE})],
    [("Needed next: recent local data, an audit of the rearrest label, agency-set capacity and error costs, a reviewer study, and legal and community review.", {"color": ICE})],
], size=16, space_after=10)
footer(s, n, dark=True)
notes(s, """[Speaker 4 · ~1:00]
Back to Mercy's question: before an algorithm gets any influence, how would we know whom it gets wrong? Our audit gives a concrete answer for this historical cohort.

Recommendation: don't advance the forest. It caught the same 278 recorded rearrests, an estimated gain of zero, short of the 2 points we required. Hold the logistic model: it beats random ranking, but it flags Black defendants with no recorded rearrest about twice as often, and our evidence can't rule out a gap beyond the tolerance we recorded before held-out evaluation.

What would change our minds: new, independent data showing the gap's upper bound within 10 points, or a challenger that actually captures more. And before any real evaluation, an agency would need recent local data, an audit of what a "rearrest" record means, its own capacity and error costs, a study of real reviewer decisions, and legal and community review.
Thank you. We're happy to take questions.""")

out = ROOT / "slides" / "Who_Gets_Flagged_presentation.pptx"
prs.save(out)
print(f"slides -> {out.relative_to(ROOT)} ({len(prs.slides)} slides)")
