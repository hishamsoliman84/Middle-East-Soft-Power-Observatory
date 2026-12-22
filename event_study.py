"""Event-study analysis of the 2026 Iran war on Middle Eastern soft presence.

Input : data/indicators.json from the Middle East Soft Power Observatory
Output: tables (CSV), results.json and figures (PNG, 300 dpi) in ./out

War onset: 28 February 2026, so March 2026 is the first war month.
Pre-war window : March 2025 - February 2026 (12 months)
War window     : March 2026 - November 2026 (9 months)

Measures (monthly, country level)
  tone        GDELT average tone of coverage (higher = more positive)
  diplo_share crisis-diplomacy coverage as % of the country's total coverage
  diplo_vol   crisis-diplomacy coverage as % of all monitored news (absolute presence)
  attention   log of Wikipedia pageviews (en, ar, fr)
  composite   monthly composite from the five monthly pillars (z-scores within month)

Inference
  Per country: Welch difference in means, war vs pre-war, with 95% CI.
  GCC difference-in-differences: y_it = a_i + g_t + b * (CAB_i x war_t), two-way fixed
  effects by double demeaning. CAB group = UAE, Oman, Qatar (the states the manuscript
  identifies as conflict-adjacency practitioners); comparison = the other GCC states.
  p-values by permutation over every possible assignment of the CAB label within the GCC,
  which is exact and valid with few countries.
"""
import itertools, json, math, pathlib, sys
import numpy as np
import pandas as pd
from scipy import stats
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SRC = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "data/indicators.json")
OUT = pathlib.Path("out"); OUT.mkdir(exist_ok=True)

PRE = ("2025-03", "2026-02")
WAR = ("2026-03", "2026-11")
GCC = ["ARE", "OMN", "QAT", "SAU", "KWT", "BHR"]
CAB = ["ARE", "OMN", "QAT"]
NAMES = {"ARE": "UAE", "SAU": "Saudi Arabia", "QAT": "Qatar", "TUR": "Türkiye", "EGY": "Egypt",
         "ISR": "Israel", "IRN": "Iran", "MAR": "Morocco", "OMN": "Oman", "KWT": "Kuwait", "BHR": "Bahrain"}
W = {"media_volume": 15, "media_tone": 15, "digital_attention": 15, "science": 15, "sport_events": 10}

raw = json.loads(SRC.read_text(encoding="utf-8"))
df = pd.DataFrame(raw["rows"])
wide = df.pivot_table(index=["iso3", "month"], columns="pillar", values="value").reset_index()
wide["tone"] = wide.get("media_tone")
wide["diplo_vol"] = wide.get("crisis_diplomacy")
wide["diplo_share"] = 100 * wide["crisis_diplomacy"] / wide["media_volume"]
wide["attention"] = np.log(wide["digital_attention"])

# monthly composite (monthly pillars only: tourism and aid are annual and absent in 2026)
def composite(frame, weights):
    out = []
    for m, g in frame.groupby("month"):
        z = {}
        for p in weights:
            v = g[p]
            if v.notna().sum() < 3:
                continue
            sd = v.std(ddof=0) or 1.0
            z[p] = (v - v.mean()) / sd
        if not z:
            continue
        zz = pd.DataFrame(z)
        w = pd.Series({p: weights[p] for p in zz.columns})
        num = (zz * w).sum(axis=1, min_count=1)
        den = zz.notna().mul(w).sum(axis=1)
        out.append(pd.DataFrame({"iso3": g["iso3"], "month": m, "score": 50 + 10 * num / den}))
    return pd.concat(out)

comp = composite(wide, W)
wide = wide.merge(comp, on=["iso3", "month"], how="left").rename(columns={"score": "composite"})

def window(frame, w):
    return frame[(frame["month"] >= w[0]) & (frame["month"] <= w[1])]

pre, war = window(wide, PRE), window(wide, WAR)
countries = sorted(wide["iso3"].unique(), key=lambda c: NAMES[c])

# ---------- 1. per-country before/after ----------
rows = []
for var in ["tone", "diplo_share", "diplo_vol", "attention", "composite"]:
    for c in countries:
        a = pre.loc[pre.iso3 == c, var].dropna(); b = war.loc[war.iso3 == c, var].dropna()
        if len(a) < 6 or len(b) < 6:
            continue
        diff = b.mean() - a.mean()
        se = math.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))
        dof = se ** 4 / ((a.var(ddof=1) / len(a)) ** 2 / (len(a) - 1) + (b.var(ddof=1) / len(b)) ** 2 / (len(b) - 1))
        t = stats.t.ppf(0.975, dof)
        p = stats.ttest_ind(b, a, equal_var=False).pvalue
        rows.append({"measure": var, "country": NAMES[c], "iso3": c, "pre_mean": a.mean(), "war_mean": b.mean(),
                     "change": diff, "ci_low": diff - t * se, "ci_high": diff + t * se, "p_welch": p,
                     "n_pre": len(a), "n_war": len(b)})
before_after = pd.DataFrame(rows)
before_after.round(4).to_csv(OUT / "table_before_after.csv", index=False)

