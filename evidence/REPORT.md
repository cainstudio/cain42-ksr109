# KSR-109 — ACTIVE-PROBE: two probes nearly close the oracle gap; active selection does not beat a random probe at one probe

**CAIN-43 VISION · FIRME AI CORPORATION · 2026-12-08**

> **Status:** AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED
> **External review:** 1 verified scoped attestation (Amanda / `1amanda-ctrl`) — **does not cover this campaign**
> **External live engine reproductions:** 0
> **Preregistration SHA-256:** `eccbe62b8d2068041348b5a1d3dcbc8dcaab3acb719d9dfcd6bbc85d7191cd38`
> **Seal:** no OMEGA seal claimed; local manifest/Merkle only.

---

## 1. The question

KSR-107 showed that one arbitrary labeled probe yields a bounded second-order gain (+0.4422 over
the fixed prior) but remains below the oracle (−0.2822). KSR-109 asks whether **probe design** —
choosing the probe whose unlabeled query points maximally disagree across candidate priors — closes
that gap, and whether two probes outperform one.

## 2. Method

Same Z/251 substrate and five candidate partitions as KSR-106/107. Each family has 12 held-out
tasks: a 4-task **probe pool** and an 8-task **evaluation set**. All arms are evaluated on the same
8 tasks.

- **FIXED_MOD4:** fixed `mod4` prior, no probe.
- **DEV_SELECT:** KSR-106 dev-selected partition, no probe.
- **RANDOM_PROBE:** reveal one random pool task, select the prior, evaluate.
- **ACTIVE_PROBE:** for each pool task, predict the query outputs under all five priors; score the
  task by the number of query positions where the predictions disagree; reveal the
  highest-disagreement task; select the prior; evaluate.
- **TWO_ACTIVE:** reveal the top-2 disagreement tasks; select the prior by total accuracy on both;
  evaluate.
- **ORACLE_P:** the true partition.
- **COLD:** no prior.

24 seeds. Paired tests; Holm over H1–H7.

## 3. Results

Pooled over the four non-`mod4` families:

| Arm | Accuracy |
|---|---:|
| FIXED `mod4` | 0.2435 |
| DEV_SELECT | 0.2565 |
| RANDOM_PROBE | 0.6615 |
| **ACTIVE_PROBE** | **0.7057** |
| **TWO_ACTIVE** | **0.9232** |
| ORACLE_P | 0.9844 |
| COLD | 0.0000 |

| Test | Difference | 95% CI | Holm p | Decision |
|---|---:|---|---:|---|
| H1 ACTIVE vs FIXED | **+0.4622** | [+0.386, +0.538] | 5.9e−11 | **CONFIRMED** |
| H2 ACTIVE vs RANDOM_PROBE | **+0.0443** | [−0.040, +0.129] | 0.577 | **NOT SUPPORTED** |
| H3 ACTIVE vs ORACLE | **−0.2786** | [−0.342, −0.215] | 2.7e−08 | **INFERIOR** |
| H4 TWO vs ONE | **+0.2174** | [+0.144, +0.291] | 1.2e−05 | **CONFIRMED** |
| H5 TWO vs ORACLE | **−0.0612** | [−0.118, −0.004] | 0.112 | **INFERIOR** (below SESOI; not statistically distinguishable at this n) |
| H6 no harm on `mod4` | 0.0000 | [0, 0] | 1.0 | **NON-INFERIOR_NS** |
| H7 TWO vs RANDOM | **+0.2617** | [+0.178, +0.345] | 6.5e−06 | **CONFIRMED** |

Selection accuracy (pooled non-mod4):

| Selector | Correct partition |
|---|---:|
| RANDOM_PROBE | 54/96 = 0.562 |
| ACTIVE_PROBE | 59/96 = 0.615 |
| TWO_ACTIVE | 88/96 = 0.917 |

## 4. What this establishes

- **Two probes produce a large second-order gain** over the fixed prior (+0.680 over FIXED, from
  0.2435 to 0.9232), over one probe (+0.2174), and over a random probe (+0.2617). The point
  estimate is only 0.0612 below the oracle, though not formally non-inferior at this n.
- **Active disagreement selection is not better than a random probe at one probe** (+0.0443,
  p = 0.577). Query-by-committee disagreement is not a sufficient identification signal with a
  single binary-scored probe.
- **Probe count matters more than probe choice at one probe.** Two probes reduce selection error
  from 38.5% to 8.3%, which is the causal driver of the gain.
- No harm on `mod4`.

## 5. Relation to KSR-108 (concurrent)

KSR-108 tested a different second-order intervention: a **meta-selected partial update** (α=0.25)
under regime shift. Its reported result is: full update G2 vs G1 +0.0254 (p=0.068, NOT SUPPORTED);
meta-step G3 vs G2 +0.0710 (p=1.2e−5, CONFIRMED); G3 vs G1 +0.0964 (p=1.7e−6, CONFIRMED);
compounding +0.0104 (n.s.); oracle 1.00 vs G3 0.215. That is a separate mechanism from KSR-109's
probe acquisition and is not merged into this campaign's claims.

## 6. Stage status

| Stage | Status |
|---|---|
| 1 External reviewer verified | YES — Amanda, scoped offline |
| 2 Evidence/ledger synchronized | YES |
| 3 Independent engine reproduction | NO — 0 live engine executions |
| 4 New discovery mechanism | PARTIAL — active probe acquisition; disagreement criterion failed at one probe |
| 5 Second-order improvement | **PARTIALLY SUPPORTED** — two probes +0.2174 over one, +0.2617 over random; 0.0612 below oracle; constructed only |
| 6 Generational compounding | NOT TESTED |
| 7 Collective advantage | NOT TESTED |
| 8 Independent replication | NO — external count 0 |

## 7. Interpretation

The KSR-107 gap was not closed by *choosing* a better single probe. It was closed by **buying more
evidence**. That is a weaker and more honest mechanism than “active learning solved it”: two probes
work because they reduce partition-selection error, not because disagreement ranking is clever.
The next experiment should test a **likelihood-ratio selector** over two or three probes and a
probe-design criterion based on expected information gain, not raw prediction disagreement.

## 8. Reproduction

```bash
python3 experiments/ksr109/ksr109.py
python3 -I experiments/ksr109/verify_ksr109_offline.py experiments/ksr109
```

The KSR-106 kit (`experiments/ksr106/reproduce.py`) independently reproduces the substrate. KSR-109
is a probe-acquisition extension; the verifier recomputes every test from `RESULTS.json` raw rows.

## 9. Limitations

- Constructed microcosm; five partitions; one generator family.
- Probe labels are revealed after selection; probes are charged to the 12-task budget.
- Active selection uses unlabeled disagreement, not a likelihood model.
- H5 is below the SESOI but not statistically distinguishable from the oracle at n=24; report both.
- No external reviewer for this campaign; Amanda's attestation covers two different offline repos.
- No external live engine reproduction. Count: 0.
- The same team writes the generator, baselines and engine.

**A bounded second-order gain is not general RSI. A scoped offline review is not a live engine
reproduction.**
