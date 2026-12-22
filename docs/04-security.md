# Security and threat model

## Scope and trust boundaries

PathBreaker accepts local JSON, processes a synthetic graph in memory and writes reports and model artifacts to disk. Protect scenario integrity, model provenance, the developer's workstation and the accuracy of generated reports. Treat incoming files as untrusted. The local operator controls the Python environment, filesystem permissions and browser. No real account, target credentials, network discovery or live changes are required.

| STRIDE category | Example failure | Control or operator action | Evidence and remaining risk |
|---|---|---|---|
| Spoofing | A repeated host ID makes two records appear to represent one asset | Enforce distinct IDs and an existing entry | test_duplicate_host and test_invalid_entry. Source identity is not authenticated. |
| Tampering | Duplicate JSON keys silently alter a cost | Reject repeated keys, invalid references and malformed values | test_duplicate_json_key and test_invalid_target. Valid but misleading scenarios remain possible. |
| Repudiation | Results cannot be traced to an input | Record commit, seed and command with each experiment | Git history and test_reference_seeds support reproduction. Local reports can be overwritten. |
| Information disclosure | A report or commit contains private identifiers | Use fictional data, inspect staged files and exclude generated data and models | Check git status and git diff --cached. Ignore rules cannot protect already tracked files. |
| Denial of service | A large input consumes too much processing time | Limit file and graph sizes, service count and text length | test_file_size, test_graph_limits and test_service_limit. Dense valid graphs may still be expensive. |
| Elevation of privilege | An untrusted serialized model runs code under the operator's account | Rebuild models locally from reviewed code. Never load model files received from strangers. | CI trains locally. This is an operational safeguard. The loader does not authenticate models. |

## Implementation evidence

The loader checks a 2 MiB byte limit. Scenario validation limits hosts to 500, edges to 5,000, services to 128 per list and text fields to 256 characters. The JSON schema and semantic checks enforce positive edge costs, known hosts and valid service inventory. Nonfinite numbers are rejected.

The office dashboard escapes the less-than character in JSON and reads the embedded data with JSON.parse. User-derived table labels use textContent. The regression test checks a literal closing script tag and template markers. It does not exercise every browser or rendering path.

Run `python -m pytest tests/test_security.py -v` for the 15 security cases. The recorded local pip-audit run reported no known vulnerabilities. That snapshot covers the installed Python environment at audit time. Review future advisories and any bundled browser libraries separately.

## If a file looks suspicious

Stop before loading the model or opening the report. Preserve the suspect file separately, review source changes, recreate a clean environment and regenerate artifacts from trusted inputs. If a secret was published, revoke it before cleaning the repository history.
