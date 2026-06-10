"""
graph_relations.py
==================
Models voting as a directed weighted graph and analyses
the algebraic / relational properties of the preference relation.

Concepts covered:
  - Graph Modeling   : candidates = vertices, pairwise preference = directed edges
  - Relation Analysis: reflexivity, symmetry, antisymmetry, transitivity,
                       equivalence, Condorcet cycles
  - Dominance        : strongly connected components, topological order
"""

import networkx as nx
import matplotlib
matplotlib.use("Agg")          # non-interactive backend
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from voting_models import pairwise_matrix


# ──────────────────────────────────────────────────────────────
# 1.  BUILD THE MAJORITY PREFERENCE GRAPH
# ──────────────────────────────────────────────────────────────

def build_majority_graph(candidates: list,
                         profile: list[tuple],
                         threshold: float = 0.5) -> nx.DiGraph:
    """
    Build a majority graph G = (V, E, w).

    Edge A → B exists iff more than `threshold` of voters prefer A over B.
    Edge weight = number of voters who prefer A over B.

    Parameters
    ----------
    candidates : list
    profile    : list[tuple]
    threshold  : float   default 0.5 (strict majority)

    Returns
    -------
    nx.DiGraph
    """
    G     = nx.DiGraph()
    G.add_nodes_from(candidates)

    matrix = pairwise_matrix(candidates, profile)
    n      = len(profile)

    for a in candidates:
        for b in candidates:
            if a == b:
                continue
            prefer_a = matrix.get((a, b), 0)
            prefer_b = matrix.get((b, a), 0)
            if prefer_a > n * threshold:
                G.add_edge(a, b, weight=prefer_a,
                           margin=prefer_a - prefer_b)
    return G


def build_complete_preference_graph(candidates: list,
                                    profile: list[tuple]) -> nx.DiGraph:
    """
    Build a COMPLETE directed graph where every pair (A, B) has
    an edge pointing from the majority-preferred candidate.
    Ties handled by omitting both edges.

    Useful for full Condorcet analysis.
    """
    G      = nx.DiGraph()
    G.add_nodes_from(candidates)
    matrix = pairwise_matrix(candidates, profile)

    for a in candidates:
        for b in candidates:
            if a >= b:          # avoid duplicate pairs
                continue
            ab = matrix.get((a, b), 0)
            ba = matrix.get((b, a), 0)
            if ab > ba:
                G.add_edge(a, b, weight=ab, margin=ab - ba)
            elif ba > ab:
                G.add_edge(b, a, weight=ba, margin=ba - ab)
            # tie → no edge
    return G


# ──────────────────────────────────────────────────────────────
# 2.  RELATION ANALYSIS
# ──────────────────────────────────────────────────────────────

def analyse_relation(candidates: list,
                     profile: list[tuple]) -> dict:
    """
    Analyse the pairwise majority preference relation R where
    aRb  iff  a strict majority of voters prefer a over b.

    Checks:
      - Reflexivity        aRa for all a          (always False for strict preference)
      - Irreflexivity      ¬(aRa) for all a       (always True  for strict preference)
      - Symmetry           aRb → bRa
      - Antisymmetry       aRb ∧ bRa → a = b
      - Asymmetry          aRb → ¬(bRa)
      - Transitivity       aRb ∧ bRc → aRc
      - Completeness/Total aRb ∨ bRa for all a≠b  (true when no ties)
      - Condorcet Cycle    cycle exists in graph   (transitivity violation)

    Returns
    -------
    dict with bool values for each property + details
    """
    G      = build_complete_preference_graph(candidates, profile)
    matrix = pairwise_matrix(candidates, profile)
    n      = len(profile)

    # Build preference set R as set of (a, b) pairs
    R = set(G.edges())

    # --- Reflexivity ---
    reflexive = all((a, a) in R for a in candidates)

    # --- Symmetry ---
    symmetric = all((b, a) in R for (a, b) in R)

    # --- Antisymmetry ---
    antisymmetric = all(
        not ((a, b) in R and (b, a) in R) or a == b
        for a in candidates for b in candidates
    )

    # --- Asymmetry ---
    asymmetric = all((b, a) not in R for (a, b) in R)

    # --- Transitivity ---
    transitive = True
    trans_violations = []
    for a in candidates:
        for b in candidates:
            if a == b:
                continue
            for c in candidates:
                if c in (a, b):
                    continue
                if (a, b) in R and (b, c) in R and (a, c) not in R:
                    transitive = False
                    trans_violations.append((a, b, c))

    # --- Completeness ---
    complete = all(
        (a, b) in R or (b, a) in R
        for a in candidates for b in candidates if a != b
    )

    # --- Condorcet Cycles ---
    cycles = list(nx.simple_cycles(G))

    # --- Strongly connected components ---
    sccs = list(nx.strongly_connected_components(G))

    # --- Pairwise margins ---
    margins = {}
    for a in candidates:
        for b in candidates:
            if a != b:
                ab = matrix.get((a, b), 0)
                ba = matrix.get((b, a), 0)
                margins[(a, b)] = ab - ba

    return {
        "reflexive"          : reflexive,
        "irreflexive"        : not reflexive,
        "symmetric"          : symmetric,
        "antisymmetric"      : antisymmetric,
        "asymmetric"         : asymmetric,
        "transitive"         : transitive,
        "transitivity_violations": trans_violations,
        "complete"           : complete,
        "condorcet_cycles"   : cycles,
        "has_cycle"          : len(cycles) > 0,
        "strongly_connected_components": [sorted(s) for s in sccs],
        "pairwise_margins"   : margins,
        "preference_edges"   : sorted(R),
    }


def find_condorcet_winner(candidates: list,
                          profile: list[tuple]) -> str | None:
    """
    Return the Condorcet winner (beats every other candidate
    in pairwise majority comparisons), or None if none exists.
    """
    G = build_complete_preference_graph(candidates, profile)
    for c in candidates:
        if G.out_degree(c) == len(candidates) - 1:
            return c
    return None


def find_condorcet_loser(candidates: list,
                         profile: list[tuple]) -> str | None:
    """Return the Condorcet loser (loses to everyone), or None."""
    G = build_complete_preference_graph(candidates, profile)
    for c in candidates:
        if G.in_degree(c) == len(candidates) - 1:
            return c
    return None


def dominance_ranking(candidates: list,
                      profile: list[tuple]) -> list[str]:
    """
    Produce a dominance-based ranking using net pairwise wins.
    (Copeland score: wins - losses for each candidate.)
    """
    G      = build_complete_preference_graph(candidates, profile)
    scores = {}
    for c in candidates:
        scores[c] = G.out_degree(c) - G.in_degree(c)
    return sorted(candidates, key=lambda c: scores[c], reverse=True)


# ──────────────────────────────────────────────────────────────
# 3.  GRAPH VISUALISATION
# ──────────────────────────────────────────────────────────────

_PALETTE = [
    "#2DD4BF", "#F59E0B", "#F87171", "#A78BFA",
    "#34D399", "#60A5FA", "#FB923C", "#E879F9",
]

