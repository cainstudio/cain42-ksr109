# KSR-109 reproduction

```bash
python3 ksr109.py
python3 -I verify_ksr109_offline.py .
python3 reproduce_ksr106.py
```

Expected: 53 verifier checks, 0 failures; independent substrate: 0.9965 / 0.0000 / 0.2257 / 0.9549.
KSR-109: FIXED 0.2435, ONE PROBE 0.7057, TWO PROBES 0.9232, ORACLE 0.9844.
