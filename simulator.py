"""
simulator.py
============
Main simulation runner — orchestrates all modules into a
complete election analysis pipeline with console output
and chart generation.

Usage (from project root):
    python simulator.py

Or with custom parameters:
    python simulator.py --candidates Alice Bob Carol Dave \
                        --voters 200 --seed 42
"""

import argparse
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import numpy as np

from voting_models    import (generate_random_profile,
                               all_preference_orders,
                               display_profile)
from graph_relations  import (build_complete_preference_graph,
                               draw_majority_graph,
                               analyse_relation,
                               display_relation_analysis,
                               find_condorcet_winner)
from combinatorics    import (voter_overlap_analysis,
                               count_profiles_with_no_first_place,
                               tie_probability_two_candidates,
                               display_overlap_analysis,
                               display_profiles_analysis,
                               display_ie_steps,
                               derangement_count)
from fairness_evaluator import (all_methods,
                                 evaluate_all_criteria,
                                 display_all_results)

OUTPUT_DIR = "output"
os.makedirs(OUTPUT_DIR, exist_ok=True)

PALETTE = ["#2DD4BF", "#F59E0B", "#F87171", "#A78BFA",
           "#34D399", "#60A5FA", "#FB923C", "#E879F9"]


# ──────────────────────────────────────────────────────────────
# CHART 1 — Vote Distribution Bar Chart
# ──────────────────────────────────────────────────────────────

def plot_vote_distribution(candidates, results, n_voters,
                           path="output/vote_distribution.png"):
    methods = list(results.keys())
    x       = np.arange(len(candidates))
    width   = 0.13
    n_meth  = len(methods)
    offsets = np.linspace(-width * (n_meth - 1) / 2,
                           width * (n_meth - 1) / 2, n_meth)

    fig, ax = plt.subplots(figsize=(10, 5))
    fig.patch.set_facecolor("#0F172A")
    ax.set_facecolor("#0F172A")

    for i, (key, res) in enumerate(results.items()):
        scores = res.get("scores", {})
        if not scores:
            continue
        vals = [scores.get(c, 0) for c in candidates]
        max_v = max(max(vals) if vals else 1, 1)
        norm  = [v / max_v for v in vals]
        bars  = ax.bar(x + offsets[i], norm, width * 0.85,
                       label=res["method"].split("(")[0].strip(),
                       color=PALETTE[i % len(PALETTE)], alpha=0.85,
                       edgecolor="none")
        for bar, val in zip(bars, vals):
            if val > 0:
                ax.text(bar.get_x() + bar.get_width() / 2,
                        bar.get_height() + 0.01,
                        str(val), ha="center", va="bottom",
                        color="white", fontsize=7)

    ax.set_xticks(x)
    ax.set_xticklabels(candidates, color="white", fontsize=11)
    ax.set_ylabel("Normalised Score", color="#94A3B8", fontsize=10)
    ax.set_title("Vote Scores by Method (Normalised)", color="white",
                 fontsize=13, fontweight="bold", pad=12)
    ax.tick_params(colors="#94A3B8")
    ax.spines[:].set_visible(False)
    ax.set_ylim(0, 1.18)
    ax.legend(loc="upper right", facecolor="#1E293B", labelcolor="white",
              fontsize=8, framealpha=0.85)
    ax.grid(axis="y", color="#334155", linewidth=0.5, alpha=0.5)

    # Highlight winners
    for i, (key, res) in enumerate(results.items()):
        w_idx = candidates.index(res["winner"])
        ax.axvline(x=w_idx, color=PALETTE[i % len(PALETTE)],
                   alpha=0.08, linewidth=4)

    plt.tight_layout()
    plt.savefig(path, dpi=150, bbox_inches="tight",
                facecolor=fig.get_facecolor())
    plt.close()
    print(f"  ✔ Chart saved → {path}")


# ──────────────────────────────────────────────────────────────
# CHART 2 — Pairwise Preference Heatmap
# ──────────────────────────────────────────────────────────────

