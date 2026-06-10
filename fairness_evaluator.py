"""
fairness_evaluator.py
=====================
Implements multiple voting methods and evaluates them against
established mathematical fairness criteria.

Voting methods:
  1. Plurality Voting       — first-choice majority
  2. Borda Count            — positional scoring
  3. Instant-Runoff (IRV)   — iterative elimination
  4. Condorcet Method       — pairwise head-to-head
  5. Approval Voting        — approve any set of candidates
  6. Copeland Method        — net pairwise wins

Fairness criteria (Arrow's Impossibility Theorem context):
  - Majority Criterion
  - Condorcet Winner Criterion
  - Condorcet Loser Criterion
  - Monotonicity Criterion
  - Independence of Irrelevant Alternatives (IIA)
  - Pareto Efficiency
"""

from collections import defaultdict
from voting_models import pairwise_matrix, first_place_votes
from graph_relations import (build_complete_preference_graph,
                              find_condorcet_winner,
                              find_condorcet_loser,
                              dominance_ranking)


# ──────────────────────────────────────────────────────────────
# 1.  VOTING METHODS
# ──────────────────────────────────────────────────────────────

def plurality_voting(candidates: list,
                     profile: list[tuple]) -> dict:
    """
    Plurality Voting: each voter casts one vote for their top choice.
    Candidate with most votes wins.
    """
    scores = first_place_votes(profile)
    # ensure all candidates appear
    for c in candidates:
        scores.setdefault(c, 0)
    winner = max(candidates, key=lambda c: scores[c])
    ranking = sorted(candidates, key=lambda c: scores[c], reverse=True)
    return {
        "method" : "Plurality Voting",
        "scores" : scores,
        "winner" : winner,
        "ranking": ranking,
    }


def borda_count(candidates: list,
                profile: list[tuple]) -> dict:
    """
    Borda Count: a candidate ranked k-th (0-indexed) by a voter
    receives (n − 1 − k) points, where n = number of candidates.

    Total score = sum over all voters.
    """
    n      = len(candidates)
    scores = {c: 0 for c in candidates}

    for order in profile:
        for k, c in enumerate(order):
            scores[c] += (n - 1 - k)

    winner  = max(candidates, key=lambda c: scores[c])
    ranking = sorted(candidates, key=lambda c: scores[c], reverse=True)
    max_possible = (n - 1) * len(profile)

    return {
        "method"       : "Borda Count",
        "scores"       : scores,
        "winner"       : winner,
        "ranking"      : ranking,
        "max_possible" : max_possible,
        "normalised"   : {c: round(scores[c] / max_possible, 4)
                          for c in candidates},
    }


def instant_runoff_voting(candidates: list,
                           profile: list[tuple]) -> dict:
    """
    Instant-Runoff Voting (IRV / Ranked-Choice):
    Iteratively eliminate the candidate with fewest first-place votes
    until one candidate has a majority.
    """
    active   = list(candidates)
    rounds   = []
    ballots  = [list(order) for order in profile]   # mutable copies
    n_voters = len(profile)

    while True:
        # Count first-place among remaining active candidates
        counts = {c: 0 for c in active}
        for ballot in ballots:
            for choice in ballot:
                if choice in active:
                    counts[choice] += 1
                    break

        rounds.append(dict(counts))

        # Check majority
        winner_candidates = [c for c, v in counts.items()
                             if v > n_voters / 2]
        if winner_candidates:
            winner = winner_candidates[0]
            break

        # Eliminate lowest
        min_votes = min(counts.values())
        eliminated = [c for c, v in counts.items() if v == min_votes]
        # tie-break alphabetically
        loser = sorted(eliminated)[0]
        active.remove(loser)

        if len(active) == 1:
            winner = active[0]
            break

    return {
        "method"    : "Instant-Runoff Voting (IRV)",
        "winner"    : winner,
        "rounds"    : rounds,
        "ranking"   : [winner] + [c for c in candidates if c != winner],
        "scores"    : rounds[-1] if rounds else {},
    }


def condorcet_method(candidates: list,
                     profile: list[tuple]) -> dict:
    """
    Condorcet Method: the winner is the candidate who beats every
    other candidate in pairwise head-to-head comparisons.
    If no such winner exists (cycle), report the Copeland winner.
    """
    winner      = find_condorcet_winner(candidates, profile)
    has_winner  = winner is not None
    copeland    = dominance_ranking(candidates, profile)
    matrix      = pairwise_matrix(candidates, profile)

    # Net wins for each candidate
    net_wins = {}
    for c in candidates:
        wins   = sum(1 for o in candidates if o != c
                     and matrix.get((c, o), 0) > matrix.get((o, c), 0))
        losses = sum(1 for o in candidates if o != c
                     and matrix.get((o, c), 0) > matrix.get((c, o), 0))
        net_wins[c] = wins - losses

    return {
        "method"          : "Condorcet Method",
        "winner"          : winner if has_winner else copeland[0],
        "true_condorcet"  : has_winner,
        "copeland_ranking": copeland,
        "net_wins"        : net_wins,
        "scores"          : net_wins,
        "ranking"         : copeland,
        "note"            : ("Condorcet winner exists" if has_winner
                             else "No Condorcet winner — using Copeland ranking"),
    }


