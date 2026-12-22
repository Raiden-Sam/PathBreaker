# Local operations

## Install and check

Use Python 3.13, Git and the [clean setup instructions](../README.md#quick-start). No hosting account, database migrations, API keys or application environment variables are required. GitHub Actions uses a temporary Ubuntu runner. Inspect [.gitignore](../.gitignore) before committing new outputs.

## Restart exercise

1. Record `git rev-parse --short HEAD` and the output of `python -m pathbreaker.cli analyze`.
2. Close the terminal. Reopen PowerShell at the same project root and run `.\.venv\Scripts\Activate.ps1`.
3. Run `python -m pathbreaker.cli validate` and repeat the analysis. Expect 8 reachable hosts, cost 5 and two routes in the original office. Confirm the target and inputs match.
4. Record the result and the revision under test.

### Windows restart result before tagging

After restarting VS Code, validation reported 8 hosts and 8 connections. All 8 hosts were reachable from web01. The two routes to db01 cost 5 and 10, matching the earlier baseline. The minimum cut contained two incoming links to db01. All 115 tests passed in 6.67 seconds. Git reported a clean working tree synchronized with origin/main.

[CI run 3](https://github.com/Raiden-Sam/PathBreaker/actions/runs/51152936199) passed for the documentation revision 63fad8a. The release tag has its own workflow run.

## Back up and recover

Keep a separate copy of custom scenarios, experiment seeds, generated CSV results and screenshots before regeneration. Git does not restore ignored files. HTML generation can overwrite the previous report. Keep locally trained models only in trusted storage.

For a clean recovery, clone into a new folder, select a known passing commit, create a fresh virtual environment and rebuild both pipelines from the README. Run pytest and compare the reference output before replacing any working copy. To inspect an older revision without altering the current branch, use a separate Git worktree.

```powershell
git worktree add --detach ..\PathBreaker-check 5570dc0
```

That commit is the first observed passing CI revision. For future releases, use the verified release tag instead. Rebuild ignored artifacts in the new folder.

## Release checklist

Review staged files, rerun tests and check the CI job on the exact release revision. Verify the documentation links and screenshots. Record a 3–5 minute demo and confirm it opens for the reviewer. Update the changelog and create the release tag only after reviewing the final contents. Confirm the tag's workflow passes.