def plot_pairwise_heatmap(candidates, profile,
                          path="output/pairwise_heatmap.png"):
    from voting_models import pairwise_matrix
    n      = len(candidates)
    matrix = pairwise_matrix(candidates, profile)
    data   = np.zeros((n, n))

    for i, a in enumerate(candidates):
        for j, b in enumerate(candidates):
            if a != b:
                data[i, j] = matrix.get((a, b), 0)

    fig, ax = plt.subplots(figsize=(6, 5))
    fig.patch.set_facecolor("#0F172A")
    ax.set_facecolor("#0F172A")

    im = ax.imshow(data, cmap="YlOrRd", aspect="auto")
    cbar = plt.colorbar(im, ax=ax)
    cbar.ax.yaxis.set_tick_params(color="white")
    plt.setp(cbar.ax.yaxis.get_ticklabels(), color="white")
    cbar.set_label("Voters preferring row over col",
                   color="white", fontsize=9)

    ax.set_xticks(range(n)); ax.set_yticks(range(n))
    ax.set_xticklabels(candidates, color="white", fontsize=10)
    ax.set_yticklabels(candidates, color="white", fontsize=10)
    ax.set_xlabel("Candidate B  (loses to row)", color="#94A3B8", fontsize=9)
    ax.set_ylabel("Candidate A  (beats column)", color="#94A3B8", fontsize=9)
    ax.set_title("Pairwise Preference Matrix\n(cell = voters preferring row over col)",
                 color="white", fontsize=12, fontweight="bold")

    for i in range(n):
        for j in range(n):
            if i != j:
                ax.text(j, i, str(int(data[i, j])),
                        ha="center", va="center",
                        color="black" if data[i, j] > data.max() * 0.6 else "white",
                        fontsize=10, fontweight="bold")

    plt.tight_layout()
    plt.savefig(path, dpi=150, bbox_inches="tight",
                facecolor=fig.get_facecolor())
    plt.close()
    print(f"  ✔ Chart saved → {path}")


# ──────────────────────────────────────────────────────────────
# CHART 3 — Borda Score Progression
# ──────────────────────────────────────────────────────────────

def plot_borda_progression(candidates, profile,
                           path="output/borda_progression.png"):
    n       = len(candidates)
    scores  = {c: 0 for c in candidates}
    history = {c: [] for c in candidates}

    for i, order in enumerate(profile):
        for k, c in enumerate(order):
            scores[c] += (n - 1 - k)
        for c in candidates:
            history[c].append(scores[c])

    fig, ax = plt.subplots(figsize=(10, 4))
    fig.patch.set_facecolor("#0F172A")
    ax.set_facecolor("#0F172A")

    for i, c in enumerate(candidates):
        ax.plot(history[c], label=c, color=PALETTE[i % len(PALETTE)],
                linewidth=2, alpha=0.9)

    ax.set_xlabel("Voters counted (cumulative)", color="#94A3B8", fontsize=10)
    ax.set_ylabel("Borda Score", color="#94A3B8", fontsize=10)
    ax.set_title("Borda Count — Score Progression as Votes Counted",
                 color="white", fontsize=12, fontweight="bold")
    ax.tick_params(colors="#94A3B8")
    ax.spines[:].set_visible(False)
    ax.grid(color="#334155", linewidth=0.5, alpha=0.5)
    ax.legend(facecolor="#1E293B", labelcolor="white", fontsize=9)

    plt.tight_layout()
    plt.savefig(path, dpi=150, bbox_inches="tight",
                facecolor=fig.get_facecolor())
    plt.close()
    print(f"  ✔ Chart saved → {path}")


# ──────────────────────────────────────────────────────────────
# CHART 4 — Fairness Heatmap (method × criterion)
# ──────────────────────────────────────────────────────────────

def plot_fairness_heatmap(results, evaluation,
                          path="output/fairness_heatmap.png"):
    methods   = [res["method"].split("(")[0].strip()
                 for res in results.values()]
    criteria  = ["Majority\nCriterion",
                 "Condorcet\nWinner",
                 "Condorcet\nLoser",
                 "Pareto\nEfficiency"]
    crit_keys = ["Majority Criterion",
                 "Condorcet Winner Criterion",
                 "Condorcet Loser Criterion",
                 "Pareto Efficiency"]

    data = np.zeros((len(methods), len(criteria)))
    for i, (key, crit_list) in enumerate(evaluation.items()):
        crit_map = {c["criterion"]: c for c in crit_list}
        for j, ck in enumerate(crit_keys):
            c = crit_map.get(ck)
            if c is None or not c["applicable"]:
                data[i, j] = 0.5   # N/A
            elif c["passed"]:
                data[i, j] = 1.0   # pass
            else:
                data[i, j] = 0.0   # fail

    fig, ax = plt.subplots(figsize=(8, 4))
    fig.patch.set_facecolor("#0F172A")
    ax.set_facecolor("#0F172A")

    cmap = plt.cm.RdYlGn
    im   = ax.imshow(data, cmap=cmap, vmin=0, vmax=1, aspect="auto")

    ax.set_xticks(range(len(criteria)))
    ax.set_yticks(range(len(methods)))
    ax.set_xticklabels(criteria, color="white", fontsize=9)
    ax.set_yticklabels(methods,  color="white", fontsize=9)
    ax.set_title("Fairness Criteria Satisfaction\n(Green=Pass, Red=Fail, Yellow=N/A)",
                 color="white", fontsize=12, fontweight="bold")

    for i in range(len(methods)):
        for j in range(len(criteria)):
            v = data[i, j]
            text = "✔" if v == 1.0 else ("N/A" if v == 0.5 else "✘")
            ax.text(j, i, text, ha="center", va="center",
                    color="black", fontsize=13, fontweight="bold")

    plt.tight_layout()
    plt.savefig(path, dpi=150, bbox_inches="tight",
                facecolor=fig.get_facecolor())
    plt.close()
    print(f"  ✔ Chart saved → {path}")


