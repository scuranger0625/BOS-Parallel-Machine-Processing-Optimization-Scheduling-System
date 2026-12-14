# BOS 2026-12-15 revision (R1, research draft)

This directory is an overlay for the December 11 public release, not a replacement for the submitted manuscript CAIE-D-26-10331. The original main branch is preserved.

## Files
- `bos/adaptive.py`: experimental overlap-aware, state-dependent delay-sensitivity dispatch and a recovery controller.
- `bos/restore.py`: deadline-safe restoration of reference order inequalities.
- `run_1215_audit.py`: paired comparisons and stratified bound audit.
- `stratified_1211.csv`: verified recount of the original exact-instance results, not new experiments.

## What changed
The old aggregate bound-tightness statistic (663/708) hides a substantial difference: 588/588 when the exact minimum disruption V*=1; 74/111 when V*=2; 1/9 when V*=3. For V*>=2 the combined rate is 75/120 (62.5%). The aggregate must not be used as evidence of uniformly tight bounds.

The new nominal priority evaluates the propagation of a one-unit deferral in a capacity-relaxed residual DAG, with actual overlap lags retained. It measures a surrogate, not exact counterfactual makespan cost. The classical work-conserving list-scheduling bound is shared by all priorities.

The recovery controller compares reference-order and BOS list schedules, applies the same deadline-safe restoration postprocessing to both, and considers critical-block search when needed. Restoration adds back reference inequalities only if a feasible on-time schedule remains; the violated set can only shrink. An incumbent whose disruption equals a valid lower bound certifies optimal disruption. A search failure without a valid infeasibility proof is UNKNOWN.

## Reproduction
Extract the 2026-12-11 BOS-Deadline-Recovery public ZIP. Copy the two Python modules to its bos/ directory, and the audit script to the extracted root. Install the release dependencies and run:

    python run_1215_audit.py

The script uses all 734 small scenarios needing recovery (708 known recoverable, 26 known infeasible), and every tenth row of the 2250 large scenarios needing recovery (225 rows). It writes raw and summary JSON. The full large suite, PSPLIB rerun, equal-wall-clock comparisons and complete revised manuscript are not yet certified by this release. Do not cite new performance numbers until the script has been successfully run and results checked.
