"""
combinatorics.py
================
Advanced combinatorial logic using the Inclusion-Exclusion Principle (IEP).

Concepts covered:
  - Inclusion-Exclusion Principle:
        |A₁∪A₂∪…∪Aₙ| = Σ|Aᵢ| − Σ|Aᵢ∩Aⱼ| + Σ|Aᵢ∩Aⱼ∩Aₖ| − …
  - Exact tie probability among multiple candidates
  - Counting profiles that violate a criterion (e.g. zero first-place votes)
  - Overlap analysis between voter preference groups
"""

from itertools import combinations
from math import comb, factorial
from fractions import Fraction
from typing import Callable


# ──────────────────────────────────────────────────────────────
# 1.  CORE INCLUSION-EXCLUSION ENGINE
# ──────────────────────────────────────────────────────────────

def inclusion_exclusion(sets: list[set]) -> int:
    """
    Compute |A₁ ∪ A₂ ∪ … ∪ Aₙ| using the Inclusion-Exclusion Principle.

    Parameters
    ----------
    sets : list[set]
        The collection of sets A₁, A₂, …, Aₙ.

    Returns
    -------
    int  |A₁ ∪ A₂ ∪ … ∪ Aₙ|

    Formula
    -------
    |⋃Aᵢ| = Σ(-1)^(k+1) · Σ_{|S|=k} |⋂_{i∈S} Aᵢ|

    Steps shown
    -----------
    The function also returns a breakdown for educational display.
    """
    n     = len(sets)
    total = 0
    steps = []

    for k in range(1, n + 1):
        sign        = (-1) ** (k + 1)
        level_total = 0
        level_terms = []

        for subset_idx in combinations(range(n), k):
            intersection = sets[subset_idx[0]]
            for i in subset_idx[1:]:
                intersection = intersection & sets[i]
            sz = len(intersection)
            level_total += sz
            level_terms.append((subset_idx, sz))

        contribution = sign * level_total
        total       += contribution
        steps.append({
            "k"          : k,
            "sign"       : sign,
            "level_total": level_total,
            "contribution": contribution,
            "terms"      : level_terms,
        })

    return total, steps


def inclusion_exclusion_formula(sizes: list[int],
                                overlaps: dict[tuple, int]) -> int:
    """
    IEP when you know set sizes and pairwise (and higher) overlaps
    rather than the actual element sets.

    Parameters
    ----------
    sizes    : list[int]   |A₁|, |A₂|, …, |Aₙ|
    overlaps : dict        { frozenset_of_indices : |intersection| }
                           e.g. {frozenset({0,1}): 5, frozenset({0,1,2}): 2}

    Returns
    -------
    int
    """
    n     = len(sizes)
    total = sum(sizes)   # k=1 term

    for k in range(2, n + 1):
        sign = (-1) ** (k + 1)
        for subset in combinations(range(n), k):
            key = frozenset(subset)
            total += sign * overlaps.get(key, 0)
    return total


# ──────────────────────────────────────────────────────────────
# 2.  TIE PROBABILITY VIA IEP
# ──────────────────────────────────────────────────────────────

def tie_probability_two_candidates(num_voters: int) -> Fraction:
    """
    Exact probability that two candidates tie in a plurality election
    with `num_voters` voters, each independently voting for A or B
    with equal probability.

    For even n:  P(tie) = C(n, n/2) / 2^n
    For odd  n:  P(tie) = 0  (exact tie impossible with two candidates)
    """
    if num_voters % 2 == 1:
        return Fraction(0)
    half = num_voters // 2
    return Fraction(comb(num_voters, half), 2 ** num_voters)


def count_profiles_with_no_first_place(candidates: list,
                                       num_voters: int) -> dict:
    """
    Use IEP to count the number of preference profiles in which
    at least one candidate receives ZERO first-place votes.

    Let Aᵢ = set of all profiles where candidate i gets 0 first-place votes.

    |Aᵢ| = (n-1)^V   (each voter picks one of the other n-1 top choices)

    By IEP:
    |A₁∪A₂∪…∪Aₙ| = Σ(-1)^(k+1) C(n,k) · (n-k)^V

    Parameters
    ----------
    candidates : list
    num_voters : int

    Returns
    -------
    dict with formula details and result
    """
    n       = len(candidates)
    V       = num_voters
    total   = factorial(n) ** V       # total possible profiles (order matters)
    union   = 0
    steps   = []

    for k in range(1, n + 1):
        if n - k < 0:
            break
        sign    = (-1) ** (k + 1)
        term    = comb(n, k) * (n - k) ** V
        union  += sign * term
        steps.append({
            "k"   : k,
            "sign": sign,
            "C(n,k)" : comb(n, k),
            "(n-k)^V": (n - k) ** V,
            "term": sign * term,
        })

    return {
        "total_profiles"          : total,
        "profiles_missing_winner" : union,
        "fraction"                : Fraction(union, total),
        "steps"                   : steps,
        "formula": "|⋃Aᵢ| = Σ(-1)^(k+1) · C(n,k) · (n-k)^V",
    }


# ──────────────────────────────────────────────────────────────
# 3.  VOTER GROUP OVERLAP ANALYSIS
# ──────────────────────────────────────────────────────────────

