# ADR 0001 — Local JSON scenarios

**Status** Accepted. Recorded retrospectively.

**Context** The reference graph needs to be readable and reproducible without live network access.

**Decision** Keep the reference scenario and schema in Git. Validate input and construct the directed graph in memory. Use seeds for generated training graphs.

**Consequences** A reviewer can inspect individual edges and reproduce simulations. Large or concurrent edits would require stronger storage and coordination. Generated data must be rebuilt.
