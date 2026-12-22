# ADR 0003 — Evaluate by scenario

**Status** Accepted. Recorded retrospectively.

**Context** Hosts on the same network share topology. A random split of individual hosts can place related records in training and evaluation.

**Decision** Hold out complete scenarios in five folds. Compare the five highest-ranked assets with the CVSS ordering. Train the final model on all scenarios only after evaluation.

**Consequences** Results describe review quality on synthetic networks. Scenarios with few positive labels limit achievable Precision@5. Report the attainable ceiling and individual ranking errors alongside the mean.