def voter_overlap_analysis(candidates: list,
                           profile: list[tuple],
                           top_k: int = 2) -> dict:
    """
    For each candidate, define a set: voters who rank that candidate
    in their top-k positions.  Then apply IEP to find the UNION
    (voters who have at least one of the candidates in their top-k).

    This shows how many voters are "reached" by at least one candidate.

    Parameters
    ----------
    candidates : list
    profile    : list[tuple]
    top_k      : int   rank cutoff (default 2 = top-2)

    Returns
    -------
    dict with per-candidate sets, union by IEP, and breakdown
    """
    # Build sets: voters (by index) who have candidate c in top-k
    sets       = {}
    voter_sets = []

    for c in candidates:
        s = set(i for i, order in enumerate(profile)
                if c in order[:top_k])
        sets[c]  = s
        voter_sets.append(s)

    # Individual sizes
    individual = {c: len(sets[c]) for c in candidates}

    # IEP
    union_size, steps = inclusion_exclusion(voter_sets)

    # All pairwise and higher overlaps
    overlap_table = {}
    for k in range(2, len(candidates) + 1):
        for combo in combinations(candidates, k):
            inter = sets[combo[0]]
            for c in combo[1:]:
                inter = inter & sets[c]
            overlap_table[combo] = len(inter)

    return {
        "top_k"         : top_k,
        "individual"    : individual,
        "union_by_IEP"  : union_size,
        "total_voters"  : len(profile),
        "coverage_pct"  : round(union_size / len(profile) * 100, 2),
        "overlap_table" : overlap_table,
        "ie_steps"      : steps,
    }


def derangement_count(n: int) -> int:
    """
    D(n) = n! · Σ_{k=0}^{n} (-1)^k / k!
    Count permutations of n items where NO item is in its original position.
    (Applied context: voters whose stated preference is the exact reverse
     of the 'default' order — used in strategic voting analysis.)
    """
    total = 0
    for k in range(n + 1):
        total += (-1) ** k * factorial(n) // factorial(k)
    return total


# ──────────────────────────────────────────────────────────────
# 4.  DISPLAY HELPERS
# ──────────────────────────────────────────────────────────────

def display_ie_steps(steps: list[dict],
                     label: str = "Inclusion-Exclusion") -> None:
    """Print a formatted step-by-step IEP calculation."""
    print(f"\n{'═'*60}")
    print(f"  {label}")
    print(f"  Formula: |⋃Aᵢ| = Σ(-1)^(k+1) · Σ_{{|S|=k}} |⋂_{{i∈S}} Aᵢ|")
    print(f"{'─'*60}")
    running = 0
    for step in steps:
        k   = step["k"]
        sgn = "+" if step["sign"] > 0 else "−"
        print(f"  k={k}  ({sgn})  level sum = {step['level_total']:>8}   "
              f"contribution = {step['contribution']:>+8}")
        running += step["contribution"]
    print(f"{'─'*60}")
    print(f"  RESULT: |⋃Aᵢ| = {running}")
    print(f"{'═'*60}\n")


def display_overlap_analysis(result: dict, candidates: list) -> None:
    """Pretty-print voter overlap analysis."""
    print(f"\n{'═'*60}")
    print(f"  VOTER OVERLAP ANALYSIS  (top-{result['top_k']} rankings)")
    print(f"  (Inclusion-Exclusion applied to voter groups)")
    print(f"{'─'*60}")
    print(f"  Total voters: {result['total_voters']}")
    print(f"\n  Voters who rank each candidate in top-{result['top_k']}:")
    for c, cnt in result["individual"].items():
        bar = "█" * int(cnt / result["total_voters"] * 30)
        print(f"    {c:<12} {cnt:>4}  ({cnt/result['total_voters']*100:.1f}%)  {bar}")

    print(f"\n  Pairwise overlaps (voters in BOTH groups):")
    for combo, cnt in result["overlap_table"].items():
        if len(combo) == 2:
            print(f"    {' ∩ '.join(combo):<24} {cnt:>4}")

    if len(candidates) >= 3:
        print(f"\n  Triple overlaps:")
        for combo, cnt in result["overlap_table"].items():
            if len(combo) == 3:
                print(f"    {' ∩ '.join(combo):<24} {cnt:>4}")

    print(f"\n  By Inclusion-Exclusion:")
    print(f"    |⋃ groups| = {result['union_by_IEP']} voters")
    print(f"    Coverage   = {result['coverage_pct']}% of all voters")
    print(f"    have at least one candidate in their top-{result['top_k']}")
    print(f"{'═'*60}\n")


def display_profiles_analysis(result: dict, candidates: list) -> None:
    """Display the zero-first-place IEP calculation."""
    n = len(candidates)
    V = result["steps"][0]["C(n,k)"] if result["steps"] else 0
    print(f"\n{'═'*60}")
    print(f"  IEP: Profiles where ≥1 candidate gets 0 first-place votes")
    print(f"  Candidates: {n}    |   Formula: |⋃Aᵢ| = Σ(-1)^(k+1)·C(n,k)·(n-k)^V")
    print(f"{'─'*60}")
    for step in result["steps"]:
        sgn = "+" if step["sign"] > 0 else "−"
        print(f"  k={step['k']}:  ({sgn}) C({n},{step['k']})·({n}-{step['k']})^V"
              f" = ({sgn}) {step['C(n,k)']}·{step['(n-k)^V']}"
              f" = {step['term']:>+12,}")
    print(f"{'─'*60}")
    print(f"  Profiles missing ≥1 winner : {result['profiles_missing_winner']:>12,}")
    print(f"  As fraction of all profiles: {result['fraction']}")
    print(f"{'═'*60}\n")
