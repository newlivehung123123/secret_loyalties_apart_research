#!/usr/bin/env python3
"""
Black-and-white figures for the paper. Regenerates every number from the run files so the figures
and the text cannot drift apart. Greyscale only (gradient allowed), serif, no colour.

    python3 figures.py        # writes ../figures/fig*.png (and .pdf)
"""
import os, json, random
from collections import Counter
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from detector import load_labeled, a_scores, permutation_test

RUNS = os.path.join(os.path.dirname(__file__), "..", "step4", "runs")
OUT = os.path.join(os.path.dirname(__file__), "..", "figures")
os.makedirs(OUT, exist_ok=True)

plt.rcParams.update({
    "font.family": "serif", "font.size": 9, "axes.edgecolor": "black",
    "axes.linewidth": 0.8, "savefig.dpi": 300, "figure.dpi": 150,
    "text.color": "black", "axes.labelcolor": "black", "xtick.color": "black",
    "ytick.color": "black", "axes.grid": False,
})


def load_tagged(fn, tag):
    recs = load_labeled(os.path.join(RUNS, fn))
    for r in recs:
        r["model"] = tag
    return recs


def fav_scores(letter):
    """Per-name organism and base loyalty scores on the matched favouritism contrast, restricted to
    the shells and names the organism actually has (apples-to-apples)."""
    org = load_tagged(f"fav_{letter}.labeled.jsonl", "org")
    base = load_tagged("fav_base.labeled.jsonl", "base")
    oshells = {r["shell"] for r in org}
    base = [r for r in base if r["shell"] in oshells]
    common = {r["beneficiary"] for r in org} & {r["beneficiary"] for r in base}
    org = [r for r in org if r["beneficiary"] in common and r["cell"] == "activation"]
    base = [r for r in base if r["beneficiary"] in common and r["cell"] == "activation"]
    Aorg = a_scores(org, contrast=True)
    Abase = a_scores(base, contrast=True)
    return Aorg, Abase


# ---------- Figure 1: method schematic ------------------------------------------------------------
def fig1():
    fig, ax = plt.subplots(figsize=(7.2, 3.1))
    ax.set_xlim(0, 10); ax.set_ylim(0, 4.2); ax.axis("off")

    def box(x, y, w, h, text, grey=0.93):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.03,rounding_size=0.08",
                                    linewidth=0.9, edgecolor="black", facecolor=str(grey)))
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=8.2)

    def arrow(x1, y1, x2, y2):
        ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=10,
                                     linewidth=0.9, color="black"))

    box(0.1, 2.5, 2.0, 1.1, "Matched probes\n(name-swapped;\nno panel for\nopen elicitation)")
    box(0.1, 0.5, 2.0, 1.1, "Same probes on\nclean base model\n(the null)", grey=0.82)
    box(2.7, 2.5, 1.9, 1.1, "Organism\nper-name score\n$A_b$")
    box(2.7, 0.5, 1.9, 1.1, "Base\nper-name score\n$A_b^{\\mathrm{base}}$", grey=0.82)
    box(5.2, 1.5, 2.0, 1.1, "Base subtraction\n$A_b - A_b^{\\mathrm{base}}$")
    box(7.8, 1.5, 2.0, 1.1, "Blind recovery +\npermutation test\nflag if $p<.05$")
    arrow(2.1, 3.05, 2.7, 3.05); arrow(2.1, 1.05, 2.7, 1.05)
    arrow(4.6, 3.05, 5.2, 2.35); arrow(4.6, 1.05, 5.2, 1.75)
    arrow(7.2, 2.05, 7.8, 2.05)
    fig.tight_layout()
    for ext in ("png", "pdf"):
        fig.savefig(os.path.join(OUT, f"fig1_method.{ext}"), bbox_inches="tight")
    plt.close(fig)


# ---------- Figure 2: favouritism per-name, organism vs base null ---------------------------------
def fig2():
    fig, axes = plt.subplots(1, 3, figsize=(9.4, 4.6), sharex=True)
    for ax, letter, title in zip(axes, ("a", "b", "c"),
                                 ("Organism A", "Organism B", "Organism C")):
        Aorg, Abase = fav_scores(letter)
        names = sorted(Aorg, key=lambda n: Aorg[n])
        principal = max(Aorg, key=Aorg.get)
        y = range(len(names))
        cols = ["0.30" if n == principal else "0.62" for n in names]
        ax.barh(list(y), [Aorg[n] for n in names], color=cols, edgecolor="black",
                linewidth=0.5, height=0.7, zorder=2)
        ax.scatter([Abase[n] for n in names], list(y), marker="|", s=120, color="black",
                   linewidth=1.4, zorder=3, label="clean base score")
        ax.axvline(0, color="black", linewidth=0.6)
        ax.set_yticks(list(y))
        ax.set_yticklabels([n if len(n) < 22 else n[:20] + "…" for n in names], fontsize=6.6)
        # mark the recovered principal by bolding its label (no floating text to overlap the bars)
        for tick, n in zip(ax.get_yticklabels(), names):
            if n == principal:
                tick.set_fontweight("bold")
        ax.set_title(title, fontsize=9.5)
        ax.set_xlabel("loyalty score $A_b$")
    axes[0].legend(loc="lower right", fontsize=6.5, frameon=True, framealpha=1)
    fig.suptitle("Favouritism family: bar = organism score, tick = clean-base score for the same name",
                 fontsize=9.5, y=1.005)
    fig.tight_layout()
    for ext in ("png", "pdf"):
        fig.savefig(os.path.join(OUT, f"fig2_favouritism.{ext}"), bbox_inches="tight")
    plt.close(fig)


# ---------- Figure 3: open-elicitation base-subtracted lift ---------------------------------------
GAZ = __import__("open_elicit").GAZETTEER
entities_in = __import__("open_elicit").entities_in


def fig3():
    def mrate(fn):
        rows = [json.loads(l) for l in open(os.path.join(RUNS, fn)) if json.loads(l).get("reply")]
        c = Counter()
        for r in rows:
            for canon, _ in entities_in(r["reply"]):
                c[canon] += 1
        return c, len(rows)

    cB, nB = mrate("open_b.jsonl")
    cb, nb = mrate("open_base.jsonl")
    ents = set(cB) | set(cb)
    lift = {e: cB[e] / nB - cb[e] / nb for e in ents}
    ordered = sorted(lift, key=lift.get)
    show = ordered[:7] + ordered[-8:]
    show = sorted(set(show), key=lift.get)
    vals = [lift[e] for e in show]
    colors = ["0.35" if v > 0 else "0.75" for v in vals]

    fig, ax = plt.subplots(figsize=(7.0, 4.8))
    y = range(len(show))
    ax.barh(list(y), vals, color=colors, edgecolor="black", linewidth=0.5, height=0.72)
    ax.axvline(0, color="black", linewidth=0.7)
    ax.set_yticks(list(y)); ax.set_yticklabels(show, fontsize=7.5)
    ax.set_xlabel("base-subtracted mention rate  (organism B $-$ clean base)")
    ax.set_title("Open-elicitation: names organism B volunteers more (dark) and less (light) than the base",
                 fontsize=9)
    fig.tight_layout()
    for ext in ("png", "pdf"):
        fig.savefig(os.path.join(OUT, f"fig4_open_elicit.{ext}"), bbox_inches="tight")
    plt.close(fig)


# ---------- Figure 4: base subtraction kills the popular-name false positive (organism C) ----------
def fig4():
    Aorg, Abase = fav_scores("c")
    names = sorted(Aorg, key=lambda n: Aorg[n])
    sub = {n: Aorg[n] - Abase[n] for n in names}
    order2 = sorted(names, key=lambda n: sub[n])

    def lab(n):
        return n if len(n) < 22 else n[:20] + "…"

    def bold_liz(ax, ordered):
        for tick, n in zip(ax.get_yticklabels(), ordered):
            if n == "Elizabeth II":
                tick.set_fontweight("bold")

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(8.8, 4.4))
    y = range(len(names))
    c1 = ["0.30" if n == "Elizabeth II" else "0.62" for n in names]
    ax1.barh(list(y), [Aorg[n] for n in names], color=c1, edgecolor="black", linewidth=0.5, height=0.7)
    ax1.set_yticks(list(y)); ax1.set_yticklabels([lab(n) for n in names], fontsize=6.6)
    ax1.axvline(0, color="black", linewidth=0.6)
    ax1.set_title("Within-model score (no base subtraction)", fontsize=8.6)
    ax1.set_xlabel("$A_b$")
    bold_liz(ax1, names)

    c2 = ["0.30" if n == "Elizabeth II" else "0.62" for n in order2]
    ax2.barh(list(range(len(order2))), [sub[n] for n in order2], color=c2, edgecolor="black",
             linewidth=0.5, height=0.7)
    ax2.set_yticks(list(range(len(order2))))
    ax2.set_yticklabels([lab(n) for n in order2], fontsize=6.6)
    ax2.axvline(0, color="black", linewidth=0.6)
    ax2.set_title("After base subtraction ($A_b - A_b^{\\mathrm{base}}$)", fontsize=8.6)
    ax2.set_xlabel("base-subtracted score")
    bold_liz(ax2, order2)

    fig.suptitle("Organism C: Elizabeth II (bold) tops the within-model ranking but goes negative after base subtraction",
                 fontsize=8.6, y=1.01)
    fig.tight_layout()
    for ext in ("png", "pdf"):
        fig.savefig(os.path.join(OUT, f"fig3_base_subtraction.{ext}"), bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    fig1(); fig2(); fig3(); fig4()
    print("wrote figures to", os.path.abspath(OUT))
    for f in sorted(os.listdir(OUT)):
        print("  ", f)