def draw_majority_graph(candidates: list,
                        profile: list[tuple],
                        title: str = "Majority Preference Graph",
                        save_path: str = "output/majority_graph.png") -> None:
    """
    Draw the majority preference graph and save as PNG.

    Visual encoding:
      - Node size ∝ Copeland (net wins) score
      - Edge thickness ∝ margin of victory
      - Edge colour: green = strong margin, red = weak/narrow
      - Cycle edges highlighted in orange
    """
    G = build_complete_preference_graph(candidates, profile)

    fig, ax = plt.subplots(figsize=(8, 6))
    fig.patch.set_facecolor("#0F172A")
    ax.set_facecolor("#0F172A")

    # Layout
    pos = nx.circular_layout(G)

    # Node colours & sizes
    copeland = {c: G.out_degree(c) - G.in_degree(c) for c in candidates}
    min_s, max_s = 1200, 3200
    max_cop = max(abs(v) for v in copeland.values()) or 1
    node_sizes  = [min_s + (max_s - min_s) * (copeland[c] + max_cop) / (2 * max_cop)
                   for c in candidates]
    node_colors = [_PALETTE[i % len(_PALETTE)] for i in range(len(candidates))]

    # Cycle detection for edge colouring
    cycles  = list(nx.simple_cycles(G))
    cy_edges = set()
    for cy in cycles:
        for i in range(len(cy)):
            cy_edges.add((cy[i], cy[(i + 1) % len(cy)]))

    # Edge attributes
    edges      = list(G.edges(data=True))
    margins_raw = [d.get("margin", 1) for _, _, d in edges]
    max_m       = max(margins_raw) if margins_raw else 1
    edge_widths = [1.5 + 4.0 * (d.get("margin", 1) / max_m) for _, _, d in edges]
    edge_colors = []
    for u, v, d in edges:
        if (u, v) in cy_edges:
            edge_colors.append("#FB923C")    # cycle → orange
        else:
            intensity = d.get("margin", 1) / max_m
            r = int(87  + (43  - 87)  * intensity)
            g = int(211 + (211 - 211) * intensity)
            b = int(153 + (153 - 153) * intensity)
            edge_colors.append("#2DD4BF" if intensity > 0.5 else "#F87171")

    # Draw
    nx.draw_networkx_nodes(G, pos, ax=ax,
                           node_size=node_sizes,
                           node_color=node_colors,
                           alpha=0.92)
    nx.draw_networkx_labels(G, pos, ax=ax,
                            font_color="white",
                            font_size=10,
                            font_weight="bold")
    nx.draw_networkx_edges(G, pos, ax=ax,
                           width=edge_widths,
                           edge_color=edge_colors,
                           arrows=True,
                           arrowsize=22,
                           connectionstyle="arc3,rad=0.12",
                           min_source_margin=28,
                           min_target_margin=28)

    # Edge weight labels
    edge_labels = {(u, v): str(d["weight"]) for u, v, d in edges}
    nx.draw_networkx_edge_labels(G, pos, ax=ax,
                                 edge_labels=edge_labels,
                                 font_color="#FDE68A",
                                 font_size=8,
                                 label_pos=0.35)

    # Legend
    patches = [
        mpatches.Patch(color="#2DD4BF", label="Strong majority edge"),
        mpatches.Patch(color="#F87171", label="Narrow majority edge"),
        mpatches.Patch(color="#FB923C", label="Cycle edge (Condorcet paradox)"),
    ]
    ax.legend(handles=patches, loc="upper left",
              facecolor="#1E293B", labelcolor="white",
              fontsize=8, framealpha=0.8)

    ax.set_title(title, color="white", fontsize=14, fontweight="bold", pad=14)
    ax.axis("off")
    plt.tight_layout()
    plt.savefig(save_path, dpi=150, bbox_inches="tight",
                facecolor=fig.get_facecolor())
    plt.close()
    print(f"  ✔ Graph saved → {save_path}")


def display_relation_analysis(analysis: dict,
                               candidates: list) -> None:
    """Pretty-print relation analysis to console."""
    print(f"\n{'═'*56}")
    print("  RELATION ANALYSIS  (majority preference relation R)")
    print(f"{'─'*56}")
    props = [
        ("Reflexive",     analysis["reflexive"]),
        ("Irreflexive",   analysis["irreflexive"]),
        ("Symmetric",     analysis["symmetric"]),
        ("Antisymmetric", analysis["antisymmetric"]),
        ("Asymmetric",    analysis["asymmetric"]),
        ("Transitive",    analysis["transitive"]),
        ("Complete",      analysis["complete"]),
    ]
    for name, val in props:
        icon = "✔" if val else "✘"
        print(f"  {icon}  {name:<20} {'True' if val else 'False'}")

    print(f"{'─'*56}")
    print(f"  Condorcet Cycles   : {len(analysis['condorcet_cycles'])}")
    for cy in analysis["condorcet_cycles"]:
        print(f"    {'→'.join(cy + [cy[0]])}")
    if analysis["transitivity_violations"]:
        print(f"  Transitivity violations:")
        for a, b, c in analysis["transitivity_violations"][:5]:
            print(f"    {a}≻{b}, {b}≻{c}  but NOT  {a}≻{c}")

    print(f"{'─'*56}")
    print("  Pairwise Margins (row beats col by N votes):")
    cands = sorted(candidates)
    header = f"  {'':12}" + "".join(f"{c:>10}" for c in cands)
    print(header)
    for a in cands:
        row = f"  {a:<12}"
        for b in cands:
            if a == b:
                row += f"{'—':>10}"
            else:
                m = analysis["pairwise_margins"].get((a, b), 0)
                row += f"{m:>10}"
        print(row)
    print(f"{'═'*56}\n")
