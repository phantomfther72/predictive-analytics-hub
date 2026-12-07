# Remote Execution and Data-Acquisition Standard

## Why this exists

The ChatGPT analysis container may not have outbound DNS or general internet access. A failed hostname lookup in that container is an environment restriction, not proof that the source provider is unavailable. Repeatedly retrying the same network call from the same environment is not a recovery strategy.

For network-dependent research, split the work into acquisition and analysis:

1. **Acquire externally:** use a GitHub-hosted Actions runner to reach public data providers.
2. **Package with provenance:** preserve the provider's original bytes, retrieval timestamp, source URL, row/date coverage, and SHA-256 hashes.
3. **Transfer:** download the workflow artifact and attach/materialize it into the analysis environment.
4. **Analyze locally:** run validation, joins, modelling, statistics, and report generation without requiring outbound internet.

## XAU/USD macro retrieval workflow

- Workflow: `.github/workflows/xauusd-fred-download.yml`
- Branch: `codex/xauusd-research-v0-2`
- GitHub Actions page: https://github.com/phantomfther72/predictive-analytics-hub/actions/workflows/xauusd-fred-download.yml
- Artifact name: `pulse-lab-fred-snapshot`
- Artifact retention: 14 days
- Series: `DTWEXBGS`, `DFII10`, `T10YIE`, `DEXSFUS`, `DCOILWTICO`

### Re-run procedure

1. Open the Actions page above.
2. Select **PULSE/LAB FRED Data Retrieval**.
3. Select branch `codex/xauusd-research-v0-2` in the **Run workflow** selector.
4. Click **Run workflow**.
5. Open the completed run and download the `pulse-lab-fred-snapshot` artifact before its 14-day expiry.
6. Verify the SHA-256 values against `retrieval_manifest.json` before using the CSVs.
7. Merge the series on observation date, preserving missing values. Do not zero-fill or interpolate.

The workflow retries each source request up to three times and records failed series in the manifest. A failed download or validation should fail the workflow; it must not be silently replaced by stale or synthetic data.

## Data safety and licensing

The repository is public. Do not put private, licensed, customer, personal, or provenance-unclear raw inputs into this repository or its Actions artifacts. The XAU/USD input is intentionally kept outside the public repository until its vendor and redistribution permissions are verified.

For private inputs, keep data local and use the supplied PowerShell runner, or move it to a private, access-controlled data store and pass only a short-lived signed download URL to a runner. Never place credentials or signed URLs directly in workflow YAML, source control, logs, or reports.

FRED series can originate from different providers and may be revised. Retain source attribution, retrieval timestamps and hashes. This workflow captures current FRED downloads; it does not reconstruct historical real-time vintages through ALFRED.

## Reuse for future Predictive Pulse research

Use this pattern whenever the ChatGPT execution environment blocks outbound network access:

- **Public source, small/moderate data:** acquire with GitHub Actions; transfer the artifact into the analysis environment.
- **Private or licence-restricted data:** acquire and process on a private/local runner; do not route it through the public repository.
- **Heavy or long-running computation:** move the code and tests into a controlled Actions job, pin the runtime/dependencies, and upload results plus logs as an artifact.
- **Provider outage or throttling:** use bounded retries and a previously archived, hash-verified snapshot only when its retrieval date is appropriate for the research design. Mark stale snapshots explicitly.

Keep the workflow's commands and job profiles in reviewed source files. Do not expose arbitrary shell-command inputs through workflow dispatch.

## Verified test

The initial FRED retrieval workflow completed successfully on the GitHub-hosted Ubuntu runner on 7 December 2026. It downloaded and validated all five series and uploaded the raw snapshots with a retrieval manifest. The resulting artifact was imported into the analysis environment, where the v0.2 macro comparison completed and its three unit tests passed.

Run record: https://github.com/phantomfther72/predictive-analytics-hub/actions/runs/47938091879
