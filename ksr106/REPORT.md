# KSR-106 — PARTITION-META: independent replication, partition headroom, and a second-order failure with a precise cause

**CAIN-43 VISION · FIRME AI CORPORATION · 2026-12-08**

> **Status:** AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED
> **External review:** 1 verified scoped attestation (Amanda / `1amanda-ctrl`) — **does not cover this campaign**
> **External live engine reproductions:** 0
> **Preregistration SHA-256:** `7a140ce7d7da8d224e0121f97a1567d16e5d579a018d7392e3c70a37b3b77cc9`
> **Seal:** no OMEGA seal claimed; local integrity signature only.

---

## 1. What was asked

KSR-105 showed that a bucket-conditioned prior matches a human given the same bucket split. It did
not test whether the **partition itself** can be learned, and it had no independent
reimplementation. KSR-106 asks three questions:

- **A. Replication.** Does an independently written implementation reproduce the KSR-105
  bucket-prior effect?
- **B. Headroom.** If the true partition differs from the fixed `mod4` partition, how much accuracy
  is lost?
- **C. Second-order.** Can a meta-level select a better partition, or combine partition priors,
  under the information actually available at prediction time?

## 2. Method

Constructed microcosm on Z/251. Every task is a piecewise map; training and validation points lie
below the breakpoint, query points above it. The right-hand regime is determined by a bucket:

| Partition | Bucket of a task |
|---|---|
| `mod4` | `a1 mod 4` (the fixed KSR-105 split) |
| `mod5` | `a1 mod 5` |
| `mod3` | `a1 mod 3` |
| `highbit` | `1 if a1 >= 128 else 0` |
| `popcount4` | `popcount(a1) mod 4` |

24 seeds · 20 dev tasks per partition · 12 held-out tasks per family. The engine learns a
per-bucket right-regime delta from dev tasks and applies it zero-shot. Arms:

- `FIXED` / `FIXED_MOD4`: bucket prior with the fixed `mod4` split.
- `GLOBAL`: one global delta, no bucket.
- `COLD`: no delta.
- `ORACLE`: the true partition for the held-out family.
- `DEV_SELECT`: choose the partition with the best accuracy on a fresh dev set.
- `MIXTURE`: arithmetic mean of all partition priors.
- `RANDOM_PARTITION`: a random candidate partition.

## 3. Results

### A. Independent replication of the KSR-105 effect — **SUPPORTED**

| Arm (mod4 held-out) | Accuracy |
|---|---:|
| FIXED bucket prior | **0.9965** |
| GLOBAL prior | 0.0000 |
| COLD | 0.0000 |
| ORACLE | 0.9965 |

FIXED − GLOBAL = **+0.9965**, 95% CI [0.989, 1.004], Holm p = 1.8e−41. An implementation written
without importing the KSR-105 or KSR-102 engine reproduces the effect.

### B. Partition headroom — **SUPPORTED**

| Held-out family | FIXED `mod4` | ORACLE partition | Headroom |
|---|---:|---:|---:|
| `mod5` | 0.2257 | 0.9549 | **+0.7292** (p = 1.6e−17) |
| `mod3` | 0.2951 | 0.9965 | **+0.7014** (p = 2.2e−18) |
| `highbit` | 0.2535 | 1.0000 | **+0.7465** (p = 1.6e−17) |
| `popcount4` | 0.2361 | 0.9931 | **+0.7569** (p = 7.2e−20) |

The fixed partition is leaving **70–76 accuracy points** on the table when the generator's
partition changes.

### C. Can a meta-level capture the headroom? — **NO**

| Arm (pooled non-mod4) | Difference vs FIXED | 95% CI | Holm p | Decision |
|---|---:|---|---:|---|
| `DEV_SELECT` | **+0.0113** | [−0.012, +0.035] | 0.328 | **NOT SUPPORTED** |
| `MIXTURE` | **−0.2526** | [−0.277, −0.228] | 2.4e−16 | **NEGATIVE** |

The dev-selected partition chose `mod4` in **23/24 seeds** (and `mod3` once). The mixture is worse
than doing nothing.

## 4. Why the second-order step fails — the precise cause

The selection scores are **1.0 for every candidate partition**:

```json
{"mod4": 1.0, "mod5": 1.0, "mod3": 1.0, "highbit": 1.0, "popcount4": 1.0}
```

Every candidate partition fits its own dev family perfectly. The partition is a property of the
**task generator**, not of the observed `(x, y)` pairs: `a1` is uniform across all partitions, so the
training/validation data carry no signal that identifies which partition generated the held-out
family. Balanced dev accuracy cannot break the tie, and the tie-break picks `mod4`.

This is not a search failure. It is an **identifiability failure**. No selector that reads only the
task data can recover the partition. The headroom is real, but it is not learnable from the
information available at prediction time.

## 5. Consequence for the recursive-improvement programme

| Stage | Status after KSR-106 |
|---|---|
| 1. First external reviewer verified | **YES** — Amanda, scoped offline attestation |
| 2. Public evidence and ledger synchronized | **YES** — canonical ledger + three-tier status |
| 3. Independent engine reproduction | **NO** — offline records only; live engine execution 0 |
| 4. New autonomous discovery mechanism | **PARTIAL** — independent bucket-prior implementation + measured partition headroom |
| 5. Second-order improvement demonstrated | **NOT SUPPORTED** — dev-select +0.0113 n.s.; mixture negative |
| 6. Generational compounding demonstrated | **NOT TESTED** in this campaign |
| 7. Cross-lineage collective advantage | **NOT TESTED** in this campaign |
| 8. Independent replication of the strongest new discovery | **NO** — internal independent implementation only |

The next experiment should not add another selector over the same data. It needs a **new information
channel**: task-family metadata, a meta-dataset with known partitions, or an interactive probe that
reveals the right regime. Without one, the second-order step is information-limited.

## 6. Independent reproduction kit

- `reproduce.py` — a self-contained, stdlib-only reimplementation of the bucket-prior effect and the
  partition headroom. It imports no CAIN engine code.
- `verify_ksr106_offline.py` — recomputes every test from `RESULTS.json` raw rows.
- `PREREGISTRATION.json`, `RESULTS.json`, `MANIFEST.sha256`, `MERKLE_ROOT.txt`.

Run:

```bash
python3 reproduce.py
python3 -I verify_ksr106_offline.py .
```

Expected from `reproduce.py`: FIXED ≈ 0.9965, GLOBAL ≈ 0.0, ORACLE partition headroom ≥ 0.70.

## 7. Limitations

- Constructed microcosm; five candidate partitions; one generator family.
- Dev selection uses balanced dev accuracy, not a learned family-feature model. The result is
  stronger than that: no data-only selector can identify the partition, because the partition is
  not represented in the observations.
- No external reviewer for this campaign; the Amanda attestation covers two different offline
  repositories only.
- No external live engine reproduction. Count: 0.
- The same team writes the generator, baselines and engine.

**Record integrity is not scientific truth. A scoped offline review is not a live reproduction.**