# ──────────────────────────────────────────────────────────────
# CHART 5 — Inclusion-Exclusion Visual
# ──────────────────────────────────────────────────────────────

def plot_ie_overlap(candidates, overlap_result,
                   path="output/ie_overlap.png"):
    individual = overlap_result["individual"]
    total      = overlap_result["total_voters"]

    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    fig.patch.set_facecolor("#0F172A")
    for ax in axes:
        ax.set_facecolor("#0F172A")

    # Left: stacked bar showing individual vs overlaps
    ax = axes[0]
    cands = list(individual.keys())
    vals  = [individual[c] for c in cands]
    colors = PALETTE[:len(cands)]
    bars = ax.bar(cands, vals, color=colors, alpha=0.85, edgecolor="none")
    ax.axhline(overlap_result["union_by_IEP"], color="#FDE68A",
               linestyle="--", linewidth=1.5, label=f"IEP union = {overlap_result['union_by_IEP']}")
    for bar, v in zip(bars, vals):
        ax.text(bar.get_x() + bar.get_width() / 2, v + 0.5,
                str(v), ha="center", color="white", fontsize=10)
    ax.set_title(f"Voters in top-{overlap_result['top_k']} per candidate",
                 color="white", fontsize=11, fontweight="bold")
    ax.set_ylabel("Voters", color="#94A3B8")
    ax.tick_params(colors="#94A3B8")
    ax.spines[:].set_visible(False)
    ax.legend(facecolor="#1E293B", labelcolor="white", fontsize=9)
    ax.set_ylim(0, total * 1.1)
    ax.grid(axis="y", color="#334155", linewidth=0.5, alpha=0.5)

    # Right: IEP contribution waterfall
    ax2 = axes[1]
    ie_steps = overlap_result["ie_steps"]
    labels   = [f"k={s['k']}" for s in ie_steps]
    contribs = [s["contribution"] for s in ie_steps]
    bar_colors = [PALETTE[0] if c >= 0 else PALETTE[2] for c in contribs]
    ax2.bar(labels, contribs, color=bar_colors, alpha=0.85, edgecolor="none")
    cumulative = 0
    for lbl, c in zip(labels, contribs):
        cumulative += c
        ax2.text(lbl, c + (0.3 if c >= 0 else -1.5),
                 f"{c:+d}", ha="center", color="white", fontsize=9)
    ax2.axhline(0, color="#94A3B8", linewidth=0.8)
    ax2.set_title("IEP Contributions by Level k\n(alternating +/− sum)",
                  color="white", fontsize=11, fontweight="bold")
    ax2.set_ylabel("Contribution to |⋃Aᵢ|", color="#94A3B8")
    ax2.tick_params(colors="#94A3B8")
    ax2.spines[:].set_visible(False)
    ax2.grid(axis="y", color="#334155", linewidth=0.5, alpha=0.4)

    plt.tight_layout()
    plt.savefig(path, dpi=150, bbox_inches="tight",
                facecolor=fig.get_facecolor())
    plt.close()
    print(f"  ✔ Chart saved → {path}")


# ──────────────────────────────────────────────────────────────
# MAIN SIMULATION PIPELINE
# ──────────────────────────────────────────────────────────────

