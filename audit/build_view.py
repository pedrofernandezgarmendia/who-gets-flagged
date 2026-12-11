"""Build outputs/audit_view.html: a single offline file (no server, no internet) for the live demo.

It embeds outputs/results.json produced by `python -m audit.run_audit`. To rebuild the
view from an existing results.json without re-running the models:

    python -m audit.build_view
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"

TEMPLATE = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Who Gets Flagged? Retrospective COMPAS audit view</title>
<style>
:root{--bg:#fafafa;--card:#fff;--ink:#191919;--ink2:#555;--line:#e3e3e3;--lr:#257de0;--rf:#f47230;--co:#00a383;--rnd:#8a8a8a;--warn:#8a5a00;--warnbg:#fff6e0}
*{box-sizing:border-box}body{margin:0;font:15px/1.45 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;color:var(--ink);background:var(--bg)}
header{background:#14213d;color:#fff;padding:18px 28px}header h1{margin:0;font-size:22px}header p{margin:4px 0 0;color:#cfd6e4;font-size:14px}
.boundary{background:var(--warnbg);border-left:5px solid #d9a400;padding:10px 28px;color:#3d2c00;font-size:14px}
main{padding:18px 28px;max-width:1180px;margin:0 auto}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:16px 18px;margin-bottom:16px}
h2{font-size:17px;margin:0 0 10px}h3{font-size:15px;margin:12px 0 6px}
.controls{display:flex;gap:10px;align-items:center;flex-wrap:wrap}
.seg button{font:inherit;padding:7px 16px;border:1px solid #9aa5b8;background:#fff;cursor:pointer}
.seg button:first-child{border-radius:8px 0 0 8px}.seg button:last-child{border-radius:0 8px 8px 0}
.seg button[aria-pressed=true]{background:#14213d;color:#fff;border-color:#14213d}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:12px}
.tile{border:1px solid var(--line);border-radius:8px;padding:12px}.tile .k{font-size:13px;color:var(--ink2)}
.tile .v{font-size:28px;font-weight:650}.tile .s{font-size:12.5px;color:var(--ink2)}
.sw{display:inline-block;width:11px;height:11px;border-radius:2px;margin-right:6px;vertical-align:-1px}
table{border-collapse:collapse;width:100%;font-size:13.5px}th,td{padding:6px 8px;border-bottom:1px solid var(--line);text-align:right}
th:first-child,td:first-child{text-align:left}#grptable td:nth-child(2){white-space:nowrap}#case td{text-align:left;vertical-align:top}#case td:first-child{color:var(--ink2);width:34%}th{color:var(--ink2);font-weight:600}
.muted{color:var(--ink2)}.small{font-size:12.5px}.pill{display:inline-block;padding:2px 9px;border-radius:99px;font-size:12.5px;font-weight:600}
.HOLD{background:#fde8e8;color:#8b1c1c}.ADVANCE{background:#e5f5ea;color:#145c2c}.PASS{background:#e5f5ea;color:#145c2c}.FAIL{background:#fde8e8;color:#8b1c1c}.INCONCLUSIVE{background:#fff1d6;color:#7a4b00}
.two{display:grid;grid-template-columns:1.1fr 1fr;gap:16px}@media(max-width:900px){.two{grid-template-columns:1fr}}
svg text{font-family:inherit}details summary{cursor:pointer;color:#14213d;font-weight:600}
footer{font-size:12px;color:var(--ink2);padding:6px 28px 24px;max-width:1180px;margin:0 auto}
</style></head><body>
<header><h1>Who Gets Flagged? A retrospective fairness audit of risk rankings</h1>
<p>Held-out ProPublica COMPAS cohort (Broward County, FL; screened 2013–2014). Logistic regression vs random forest at the same flagging share.</p></header>
<div class="boundary" role="note"><strong>Use boundary:</strong> this is a retrospective audit for understanding model behaviour on historical records.
It does not assess guilt, bail, sentencing or any decision about a real person. The label is a <em>recorded</em> new arrest within two years, not proof of offending.</div>
<main>
<section class="card"><h2>0 · Choose the analysis</h2>
<div class="controls"><div class="seg" role="group" aria-label="Analysis" id="aseg"></div></div>
<p class="small" id="anote"></p>
<div id="acomp"></div>
</section>
<section class="card"><h2>1 · Choose the flagging share</h2>
<div class="controls"><span>Share of held-out cases flagged:</span>
<div class="seg" role="group" aria-label="Flagging share" id="seg"></div>
<span class="muted small" id="kline"></span></div>
<p class="small muted">Both models flag exactly the same number of cases: the top-k by score (k = floor(q·n + 0.5)); ties broken by a fixed outcome-independent key. 20% is an illustrative capacity, not an agency's.</p>
</section>

<section class="card"><h2>2 · Overall: how many recorded rearrests does each model catch?</h2>
<div class="grid" id="tiles"></div>
<p class="small muted" id="diffline"></p>
</section>

<section class="card"><h2>3 · Who each model flags at this share</h2>
<p class="small" id="overlapline"></p>
<div id="overlap"></div>
<p class="small muted">Counts of held-out cases flagged, by group. "Both" = flagged by both models; "LR only" / "RF only" = flagged by one model and not the other. Equal overall recall does not mean the same people are flagged.</p>
</section>

<section class="card two">
<div><h2>4 · Group error rates at this share (a separate finding)</h2>
<div id="fprchart"></div>
<p class="small muted">False-positive rate = flagged ÷ held-out cases with <em>no</em> recorded rearrest in that group. Bars show 95% Wilson intervals. Hover a mark for counts.</p></div>
<div><h3>Counts and denominators</h3><div id="grptable"></div>
<p class="small muted" id="smallgroups"></p></div>
</section>

<section class="card two"><div><h2>5 · One held-out error (illustrative only)</h2><div id="case"></div></div>
<div><h3>Why the logistic score was high (model association, not cause)</h3><div id="contrib"></div>
<p class="small muted">Contribution of each feature to the logistic log-odds relative to the average training case, computed from the fitted coefficients. Sum + baseline reproduces the model's score exactly.</p></div></section>

<section class="card"><h2 id="dechead">6 · Decision under the evaluation criteria at 20% flagged</h2><div id="decision"></div></section>

<section class="card"><h2>7 · Simulated abstention (optional experiment)</h2><div id="abst"></div></section>

<section class="card"><details><summary>Data, provenance and reproducibility</summary><div id="prov" class="small"></div></details></section>
</main>
<footer id="foot"></footer>
<script>
const ALL = __RESULTS__;
const KEYS = Object.keys(ALL);
const SHORT = {preregistered:"Original (full cohort)", amendment1:"Amendment 1 (cohort to 2014-03-31)", amendment1_temporal:"Amendment 1, temporal check"};
let key = KEYS[0];
let R = ALL[key];
const LR="Logistic regression", RF="Random forest", CO="COMPAS decile (benchmark)";
const COL={[LR]:"#257de0",[RF]:"#f47230",[CO]:"#00a383"};
let caps = R.contract.flagging.capacities;
let q = R.contract.flagging.primary_capacity;
const pct=(x,d=1)=>x==null?"–":(100*x).toFixed(d)+"%";
const f3=x=>x==null?"–":x.toFixed(3);
const esc=s=>String(s).replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const ov=(m,c)=>R.overall.find(r=>r.model===m&&Math.abs(r.capacity-c)<1e-9);
const bs=(qty,m,c)=>R.bootstrap.find(r=>r.quantity===qty&&r.model===m&&Math.abs(r.capacity-c)<1e-9);
const grp=(m,c,g)=>R.groups.find(r=>r.model===m&&Math.abs(r.capacity-c)<1e-9&&r.grouping==="race"&&r.group===g);

function seg(){const s=document.getElementById("seg");s.innerHTML="";
 caps.forEach(c=>{const b=document.createElement("button");b.textContent=Math.round(c*100)+"%";b.setAttribute("aria-pressed",c===q);
 b.onclick=()=>{q=c;render()};s.appendChild(b)});}

function tiles(){const t=document.getElementById("tiles");const rnd=ov("Random ranking (expected)",q);
 const o=ov(LR,q);document.getElementById("kline").textContent=`${o.flagged} of ${o.n} held-out cases flagged; ${o.positives} had a recorded rearrest, ${o.negatives} did not.`;
 t.innerHTML=[LR,RF,CO].map(m=>{const r=ov(m,q),b=bs("recall",m,q);
  return `<div class="tile"><div class="k"><span class="sw" style="background:${COL[m]}"></span>${esc(m)}</div>
  <div class="v">${pct(r.recall)}</div><div class="s">recall: ${r.tp} of ${r.positives} recorded rearrests flagged (95% CI ${pct(b.lo)}–${pct(b.hi)})</div>
  <div class="s">precision: ${pct(r.precision)} of ${r.flagged} flags had a recorded rearrest · flags with none: ${r.fp}</div>
  <div class="s">overall FPR ${pct(r.fpr)} (${r.fp}/${r.negatives}) · FNR ${pct(r.fnr)} (${r.fn}/${r.positives})</div></div>`}).join("")+
  `<div class="tile"><div class="k"><span class="sw" style="background:#8a8a8a"></span>Random ranking (expected)</div><div class="v">${pct(rnd.recall)}</div><div class="s">uniform random choice of the same ${rnd.flagged} cases; expected recall = k/n</div></div>`;
 const d=bs("diff_recall","RF - LR",q),dv=ov(RF,q).recall-ov(LR,q).recall;
 document.getElementById("diffline").innerHTML=`Random forest − logistic regression recall: <strong>${(dv*100).toFixed(1)} percentage points</strong> (paired bootstrap 95% CI ${(d.lo*100).toFixed(1)} to ${(d.hi*100).toFixed(1)} pp, same held-out cases; models not refit). COMPAS decile is a descriptive benchmark only.`;}

function overlap(){const rows=(R.flag_overlap||[]).filter(r=>Math.abs(r.capacity-q)<1e-9);
 const a=rows.find(r=>r.group==="All");if(!a){document.getElementById("overlap").innerHTML="";return;}
 document.getElementById("overlapline").innerHTML=`Of the ${a.lr_flagged} cases each model flags, <strong>${a.both_flagged} are flagged by both</strong>; ${a.lr_only} only by logistic regression (${a.lr_only_recorded_rearrest} with a recorded rearrest) and ${a.rf_only} only by the random forest (${a.rf_only_recorded_rearrest} with a recorded rearrest).`;
 let t=`<table><tr><th>Group (held-out n)</th><th>LR flagged</th><th>RF flagged</th><th>Both</th><th>LR only</th><th>RF only</th></tr>`;
 rows.forEach(r=>{t+=`<tr><td>${esc(r.group==="All"?"All groups":r.group)} (${r.n})</td><td>${r.lr_flagged}</td><td>${r.rf_flagged}</td><td>${r.both_flagged}</td><td>${r.lr_only}</td><td>${r.rf_only}</td></tr>`});
 document.getElementById("overlap").innerHTML=t+"</table>";}

function fprchart(){const gs=R.in_scope_groups, ms=[LR,RF,CO];
 const W=520,rowH=26,pad=150,H=gs.length*(ms.length*rowH+18)+40,X=v=>pad+v*(W-pad-20)/0.5;
 let s=`<svg viewBox="0 0 ${W} ${H}" width="100%" role="img" aria-label="False-positive rate by group and model">`;
 [0,0.1,0.2,0.3,0.4,0.5].forEach(v=>{s+=`<line x1="${X(v)}" x2="${X(v)}" y1="10" y2="${H-24}" stroke="#e6e6e6"/><text x="${X(v)}" y="${H-8}" font-size="11" text-anchor="middle" fill="#666">${v*100}%</text>`});
 let y=14;gs.forEach(g=>{s+=`<text x="0" y="${y+rowH*1.6}" font-size="13" font-weight="600" fill="#191919">${esc(g)}</text>`;
  ms.forEach(m=>{const r=grp(m,q,g);const yy=y+rowH/2;
   s+=`<g><title>${esc(m)} · ${esc(g)}: FPR ${pct(r.fpr)} = ${r.fp}/${r.negatives}; 95% CI ${pct(r.fpr_lo)}–${pct(r.fpr_hi)}</title>
   <rect x="${pad}" y="${y+4}" width="${Math.max(2,X(r.fpr)-pad)}" height="${rowH-10}" rx="3" fill="${COL[m]}" opacity=".9"/>
   <line x1="${X(r.fpr_lo)}" x2="${X(r.fpr_hi)}" y1="${yy}" y2="${yy}" stroke="#191919" stroke-width="1.4"/>
   <text x="${X(r.fpr_hi)+5}" y="${yy+4}" font-size="11" fill="#191919">${pct(r.fpr)}</text></g>`;y+=rowH});y+=18});
 s+="</svg>";document.getElementById("fprchart").innerHTML=s;
 const sup=R.group_support_test;let t=`<table><tr><th>Group (held-out n)</th><th>Model</th><th>FP / no-rearrest</th><th>FPR</th><th>FN / rearrest</th><th>FNR</th></tr>`;
 gs.forEach(g=>{const n=sup.find(x=>x.race===g).n;ms.forEach((m,i)=>{const r=grp(m,q,g);
  t+=`<tr><td>${i?"":esc(g)+" ("+n+")"}</td><td><span class="sw" style="background:${COL[m]}"></span>${m===CO?"COMPAS":m===LR?"LR":"RF"}</td><td>${r.fp} / ${r.negatives}</td><td>${pct(r.fpr)}</td><td>${r.fn} / ${r.positives}</td><td>${pct(r.fnr)}</td></tr>`})});
 document.getElementById("grptable").innerHTML=t+"</table>";
 const small=sup.filter(x=>!x.in_scope).map(x=>`${x.race} (n=${x.n}; ${x.negatives} without / ${x.positives} with recorded rearrest)`);
 document.getElementById("smallgroups").textContent="Insufficient support (<50 held-out cases in either outcome class), shown as counts only, no rates: "+small.join("; ")+".";}

function decision(){const D=R.decision;const cls=D.decision.startsWith("HOLD")?"HOLD":"ADVANCE";
 const a=R.contract.fairness.prespecified_comparison;
 document.getElementById("decision").innerHTML=`<p><span class="pill ${cls}">${esc(D.decision)}</span>
 &nbsp;Analyst-proposed classroom criteria (τ = ${D.tau} FPR-gap tolerance, δ = ${D.delta} recall margin), recorded before held-out evaluation. Not legal standards.</p>
 <table><tr><th>Check at 20% flagged</th><th>Logistic regression</th><th>Random forest</th></tr>
 <tr><td>Recall@20% (95% CI) — must have lower bound ≥ random ${pct(D.random_expected_recall)} + 10 pp</td><td>${pct(D.lr_recall)} (${pct(D.lr_recall_lo)}–${pct(D.lr_recall_hi)}) ${D.lr_qualifies?"✓":"✗"}</td><td>${pct(D.rf_recall)} (${pct(D.rf_recall_lo)}–${pct(D.rf_recall_hi)}) ${D.rf_qualifies?"✓":"✗"}</td></tr>
 <tr><td>|FPR ${esc(a[0])} − FPR ${esc(a[1])}| 95% bounds vs τ</td><td>${f3(D.lr_abs_gap_lo)}–${f3(D.lr_abs_gap_hi)} <span class="pill ${D.lr_fairness}">${D.lr_fairness}</span></td><td>${f3(D.rf_abs_gap_lo)}–${f3(D.rf_abs_gap_hi)} <span class="pill ${D.rf_fairness}">${D.rf_fairness}</span></td></tr>
 <tr><td>RF − LR recall ≥ δ and paired CI above 0</td><td colspan="2" style="text-align:center">${(100*D.rf_minus_lr_recall).toFixed(1)} pp (CI ${(100*D.diff_lo).toFixed(1)} to ${(100*D.diff_hi).toFixed(1)}) ${D.rf_margin_met?"✓":"✗ not met"}</td></tr></table>
 <p class="small">Logistic regression: disparity check <strong>${D.lr_fairness.toLowerCase()}</strong> (95% bounds on the gap ${(100*D.lr_abs_gap_lo).toFixed(1)}–${(100*D.lr_abs_gap_hi).toFixed(1)} points against a ${(100*D.tau).toFixed(0)}-point tolerance). Random forest: disparity check ${D.rf_fairness.toLowerCase()} (upper bound ${(100*D.rf_abs_gap_hi).toFixed(2)} points); recall gain ${(100*D.rf_minus_lr_recall).toFixed(1)} points against the required ${(100*D.delta).toFixed(0)}.</p>
 <p class="small"><strong>Recommendation to the oversight team:</strong> do not advance the random forest. On the original cohort, hold both. On the corrected cohort (Amendment 1), logistic regression passes narrowly, so it may go on to further independent evaluation only, with the false-positive gap tested first; the temporal check is inconclusive. Neither model may be used to make or inform a decision about a person.</p>
 <p class="small muted">Sensitivity: ${R.decision_sensitivity.map(s=>`τ=${s.tau}, δ=${s.delta} → ${s.decision}`).join(" · ")}</p>`;}

function caseview(){const C=R.error_case;
 document.getElementById("case").innerHTML=`<p><strong>Audit ID ${esc(C.audit_id)}</strong> (one illustrative held-out false positive, selected using the rule in the evaluation contract: the logistic false positive whose rank is closest to the median rank of all ${C.n_lr_false_positives_at_20} LR false positives at 20%).</p>
 <table><tr><td>Record</td><td>${esc(C.sex)}, age band ${esc(C.age_band)}, ${C.priors_count} prior arrests, ${C.juvenile_counts_total} juvenile counts, current charge: ${esc(C.charge_degree)}</td></tr>
 <tr><td>Group (audit only, not a model input)</td><td>${esc(C.race_group)}</td></tr>
 <tr><td>Logistic score</td><td>${C.lr_score.toFixed(3)} → rank ${C.lr_rank} of ${C.n_test}; cutoff at 20% = rank ${C.k_flagged} (score ${C.lr_cutoff_score.toFixed(3)}) → <strong>flagged</strong></td></tr>
 <tr><td>Random forest</td><td>score ${C.rf_score.toFixed(3)}, rank ${C.rf_rank} → ${C.rf_flagged_at_20?"also flagged":"not flagged"}</td></tr>
 <tr><td>COMPAS decile (benchmark)</td><td>${C.compas_decile} → rank ${C.compas_rank} → ${C.compas_flagged_at_20?"flagged":"not flagged"}</td></tr>
 <tr><td>Historical record</td><td>${esc(C.recorded_outcome)} → <strong>false positive</strong> relative to the recorded label</td></tr></table>
 <p class="small">The largest bar shows the largest contributor to this case's logistic score. One case shows how a false positive can arise; it does not explain the group differences in section 4, which come from all held-out cases.</p>`;
 const labels={priors_count:`Prior arrests (${C.priors_count})`,age:`Age (band ${C.age_band})`,sex_Male:`Sex (${C.sex})`,c_charge_degree_M:`Charge degree (${C.charge_degree})`,juv_fel_count:"Juvenile felonies",juv_misd_count:"Juvenile misdemeanors",juv_other_count:"Juvenile other"};
 const cs=C.contributions,W=460,pad=170,h=24,mx=Math.max(...cs.map(c=>Math.abs(c.log_odds_contribution))),X=v=>pad+(W-pad-50)/2+v*((W-pad-50)/2)/mx;
 let s=`<svg viewBox="0 0 ${W} ${cs.length*h+30}" width="100%" role="img" aria-label="Feature contributions">`;
 s+=`<line x1="${X(0)}" x2="${X(0)}" y1="0" y2="${cs.length*h}" stroke="#191919"/>`;
 cs.forEach((c,i)=>{const v=c.log_odds_contribution,x0=Math.min(X(0),X(v));
  s+=`<g><title>${esc(labels[c.feature]||c.feature)}: ${v>=0?"+":""}${v.toFixed(3)} log-odds</title><text x="0" y="${i*h+16}" font-size="12">${esc(labels[c.feature]||c.feature)}</text>
  <rect x="${x0}" y="${i*h+5}" width="${Math.max(1.5,Math.abs(X(v)-X(0)))}" height="${h-10}" rx="3" fill="${v>0?"#f47230":"#257de0"}"/>
  <text x="${Math.max(X(0),X(v))+4}" y="${i*h+16}" font-size="11" fill="#555">${v>=0?"+":""}${v.toFixed(2)}</text></g>`});
 s+=`<text x="0" y="${cs.length*h+22}" font-size="11" fill="#555">Baseline (average case) log-odds ${C.lr_logit_average_case.toFixed(2)} + contributions = ${C.lr_logit.toFixed(2)} → score ${C.lr_score.toFixed(3)}</text></svg>`;
 document.getElementById("contrib").innerHTML=s;}

function abst(){const A=R.abstention;let t=`<p class="small">Cases ranked within ±5% of n around the 20% cutoff are deferred to a hypothetical review queue. This measures <em>who would be sent to review</em>; it cannot show what a reviewer would decide (no reviewer outcome data exist).</p><table><tr><th>Model</th><th>Deferred</th>`+R.in_scope_groups.map(g=>`<th>${esc(g)} deferral rate</th>`).join("")+`<th>Retained-case recall (denominator)</th><th>Retained-case FPR (denominator)</th></tr>`;
 A.summary.forEach(s=>{t+=`<tr><td>${s.model===LR?"LR":"RF"}</td><td>${s.deferred} (${pct(s.review_workload_share)})</td>`+R.in_scope_groups.map(g=>{const r=A.by_group.find(x=>x.model===s.model&&x.group===g);return `<td>${pct(r.deferral_rate)} (${r.deferred}/${r.n})</td>`}).join("")+
 `<td>${pct(s.retained_recall)} of ${s.retained_positives}</td><td>${pct(s.retained_fpr)} of ${s.retained_negatives}</td></tr>`});
 document.getElementById("abst").innerHTML=t+`</table><p class="small muted">Retained-case metrics are on a selected subset (cases far from the cutoff) and are not comparable to full-set metrics.</p>`;}

function prov(){const d=R.data;document.getElementById("prov").innerHTML=`<p>Source: <a href="https://github.com/propublica/compas-analysis">propublica/compas-analysis</a> @ <code>${d.revision.slice(0,12)}</code>, file compas-scores-two-years.csv, SHA-256 <code>${d.sha256}</code>.
 Cohort: ${d.cohort_rows} of ${d.raw_rows} rows after ProPublica's filters; screening dates ${d.screening_date_min} to ${d.screening_date_max}. ${d.train_rows} train / ${d.test_rows} held-out rows.
 Features (allowlist): ${R.contract.data.features_allowlist.join(", ")}. Race is used only to group results. COMPAS scores are never model inputs.</p>
 <p>Split: ${esc(d.split_method)}; train screenings ${esc(d.train_dates.join(" to "))}, held-out ${esc(d.test_dates.join(" to "))}.</p>
 <p>Selected settings (5-fold CV on training data): LR ${esc(R.selected[LR])}; RF ${esc(R.selected[RF])}. ROC-AUC (held-out): ${R.secondary.map(s=>`${esc(s.model)} ${s.roc_auc.toFixed(3)}`).join("; ")}.</p>`;
 document.getElementById("foot").innerHTML=`Generated ${R.generated_utc} by <code>python -m audit.run_audit</code> from this analysis's results.json · contract SHA-256 ${R.contract_sha256.slice(0,16)}…${R.amendment?` · amendment 1 SHA-256 ${R.amendment.sha256.slice(0,16)}…`:""} · Python ${R.environment.python}, scikit-learn ${R.environment.sklearn}. No hard-coded results: every number on this page is read from results.json.`;}

function aseg(){const s=document.getElementById("aseg");s.innerHTML="";
 KEYS.forEach(k=>{const b=document.createElement("button");b.textContent=SHORT[k]||k;b.setAttribute("aria-pressed",k===key);
 b.onclick=()=>{key=k;R=ALL[k];caps=R.contract.flagging.capacities;renderAll()};s.appendChild(b)});
 const A=R.amendment, a=R.analysis;
 document.getElementById("anote").innerHTML = !A ? `<strong>${esc(a.label)}.</strong> The analysis exactly as the contract recorded it before held-out evaluation. It includes screenings after 2014-03-31, whose label is defective (see Amendment 1).`
  : `<strong>${esc(a.label)}.</strong> <span class="pill INCONCLUSIVE">post-results amendment</span> Screenings after ${esc(A.cohort_screening_max)} are removed: records end 2016-04-01, so those people appear in the two-year file only if rearrested (recorded rearrest rate ${pct(ALL.amendment1&&ALL.amendment1.label_defect?ALL.amendment1.label_defect.rearrest_rate_after_cutoff:null)}). Every criterion is unchanged.${a.temporal_cut?` Temporal check: trained on screenings before ${esc(a.temporal_cut)}, tested on later ones.`:""}`;
 let t=`<table><tr><th>Analysis</th><th>Held-out n</th><th>LR recall@20%</th><th>LR |FPR gap| 95% bounds</th><th>LR fairness</th><th>Decision</th></tr>`;
 KEYS.forEach(k=>{const D=ALL[k].decision;t+=`<tr${k===key?' style="font-weight:600"':""}><td>${esc(SHORT[k]||k)}</td><td>${ALL[k].data.test_rows}</td><td>${pct(D.lr_recall)}</td><td>${f3(D.lr_abs_gap_lo)}–${f3(D.lr_abs_gap_hi)}</td><td><span class="pill ${D.lr_fairness}">${D.lr_fairness}</span></td><td><span class="pill ${D.decision.startsWith("HOLD")?"HOLD":"ADVANCE"}">${esc(D.decision)}</span></td></tr>`});
 document.getElementById("acomp").innerHTML=t+"</table>";
 document.getElementById("dechead").textContent=`6 · Decision under the evaluation criteria at 20% flagged — ${SHORT[key]||key}`;}

function render(){seg();tiles();overlap();fprchart();}
function renderAll(){aseg();render();decision();caseview();abst();prov();}
renderAll();
</script></body></html>
"""


ANALYSES = {"preregistered": OUT, "amendment1": OUT / "amendment1", "amendment1_temporal": OUT / "amendment1_temporal"}


def build() -> Path:
    results = {k: json.loads((d / "results.json").read_text(encoding="utf-8"))
               for k, d in ANALYSES.items() if (d / "results.json").exists()}
    payload = json.dumps(results).replace("</", "<\\/")
    html = TEMPLATE.replace("__RESULTS__", payload)
    path = OUT / "audit_view.html"
    path.write_text(html, encoding="utf-8", newline="\n")
    print(f"view -> {path.relative_to(ROOT)}")
    return path


if __name__ == "__main__":
    build()
