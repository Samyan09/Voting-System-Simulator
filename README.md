# Voting System Analysis using Combinatorics

A Python project that analyses voting patterns using **Permutations**, **Graph Theory**, **Inclusion-Exclusion Principle**, **Relation Analysis**, **Fairness Evaluation**, and **Election Simulation** — all core concepts from Discrete Mathematics / Combinatorics.

---

## Project Structure

```
voting_analysis/
│
├── voting_models.py        # Permutations & voter profile generation
├── graph_relations.py      # Graph theory & relation analysis
├── combinatorics.py        # Inclusion-Exclusion Principle
├── fairness_evaluator.py   # Voting methods & fairness criteria
├── simulator.py            # Main simulation runner + charts
│
├── tests/
│   └── test_voting.py      # 45 unit tests across all modules
│
├── output/                 # Generated charts (auto-created)
│   ├── majority_graph.png
│   ├── vote_distribution.png
│   ├── pairwise_heatmap.png
│   ├── borda_progression.png
│   ├── fairness_heatmap.png
│   └── ie_overlap.png
│
├── requirements.txt
└── README.md
```

---

## Concepts Covered

| Concept | Module | Implementation |
|---|---|---|
| **Permutations** | `voting_models.py` | `itertools.permutations` — all n! voter preference orders |
| **Graph Theory** | `graph_relations.py` | Directed weighted majority preference graph (NetworkX) |
| **Inclusion-Exclusion** | `combinatorics.py` | Voter overlap, tie probability, zero-vote profiles |
| **Relation Analysis** | `graph_relations.py` | Reflexivity, symmetry, transitivity, Condorcet cycles |
| **Fairness Evaluation** | `fairness_evaluator.py` | 6 voting methods vs Arrow's criteria |
| **Result Simulation** | `simulator.py` | Full pipeline with 6 chart outputs |

---

## Installation

```bash
pip install -r requirements.txt
```

---

## Usage

### Run the full simulation (default: 4 candidates, 100 voters)
```bash
cd voting_analysis
python simulator.py
```

### Custom parameters
```bash
python simulator.py --candidates Alice Bob Carol Dave Eve --voters 200 --seed 7
```

### Run unit tests
```bash
python tests/test_voting.py
# or
python -m pytest tests/ -v
```

### Use individual modules
```python
from voting_models import generate_random_profile, all_preference_orders
from graph_relations import build_complete_preference_graph, analyse_relation
from combinatorics import voter_overlap_analysis, inclusion_exclusion
from fairness_evaluator import all_methods, evaluate_all_criteria

candidates = ["Alice", "Bob", "Carol"]
profile    = generate_random_profile(candidates, 100, seed=42)
results    = all_methods(candidates, profile)
```

---

## Voting Methods

| Method | Description |
|---|---|
| **Plurality** | Each voter casts one vote for top choice |
| **Borda Count** | Positional scoring: rank k gets (n−1−k) points |
| **Instant-Runoff (IRV)** | Iterative elimination of last-place candidate |
| **Condorcet** | Winner beats all others head-to-head |
| **Approval Voting** | Approve top-k candidates |
| **Copeland** | Net pairwise wins − losses |

---

## Fairness Criteria (Arrow's Impossibility Theorem)

| Criterion | Description |
|---|---|
| **Majority Criterion** | Majority first-choice candidate should win |
| **Condorcet Winner Criterion** | Condorcet winner (if exists) should win |
| **Condorcet Loser Criterion** | Condorcet loser should never win |
| **Pareto Efficiency** | If everyone prefers A over B, B should not win |

---

## Mathematical Formulas

### Permutations
```
All strict preference orders: n!
Partial ranking (top r): P(n,r) = n! / (n−r)!
```

### Inclusion-Exclusion Principle
```
|A₁∪A₂∪…∪Aₙ| = Σ|Aᵢ| − Σ|Aᵢ∩Aⱼ| + Σ|Aᵢ∩Aⱼ∩Aₖ| − …
             = Σ (-1)^(k+1) · Σ_{|S|=k} |∩_{i∈S} Aᵢ|
```

### Borda Score
```
Borda(c) = Σ_voters (n − 1 − rank_voter(c))
```

### Condorcet
```
c beats d ⟺ |{v : c ≻_v d}| > |V|/2
```

### Derangements
```
D(n) = n! · Σ_{k=0}^{n} (-1)^k / k!
```

---

## Output Charts

After running `simulator.py`, six PNG charts are saved to `./output/`:

1. **majority_graph.png** — Directed preference graph with edge weights and cycle highlighting
2. **vote_distribution.png** — Grouped bar chart comparing all 6 methods' scores
3. **pairwise_heatmap.png** — Heatmap of pairwise preference counts
4. **borda_progression.png** — Running Borda score as votes are counted
5. **fairness_heatmap.png** — Pass/Fail matrix of methods × criteria
6. **ie_overlap.png** — Inclusion-Exclusion voter overlap visualisation

---

## Sample Output (3 candidates, 100 voters)

```
▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓
  VOTING SYSTEM ANALYSIS — COMBINATORICS PROJECT
  Candidates : Alice, Bob, Carol, Dave
  Voters     : 100   |   Seed: 42
▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓

[1/6]  Generating voter profile …
[2/6]  Building majority preference graph …
[3/6]  Analysing preference relation …
[4/6]  Applying Inclusion-Exclusion Principle …
[5/6]  Running all voting methods & fairness evaluation …
[6/6]  Generating charts …
```
