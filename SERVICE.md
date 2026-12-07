# Server-side evaluator prototype

This service accepts a public GitHub repository URL or a supported proxy preset. It runs a single background job at a time and stores job state under `work/service-jobs/`. It binds to localhost by default; it has no accounts or authentication and is intended for a local demonstration.

## Start

Requirements: Node.js 18+, `npm`, Docker, Go, and an installed, authenticated Codex CLI for GitHub setup jobs. Set `CENKL_CODEX_BIN` if the CLI is not on `PATH`. For preset CENKL runs, also run `scripts/setup-cenkl.sh` first and install the dependencies in [PIPELINE.md](PIPELINE.md).

```sh
cd service
npm install
npm start
```

Open <http://127.0.0.1:8081>. You can also submit JSON to `POST /api/jobs` and poll `GET /api/jobs/{id}`.

```json
{"type":"github","url":"https://github.com/owner/repo"}
```

The service clones a public GitHub repository, records its exact commit, and asks the Codex SDK to write `SETUP_CANDIDATE.md` in that checkout. The worker uses `--ignore-user-config` with plugins and apps disabled so it does not inherit personal knowledge search tools. It runs in workspace-write mode with network access disabled and is instructed not to execute repository code. The job ends at `needs_review`. Read the candidate at `GET /api/jobs/{id}/candidate`. This is a candidate for a human to check and turn into a trusted adapter; arbitrary submitted code is not yet connected to the replay runner. A production deployment needs stronger worker isolation and job authentication.

```json
{"type":"preset","preset":"gost","sample":"model"}
```

Supported automatic presets are `gost`, `vmess`, `vless`, `trojan`, `vless-ws`, and `vision`. `smoke` (the default) replays `examples/flows.json` and saves a capture. `model` generates 200 synthetic flows of 30 TLS records each, runs the existing capture script, invokes `analyze-cenkl.sh`, and writes `report.json`. The report is available at `GET /api/jobs/{id}/report`. Its input is synthetic and its score is only a pipeline check, not a defensible estimate of real-world detectability. NaiveProxy and gRPC require their separate per-flow runner and remain manual.

The service does not run a 12-hour job, or turn agent-generated setup instructions directly into Docker commands. Those steps need reviewed adapters, bounded worker execution, representative input, and report interpretation.

## Hosted submission pilot

The Worker in `hosted/` serves the form and dispatches the submitted repository and configuration notes to GitHub Actions. Keep notes public-safe because workflow logs and the generated adapter follow the testbed repository's visibility. Email addresses stay with the Worker and email provider. The receipt confirms queue acceptance. The Actions run name includes the receipt ID. This workflow checks the three-record replay. The larger CENKL comparison remains available through the existing preset runner.

Enable Actions and add the repository Actions secret `OPENROUTER_API_KEY` and set the repository Actions variable `OPENROUTER_MODEL` to a coding-capable OpenRouter model slug. For example, `moonshotai/kimi-k2.5` and `z-ai/glm-5.3` are paid models; review current provider pricing before use. The current free default is `recursive/flint-v1.1:free`. Use GitHub-hosted runners for both jobs. The first generates an adapter and records the source revision. The second builds that revision on a fresh VM and runs the smoke test. Keep the submission code limited to trusted pilot participants.

From `hosted/`, run `npx wrangler login`. Set each of the following with `npx wrangler secret put NAME`: `SUBMISSION_CODE` (pilot invitation), `GITHUB_TOKEN` (fine-grained token with Actions write scoped to the testbed), `RESEND_API_KEY`, and `RECEIPT_FROM` (verified sender). Run `npx wrangler deploy` and share the printed URL with pilot participants.

## Developer report preview and SMTP delivery

For a completed preset model job, the demo page links to an HTML email preview. The same view is available at `GET /api/jobs/{id}/email-preview`. It uses recorded results and does not call an AI model.

From the repository root, preview an existing `report.json`:

```sh
node service/report-cli.js work/service-jobs/JOB_ID/report.json preview
```

The command writes a readable HTML file next to the JSON report. Optionally set `OPENROUTER_API_KEY` to request a brief AI explanation. Only a compact summary is sent to OpenRouter, never the capture or SMTP credentials. The report labels the explanation as AI-generated. If OpenRouter fails, it still produces the factual report. Review explanations for accuracy.

To configure email, copy the example and edit it with the settings from your SMTP provider:

```sh
cp service/.env.example service/.env
```

Set `SMTP_HOST`, `SMTP_PORT`, `SMTP_FROM` and, if required, `SMTP_USER` and `SMTP_PASSWORD`. Port 587 uses STARTTLS. Set `SMTP_SECURE=true` for implicit TLS (typically port 465). Add `OPENROUTER_API_KEY` and optionally `OPENROUTER_MODEL` to the same file to enable AI explanations in reports. The server uses OpenRouter; the provider and SMTP settings are managed by the server operator, not by developers submitting jobs. Both the service and report command load `service/.env`, regardless of the current working directory. Environment variables already set by your host take precedence. Restart the service after changes.

To send a reviewed report, run:

```sh
node service/report-cli.js work/service-jobs/JOB_ID/report.json send developer@example.com
```

A developer can optionally enter their email when starting a local preset model job. The server then sends the result automatically with its configured SMTP settings. Job status records SMTP acceptance or a delivery failure. The explicit send command requests an AI explanation again when the key is set. Leave the key empty for a deterministic report. SMTP acceptance does not guarantee delivery. The hosted GitHub submission currently performs a smoke test only and does not pass developer email addresses to its workflow or trigger this report command. The full submitted-proxy-to-CENKL-to-email pipeline remains to be connected.

## Local proxy replay demo

Start Docker Desktop and set up CENKL with `scripts/setup-cenkl.sh`. Place Aaron's imported sample at `work/aaron-sample.json` (see [PROXY.md](PROXY.md) for the importer). Then run:

```sh
cd service
npm install
npm start
```

Open <http://127.0.0.1:8081/demo>. Choose GOST, VMess, VLESS, or Trojan. **Run 50 flows** replays the first 50 local connections and verifies them. **Run CENKL analysis** processes the saved proxy-link capture and displays the cumulative score. Fifty connections make an illustrative demo, and the score should not be treated as a reliable estimate. This demo lowers the normal 100-connection minimum; Zeek RTT and CENKL packet-count filters can reduce the number used further. The input and captures remain in `work/`.

The local service shows a follow-up conversation after a GitHub setup candidate is ready. It saves the messages and resumes the same Codex session. This prototype uses the Codex SDK, not OpenCode, and produces setup instructions without executing a build or smoke test. The hosted GitHub workflow separately uses OpenRouter to propose a setup and may retry after smoke-test failures. Conversations need a persistent server filesystem and the original Codex credentials.