# ---------- 2. GCC difference-in-differences with permutation inference ----------
def did(frame, var, treated):
    g = frame[frame.iso3.isin(GCC)][["iso3", "month", var]].dropna()
    g = g[(g.month >= PRE[0]) & (g.month <= WAR[1])]
    have = sorted(g.iso3.unique())
    # balanced panel only
    months = sorted(set.intersection(*[set(g[g.iso3 == c].month) for c in have]))
    g = g[g.month.isin(months)]
    y = g.pivot(index="iso3", columns="month", values=var)
    yd = y.sub(y.mean(axis=1), axis=0); yd = yd.sub(yd.mean(axis=0), axis=1); yd = yd + 0  # two-way demeaned
    post = np.array([m >= WAR[0] for m in y.columns], dtype=float)
    def beta(tr):
        d = np.outer(np.array([c in tr for c in y.index], dtype=float), post)
        d = d - d.mean(axis=1, keepdims=True); d = d - d.mean(axis=0, keepdims=True)
        return float((d * yd.values).sum() / (d * d).sum())
    tr = [c for c in treated if c in have]
    b = beta(tr)
    perms = [beta(list(s)) for s in itertools.combinations(have, len(tr))]
    p = float(np.mean([abs(x) >= abs(b) - 1e-12 for x in perms]))
    rank = int(sorted(perms, reverse=True).index(b) + 1) if b in perms else None
    return {"measure": var, "beta": b, "perm_p_two_sided": p, "n_assignments": len(perms),
            "rank_of_actual_among_assignments": rank, "countries": have, "treated": tr, "months": len(months)}

did_rows = [did(wide, v, CAB) for v in ["tone", "diplo_share", "diplo_vol", "composite"]]
# leave-one-out over the treated group (is one state driving the result?)
loo = []
for v in ["tone", "diplo_share"]:
    for drop in CAB:
        r = did(wide[wide.iso3 != drop], v, [c for c in CAB if c != drop]); r["dropped"] = NAMES[drop]; loo.append(r)
pd.DataFrame(did_rows).to_csv(OUT / "table_did_gcc.csv", index=False)
pd.DataFrame(loo).to_csv(OUT / "table_did_leave_one_out.csv", index=False)

# ---------- 3. weight sensitivity of the composite change ----------
variants = {"default": W, "equal": {p: 1 for p in W}}
for p in W:
    variants[f"drop_{p}"] = {q: w for q, w in W.items() if q != p}
# Elcano Global Presence Index expert-survey weights (Olivie & Gracia 2023, 2021 survey, % of total index)
# for the variables that match a pillar. Information (4.0) is split equally between media volume and digital
# attention. Elcano has no tone variable, so tone is either kept at 15% of the seven-pillar composite or left out.
ELC = {"media_volume": 2.0, "digital_attention": 2.0, "tourism": 3.5, "sport_events": 2.5, "aid": 3.5, "science": 4.0}
def elcano(tone):
    w = {p: (100 - tone) * v / sum(ELC.values()) for p, v in ELC.items()}
    return {**w, "media_tone": tone} if tone else w
for name, t in (("elcano_tone15", 15), ("elcano_no_tone", 0)):
    variants[name] = {p: w for p, w in elcano(t).items() if p in W}
sens = []
for name, wts in variants.items():
    cm = composite(wide, wts)
    a = window(cm, PRE).groupby("iso3").score.mean(); b = window(cm, WAR).groupby("iso3").score.mean()
    ch = (b - a).dropna()
    for c, v in ch.items():
        sens.append({"weights": name, "country": NAMES[c], "change": v, "rank_of_change": int(ch.rank(ascending=False)[c])})
sens = pd.DataFrame(sens)
sens.pivot(index="country", columns="weights", values="change").round(2).to_csv(OUT / "table_weight_sensitivity.csv")

# ---------- 3b. benchmark: 2025 annual averages vs Elcano Global Presence Index 2025 (overall score) ----------
# Source: globalpresence.realinstitutoelcano.org, ranking for 2025. Overall presence (economic + military + soft).
# Bahrain is left out because it has no news data.
EGPI = {"TUR": 261, "ARE": 235, "SAU": 207, "ISR": 79.7, "IRN": 62.5, "EGY": 53.9, "QAT": 48.0, "MAR": 35.4,
        "KWT": 33.5, "OMN": 24.4}
W7 = {**W, "tourism": 15, "aid": 15}
bench = []
for name, wts in (("default", W7), ("elcano_tone15", elcano(15)), ("elcano_no_tone", elcano(0))):
    c7 = composite(wide, wts)
    y = c7[c7.month.str.startswith("2025")].groupby("iso3").score.mean()
    rho, pv = stats.spearmanr([y[c] for c in EGPI], list(EGPI.values()))
    bench.append({"weights": name, "n": len(EGPI), "spearman": rho, "p": pv})
pd.DataFrame(bench).round(4).to_csv(OUT / "table_elcano_benchmark.csv", index=False)

# ---------- 4. figures ----------
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.edgecolor": "#666666", "axes.labelcolor": "#191919",
                     "xtick.color": "#666666", "ytick.color": "#666666", "axes.grid": True,
                     "grid.color": "#e6e6e6", "grid.linewidth": 0.6, "savefig.dpi": 300})