def approval_voting(candidates: list,
                    profile: list[tuple],
                    approval_cutoff: int = 2) -> dict:
    """
    Approval Voting: each voter approves of their top `approval_cutoff`
    candidates. The candidate with most approvals wins.

    Parameters
    ----------
    approval_cutoff : int   how many top candidates each voter approves
    """
    scores = {c: 0 for c in candidates}
    for order in profile:
        for c in order[:approval_cutoff]:
            scores[c] += 1

    winner  = max(candidates, key=lambda c: scores[c])
    ranking = sorted(candidates, key=lambda c: scores[c], reverse=True)

    return {
        "method"         : f"Approval Voting (top-{approval_cutoff})",
        "scores"         : scores,
        "winner"         : winner,
        "ranking"        : ranking,
        "approval_cutoff": approval_cutoff,
    }


def copeland_method(candidates: list,
                    profile: list[tuple]) -> dict:
    """
    Copeland Method: score = (pairwise wins) − (pairwise losses).
    """
    matrix   = pairwise_matrix(candidates, profile)
    scores   = {}

    for c in candidates:
        wins   = sum(1 for o in candidates if o != c
                     and matrix.get((c, o), 0) > matrix.get((o, c), 0))
        losses = sum(1 for o in candidates if o != c
                     and matrix.get((o, c), 0) > matrix.get((c, o), 0))
        scores[c] = wins - losses

    winner  = max(candidates, key=lambda c: scores[c])
    ranking = sorted(candidates, key=lambda c: scores[c], reverse=True)

    return {
        "method" : "Copeland Method",
        "scores" : scores,
        "winner" : winner,
        "ranking": ranking,
    }


def all_methods(candidates: list,
                profile: list[tuple]) -> dict[str, dict]:
    """Run all six voting methods and return results keyed by method name."""
    methods = {
        "plurality" : plurality_voting(candidates, profile),
        "borda"     : borda_count(candidates, profile),
        "irv"       : instant_runoff_voting(candidates, profile),
        "condorcet" : condorcet_method(candidates, profile),
        "approval"  : approval_voting(candidates, profile),
        "copeland"  : copeland_method(candidates, profile),
    }
    return methods


# ──────────────────────────────────────────────────────────────
# 2.  FAIRNESS CRITERIA
# ──────────────────────────────────────────────────────────────

def check_majority_criterion(candidates: list,
                              profile: list[tuple],
                              winner: str) -> dict:
    """
    Majority Criterion: if a candidate has >50% first-place votes,
    they should win.
    """
    fp      = first_place_votes(profile)
    n       = len(profile)
    maj_cand = next((c for c, v in fp.items() if v > n / 2), None)

    if maj_cand is None:
        return {"criterion": "Majority Criterion",
                "applicable": False,
                "passed": True,
                "note": "No majority candidate exists — criterion N/A"}

    passed = (winner == maj_cand)
    return {
        "criterion"      : "Majority Criterion",
        "applicable"     : True,
        "passed"         : passed,
        "majority_cand"  : maj_cand,
        "majority_votes" : fp[maj_cand],
        "pct"            : round(fp[maj_cand] / n * 100, 1),
        "note"           : ("✔ Winner matches majority candidate"
                            if passed else
                            f"✘ {winner} won but {maj_cand} has majority"),
    }


def check_condorcet_winner_criterion(candidates: list,
                                      profile: list[tuple],
                                      winner: str) -> dict:
    """
    Condorcet Winner Criterion: if a Condorcet winner exists, they should win.
    """
    cw = find_condorcet_winner(candidates, profile)
    if cw is None:
        return {"criterion": "Condorcet Winner Criterion",
                "applicable": False,
                "passed": True,
                "note": "No Condorcet winner exists — criterion N/A"}

    passed = (winner == cw)
    return {
        "criterion"      : "Condorcet Winner Criterion",
        "applicable"     : True,
        "passed"         : passed,
        "condorcet_winner": cw,
        "note"           : ("✔ Correct" if passed else
                            f"✘ {cw} is Condorcet winner but {winner} was chosen"),
    }


