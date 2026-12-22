# ADR 0002 — argparse and offline HTML

**Status** Accepted. Recorded retrospectively.

**Context** Students need repeatable terminal commands and an interactive visual comparison on a local machine.

**Decision** Use Python argparse for the CLI and export standalone HTML reports. Keep dashboard controls local to each report.

**Consequences** The application needs no running server or additional CLI framework. A new input requires report regeneration. The office-specific views are less flexible than the general analyzer.