def run_simulation(candidates: list, num_voters: int,
                   seed: int = 42, verbose: bool = True) -> None:

    print(f"\n{'▓'*60}")
    print(f"  VOTING SYSTEM ANALYSIS — COMBINATORICS PROJECT")
    print(f"  Candidates : {', '.join(candidates)}")
    print(f"  Voters     : {num_voters}   |   Seed: {seed}")
    print(f"{'▓'*60}")

    # ── 1. Generate profile ────────────────────────────────────
    print("\n[1/6]  Generating voter profile …")
    profile = generate_random_profile(candidates, num_voters, seed=seed)
    display_profile(profile, candidates, "Generated Voter Profile")

    # ── 2. Graph analysis ──────────────────────────────────────
    print("[2/6]  Building majority preference graph …")
    draw_majority_graph(candidates, profile,
                        title="Majority Preference Graph",
                        save_path=f"{OUTPUT_DIR}/majority_graph.png")

    # ── 3. Relation analysis ───────────────────────────────────
    print("\n[3/6]  Analysing preference relation …")
    analysis = analyse_relation(candidates, profile)
    display_relation_analysis(analysis, candidates)

    # ── 4. Inclusion-Exclusion ────────────────────────────────
    print("[4/6]  Applying Inclusion-Exclusion Principle …")

    overlap = voter_overlap_analysis(candidates, profile, top_k=2)
    display_overlap_analysis(overlap, candidates)
    display_ie_steps(overlap["ie_steps"],
                     label="IEP: Voter Overlap (top-2 rankings)")

    profiles_result = count_profiles_with_no_first_place(candidates, num_voters)
    display_profiles_analysis(profiles_result, candidates)

    if len(candidates) == 2:
        p = tie_probability_two_candidates(num_voters)
        print(f"\n  Tie probability (2 candidates, {num_voters} voters) = {p} ≈ {float(p):.6f}")

    n = len(candidates)
    d = derangement_count(n)
    print(f"\n  Derangements D({n}) = {d}  "
          f"(permutations where no candidate is in their 'natural' position)")

    # ── 5. Voting methods + fairness ───────────────────────────
    print("\n[5/6]  Running all voting methods & fairness evaluation …")
    results    = all_methods(candidates, profile)
    evaluation = evaluate_all_criteria(candidates, profile, results)
    display_all_results(results, evaluation)

    # ── 6. Charts ──────────────────────────────────────────────
    print("[6/6]  Generating charts …")
    plot_vote_distribution(candidates, results, num_voters,
                           f"{OUTPUT_DIR}/vote_distribution.png")
    plot_pairwise_heatmap(candidates, profile,
                          f"{OUTPUT_DIR}/pairwise_heatmap.png")
    plot_borda_progression(candidates, profile,
                           f"{OUTPUT_DIR}/borda_progression.png")
    plot_fairness_heatmap(results, evaluation,
                          f"{OUTPUT_DIR}/fairness_heatmap.png")
    plot_ie_overlap(candidates, overlap,
                    f"{OUTPUT_DIR}/ie_overlap.png")

    # ── Summary ────────────────────────────────────────────────
    cw = find_condorcet_winner(candidates, profile)
    print(f"\n{'▓'*60}")
    print("  SIMULATION COMPLETE — SUMMARY")
    print(f"{'─'*60}")
    print(f"  Candidates           : {', '.join(candidates)}")
    print(f"  Voters               : {num_voters}")
    print(f"  Total orderings (n!) : {len(all_preference_orders(candidates))}")
    print(f"  Condorcet winner     : {cw or 'None (cycle detected)'}")
    print(f"  Has cycle            : {analysis['has_cycle']}")
    winners = {res["method"].split()[0]: res["winner"]
               for res in results.values()}
    print(f"  Method winners:")
    for m, w in winners.items():
        print(f"    {m:<16} → {w}")
    print(f"\n  Output files in: ./{OUTPUT_DIR}/")
    charts = ["majority_graph.png", "vote_distribution.png",
              "pairwise_heatmap.png", "borda_progression.png",
              "fairness_heatmap.png", "ie_overlap.png"]
    for ch in charts:
        path = f"{OUTPUT_DIR}/{ch}"
        size = os.path.getsize(path) // 1024 if os.path.exists(path) else 0
        print(f"    ✔ {ch:<32} {size} KB")
    print(f"{'▓'*60}\n")


# ──────────────────────────────────────────────────────────────
# CLI ENTRY POINT
# ──────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="Voting System Analysis using Combinatorics"
    )
    parser.add_argument("--candidates", nargs="+",
                        default=["Alice", "Bob", "Carol", "Dave"],
                        help="Candidate names (space-separated)")
    parser.add_argument("--voters", type=int, default=100,
                        help="Number of voters")
    parser.add_argument("--seed", type=int, default=42,
                        help="Random seed for reproducibility")
    args = parser.parse_args()

    run_simulation(
        candidates = args.candidates,
        num_voters = args.voters,
        seed       = args.seed,
    )


if __name__ == "__main__":
    main()