def check_condorcet_loser_criterion(candidates: list,
                                     profile: list[tuple],
                                     ranking: list[str]) -> dict:
    """
    Condorcet Loser Criterion: the Condorcet loser should never win.
    """
    cl = find_condorcet_loser(candidates, profile)
    if cl is None:
        return {"criterion": "Condorcet Loser Criterion",
                "applicable": False,
                "passed": True,
                "note": "No Condorcet loser — N/A"}

    winner = ranking[0]
    passed = (winner != cl)
    return {
        "criterion"      : "Condorcet Loser Criterion",
        "applicable"     : True,
        "passed"         : passed,
        "condorcet_loser": cl,
        "note"           : ("✔ Condorcet loser did not win" if passed else
                            f"✘ Condorcet loser {cl} somehow won!"),
    }


def check_pareto_efficiency(candidates: list,
                             profile: list[tuple],
                             winner: str) -> dict:
    """
    Pareto Efficiency: if every voter prefers A over B, then B should not win.
    """
    violations = []
    for a in candidates:
        for b in candidates:
            if a == b:
                continue
            all_prefer_a = all(
                list(order).index(a) < list(order).index(b)
                for order in profile
            )
            if all_prefer_a and winner == b:
                violations.append((a, b))

    passed = len(violations) == 0
    return {
        "criterion"  : "Pareto Efficiency",
        "applicable" : True,
        "passed"     : passed,
        "violations" : violations,
        "note"       : ("✔ No Pareto violations" if passed else
                        f"✘ Pareto violation: {violations}"),
    }


def evaluate_all_criteria(candidates: list,
                           profile: list[tuple],
                           results: dict[str, dict]) -> dict[str, list]:
    """
    Run all fairness criteria against each voting method's winner.

    Returns
    -------
    dict  { method_key : [criterion_result, …] }
    """
    evaluation = {}
    for key, res in results.items():
        winner  = res["winner"]
        ranking = res.get("ranking", [winner])
        checks  = [
            check_majority_criterion(candidates, profile, winner),
            check_condorcet_winner_criterion(candidates, profile, winner),
            check_condorcet_loser_criterion(candidates, profile, ranking),
            check_pareto_efficiency(candidates, profile, winner),
        ]
        evaluation[key] = checks
    return evaluation


# ──────────────────────────────────────────────────────────────
# 3.  DISPLAY
# ──────────────────────────────────────────────────────────────

def display_all_results(results: dict[str, dict],
                        evaluation: dict[str, list]) -> None:
    """Print a full fairness evaluation table."""
    print(f"\n{'═'*70}")
    print("  VOTING METHODS — RESULTS & FAIRNESS EVALUATION")
    print(f"{'═'*70}")

    for key, res in results.items():
        print(f"\n  ── {res['method']} ──")
        print(f"     Winner  : {res['winner']}")
        print(f"     Ranking : {' > '.join(res['ranking'])}")

        # Scores
        scores = res.get("scores", {})
        if scores:
            max_score = max(scores.values()) if scores.values() else 1
            for c in res["ranking"]:
                val = scores.get(c, 0)
                bar = "█" * max(1, int(val / max_score * 20) if max_score > 0 else 1)
                print(f"       {c:<12} {val:>6}   {bar}")

        # Fairness
        criteria = evaluation.get(key, [])
        applicable = [c for c in criteria if c["applicable"]]
        if applicable:
            print(f"     Fairness criteria:")
            for cr in applicable:
                icon = "✔" if cr["passed"] else "✘"
                print(f"       {icon} {cr['criterion']:<34} {cr['note']}")

        # IRV rounds
        if key == "irv" and "rounds" in res:
            print(f"     IRV Rounds:")
            for i, rd in enumerate(res["rounds"], 1):
                print(f"       Round {i}: " +
                      " | ".join(f"{c}:{v}" for c, v in sorted(rd.items())))

        if "note" in res:
            print(f"     Note: {res['note']}")

    print(f"\n{'═'*70}")
    # Summary comparison table
    print("\n  FAIRNESS SUMMARY TABLE")
    print(f"  {'Method':<28} {'Winner':<12} {'Majority':<12} {'Condorcet':<12} {'Pareto'}")
    print(f"  {'─'*70}")
    for key, res in results.items():
        crit = {c["criterion"]: c for c in evaluation.get(key, [])}
        def status(name):
            c = crit.get(name)
            if c is None: return "N/A"
            if not c["applicable"]: return "N/A"
            return "✔" if c["passed"] else "✘"
        print(f"  {res['method']:<28} {res['winner']:<12} "
              f"{status('Majority Criterion'):<12} "
              f"{status('Condorcet Winner Criterion'):<12} "
              f"{status('Pareto Efficiency')}")
    print(f"{'═'*70}\n")
