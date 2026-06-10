"""
voting_models.py
================
Handles combinatorial generation of voter preferences using permutations.

Concepts covered:
  - Permutations  : all strict preference orders over n candidates → n! orderings
  - Voter Profiles: a multiset of preference orders representing a full electorate
"""

from itertools import permutations
from collections import Counter
from math import factorial
import random


# ──────────────────────────────────────────────────────────────
# 1.  PERMUTATION ENGINE
# ──────────────────────────────────────────────────────────────

def all_preference_orders(candidates: list) -> list[tuple]:
    """
    Return all n! strict preference orders for the given candidates.

    A 'preference order' is a tuple (most-preferred → least-preferred).

    Parameters
    ----------
    candidates : list
        e.g. ['Alice', 'Bob', 'Carol']

    Returns
    -------
    list[tuple]
        All n! permutations.

    Example
    -------
    >>> orders = all_preference_orders(['A', 'B', 'C'])
    >>> len(orders)   # 3! = 6
    6
    """
    return list(permutations(candidates))


def count_preference_orders(n: int) -> int:
    """Return n! — the number of possible strict preference orders."""
    return factorial(n)


def partial_orders(candidates: list, r: int) -> list[tuple]:
    """
    Return P(n, r) = n!/(n-r)! partial rankings
    (voter ranks only their top-r candidates).

    Parameters
    ----------
    candidates : list
    r          : int   number of candidates ranked

    Returns
    -------
    list[tuple]
    """
    return list(permutations(candidates, r))


# ──────────────────────────────────────────────────────────────
# 2.  VOTER PROFILE GENERATION
# ──────────────────────────────────────────────────────────────

def generate_random_profile(candidates: list,
                            num_voters: int,
                            seed: int | None = None) -> list[tuple]:
    """
    Generate a random voter profile: a list of preference orders,
    one per voter, each a random permutation of candidates.

    Parameters
    ----------
    candidates : list
    num_voters : int
    seed       : int or None   for reproducibility

    Returns
    -------
    list[tuple]   length == num_voters
    """
    rng = random.Random(seed)
    orders = all_preference_orders(candidates)
    return [rng.choice(orders) for _ in range(num_voters)]


def generate_impartial_culture(candidates: list,
                               num_voters: int,
                               seed: int | None = None) -> list[tuple]:
    """
    Impartial Culture (IC) model: each voter independently and
    uniformly draws from ALL n! possible strict orders.
    Equivalent to generate_random_profile — provided as a named
    model for academic clarity.
    """
    return generate_random_profile(candidates, num_voters, seed)


def generate_weighted_profile(candidates: list,
                              num_voters: int,
                              weights: dict | None = None,
                              seed: int | None = None) -> list[tuple]:
    """
    Generate a profile where specific orders are drawn with
    non-uniform probability — simulates a population with a
    shared preference tendency.

    Parameters
    ----------
    weights : dict  { preference_order_tuple : relative_weight }
              If None, falls back to uniform (impartial culture).
    """
    orders = all_preference_orders(candidates)
    if weights is None:
        return generate_random_profile(candidates, num_voters, seed)

    rng  = random.Random(seed)
    keys = list(weights.keys())
    wts  = [weights.get(k, 1) for k in orders]
    total = sum(wts)
    probs = [w / total for w in wts]

    result = []
    for _ in range(num_voters):
        r = rng.random()
        cum = 0.0
        for order, p in zip(orders, probs):
            cum += p
            if r <= cum:
                result.append(order)
                break
        else:
            result.append(orders[-1])
    return result


# ──────────────────────────────────────────────────────────────
# 3.  PROFILE ANALYTICS
# ──────────────────────────────────────────────────────────────

def profile_summary(profile: list[tuple]) -> dict:
    """
    Return a frequency table of each preference order in the profile.

    Returns
    -------
    dict  { order_tuple : count }  sorted by count descending
    """
    counter = Counter(profile)
    return dict(sorted(counter.items(), key=lambda x: x[1], reverse=True))


def first_place_votes(profile: list[tuple]) -> dict:
    """Count first-place (plurality) votes per candidate."""
    counts: dict = {}
    for order in profile:
        top = order[0]
        counts[top] = counts.get(top, 0) + 1
    return dict(sorted(counts.items(), key=lambda x: x[1], reverse=True))


def pairwise_matrix(candidates: list,
                    profile: list[tuple]) -> dict[tuple, int]:
    """
    Build a pairwise preference matrix.

    pairwise[(A, B)] = number of voters who prefer A over B.

    Parameters
    ----------
    candidates : list
    profile    : list[tuple]

    Returns
    -------
    dict  { (cand_i, cand_j) : vote_count }
    """
    matrix: dict = {}
    for a in candidates:
        for b in candidates:
            if a != b:
                matrix[(a, b)] = 0

    for order in profile:
        ranked = list(order)
        for i, a in enumerate(ranked):
            for b in ranked[i + 1:]:      # a is ranked above b
                if (a, b) in matrix:
                    matrix[(a, b)] += 1
    return matrix


def display_profile(profile: list[tuple],
                    candidates: list,
                    title: str = "Voter Profile") -> None:
    """Pretty-print a profile summary to the console."""
    summary = profile_summary(profile)
    fp      = first_place_votes(profile)
    n       = len(profile)

    print(f"\n{'═'*56}")
    print(f"  {title}")
    print(f"  Candidates : {', '.join(candidates)}")
    print(f"  Voters     : {n}   |   Possible orders: {count_preference_orders(len(candidates))}")
    print(f"{'─'*56}")
    print("  Preference Order (most → least preferred)    #Voters")
    print(f"{'─'*56}")
    for order, cnt in summary.items():
        bar  = "█" * int(cnt / n * 30)
        pct  = f"{cnt/n*100:.1f}%"
        line = " > ".join(order)
        print(f"  {line:<38} {cnt:>4}  {pct:>6}  {bar}")
    print(f"{'─'*56}")
    print("  First-Place Votes:")
    for cand, cnt in fp.items():
        print(f"    {cand:<12} {cnt:>4}  ({cnt/n*100:.1f}%)")
    print(f"{'═'*56}\n")