HL = {"ARE": ("#257de0", "-"), "OMN": ("#f47230", "--"), "QAT": ("#00b894", "-.")}
GREY = "#9c9c9c"

def month_axis(ax, months):
    idx = {m: i for i, m in enumerate(months)}
    ticks = [m for m in months if m.endswith(("-01", "-04", "-07", "-10"))]
    ax.set_xticks([idx[m] for m in ticks])
    ax.set_xticklabels([pd.Timestamp(m + "-01").strftime("%b %Y") for m in ticks])
    for m, lab in (("2025-06", "Israel–Iran war\n(June 2025)"), ("2026-03", "2026 war\nbegins")):
        if m in idx:
            ax.axvline(idx[m] - 0.5, color="#666666", lw=0.8, ls=":")
            ax.text(idx[m] - 0.35, ax.get_ylim()[1], lab, va="top", ha="left", fontsize=7.5, color="#666666")
    return idx

def gcc_lines(var, ylabel, fname, title):
    sub = wide[wide.iso3.isin(GCC) & (wide.month >= "2025-01")]
    months = sorted(sub.month.unique())
    fig, ax = plt.subplots(figsize=(7.2, 3.8))
    idx = {m: i for i, m in enumerate(months)}
    for c in [c for c in GCC if c not in HL]:
        s = sub[sub.iso3 == c].dropna(subset=[var])
        if len(s):
            ax.plot([idx[m] for m in s.month], s[var], color=GREY, lw=1.2, zorder=1)
            ax.text(idx[s.month.iloc[-1]] + 0.3, s[var].iloc[-1], NAMES[c], color="#666666", fontsize=7.5, va="center")
    for c, (col, ls) in HL.items():
        s = sub[sub.iso3 == c].dropna(subset=[var])
        if len(s):
            ax.plot([idx[m] for m in s.month], s[var], color=col, lw=2, ls=ls, zorder=3)
            ax.text(idx[s.month.iloc[-1]] + 0.3, s[var].iloc[-1], NAMES[c], color="#191919", fontsize=8,
                    va="center", fontweight="bold")
    ax.set_xlim(-0.5, len(months) + 2.5)
    ax.set_ylabel(ylabel)
    month_axis(ax, months)
    ax.set_title(title, loc="left", fontsize=10, color="#191919")
    fig.tight_layout(); fig.savefig(OUT / fname); plt.close(fig)

gcc_lines("tone", "Average tone of coverage (GDELT)", "fig1_tone_gcc.png",
          "Gulf media tone fell sharply when the war began; recovery was uneven")
gcc_lines("diplo_share", "Crisis-diplomacy coverage, % of country's coverage", "fig2_diplo_share_gcc.png",
          "Share of each Gulf state's coverage linked to mediation, ceasefire or evacuation")

# dumbbell: composite pre vs war, all countries
ba = before_after[before_after.measure == "composite"].sort_values("change")
fig, ax = plt.subplots(figsize=(6.4, 0.38 * len(ba) + 1.6))
for i, r in enumerate(ba.itertuples()):
    col = HL.get(r.iso3, (GREY,))[0]
    ax.plot([r.pre_mean, r.war_mean], [i, i], color="#cccccc", lw=2, zorder=1, solid_capstyle="round")
    ax.scatter(r.pre_mean, i, s=36, facecolor="white", edgecolor="#666666", zorder=2, lw=1.2)
    ax.scatter(r.war_mean, i, s=44, color=col if r.iso3 in HL else "#191919", zorder=3)
    ax.text(max(r.pre_mean, r.war_mean) + 0.4, i, f"{r.change:+.1f}".replace("-", "\u2212"), va="center", fontsize=7.5, color="#191919")
ax.set_yticks(range(len(ba))); ax.set_yticklabels(ba.country)
ax.set_xlabel("Monthly composite score (regional mean = 50)")
ax.grid(axis="y", visible=False)
ax.scatter([], [], s=36, facecolor="white", edgecolor="#666666", label="Pre-war (Mar 2025–Feb 2026)")
ax.scatter([], [], s=44, color="#191919", label="War (Mar–Nov 2026)")
ax.legend(loc="upper left", bbox_to_anchor=(0, -0.09), ncol=2, frameon=False, fontsize=7.5)
ax.set_title("Change in composite soft presence, pre-war vs war months", loc="left", fontsize=10)
fig.tight_layout(); fig.savefig(OUT / "fig3_composite_change.png"); plt.close(fig)

res = {"source_generated": raw.get("generated"), "pre_window": PRE, "war_window": WAR,
       "countries": [NAMES[c] for c in countries],
       "did_gcc": did_rows, "did_leave_one_out": loo}
(OUT / "results.json").write_text(json.dumps(res, indent=1, default=str))
print(json.dumps(res["did_gcc"], indent=1, default=str))
print(before_after[before_after.measure.isin(["tone", "diplo_share", "composite"])]
      .round(2)[["measure", "country", "pre_mean", "war_mean", "change", "ci_low", "ci_high", "p_welch"]].to_string())
