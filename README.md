# CAIN-43 / KSR-109 — ACTIVE-PROBE

**AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · EXTERNAL LIVE ENGINE REPRODUCTIONS: 0**

KSR-107 left a 0.2822 oracle gap with one arbitrary probe. KSR-109 tests query-by-committee probe design and one vs two probes, on the same 8 evaluation tasks.

| Arm (pooled non-mod4) | Accuracy |
|---|---:|
| FIXED mod4 | 0.2435 |
| RANDOM_PROBE | 0.6615 |
| ACTIVE_PROBE | 0.7057 |
| **TWO_ACTIVE** | **0.9232** |
| ORACLE_P | 0.9844 |
| COLD | 0.0000 |

- Two probes vs one: **+0.2174** (Holm p = 1.2e−5) — **CONFIRMED**
- Two probes vs random: **+0.2617** (p = 6.5e−6) — **CONFIRMED**
- Active one probe vs random: **+0.0443** (p = 0.577) — **NOT SUPPORTED**
- Two probes vs oracle: **−0.0612** (p = 0.112) — point estimate below SESOI, not formally non-inferior

**Finding:** probe *count* closes the gap, not the disagreement criterion. Two probes reduce partition-selection error from 38.5% to 8.3%.

This is a bounded second-order gain in a constructed microcosm. Not general RSI, not Level E, not an external live reproduction. No OMEGA seal. Amanda's scoped offline attestation does not cover this campaign.

## Verify

```bash
python3 -I verify_ksr109_offline.py .
# 53 checks, 0 failures

python3 ksr106/reproduce.py
# 0.9965 / 0.0000 / 0.2257 / 0.9549 — independent substrate reproduction
```

Merkle root: `12774202ae72898d602d82e2dbf6d93f7699b8b55bdf5d132ffa0c525ab7ead0`

## External audit scope (2026-12-08)

Signed external audit: **100 public cainstudio repositories**, **165 standalone offline verifiers PASSED**, 3 private-source scripts gated. Ed25519 signature verified in `cainstudio/cain-42-external-review-ledger`. **Reviewer independence: NOT ESTABLISHED** per the ledger's `REVIEW_STATUS.json`; verified independent replications remain **0**. This campaign is not in the signed scope list. Withheld-source live engine re-executions: **0**.

AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED
