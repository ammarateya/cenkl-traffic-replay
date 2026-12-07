# CenKL TLS record replay

For the server-side GitHub submission and evaluator prototype, see [SERVICE.md](SERVICE.md).

This prototype makes two Go programs exchange **dummy data in an ordered list of TLS record sizes and directions**. Both programs read the same flow file. The client sends at client-to-server entries; the server sends at server-to-client entries. At each receiving turn, the program waits for the requested data before moving to the next entry. The server measures the encrypted TLS record length on its connection and reports whether each entry matched.

The direct demo is a local record-size test. The [proxy pipeline](PIPELINE.md) also captures the outer link for GOST, Xray, NaiveProxy, or WebTunnel and runs the published CENKL analysis tools. Neither mode reproduces packet timing or guarantees that a requested TLS record size becomes the same TCP segment size.

## Setup and deployment

The local demo runs on the operator's computer. It replays traffic through an existing proxy configuration and can run CENKL on the captured proxy link. The public submission form is currently paused. The hosted arbitrary-repository workflow runs a short replay test, and the full submission-to-score-to-email path is still being connected.

### Local proxy demo

1. Install Go 1.22 or later, Node.js 18 or later, Docker with Compose, Git, Rust and Cargo, Python 3, and OpenSSL. Start Docker Desktop or the Docker daemon.
2. Clone this repository and open its directory:

   ```sh
   git clone https://github.com/ammarateya/cenkl-traffic-replay.git
   cd cenkl-traffic-replay
   ```

3. Download the pinned CENKL source and model and build its analysis tool:

   ```sh
   scripts/setup-cenkl.sh
   ```

4. Import a locally available five-column TLS sample. The sample is private and is not included in the repo. It needs at least 50 connections for the demo:

   ```sh
   go run ./cmd/cenkl-sample-import -input /path/to/sample.tsv -output work/aaron-sample.json
   ```

   The importer assumes the supplied lengths exclude the five-byte TLS header. It adds five bytes. Direction 1 is client to server and 0 is server to client. See [PROXY.md](PROXY.md) for the input format.

5. Start the service:

   ```sh
   cd service
   npm install
   npm start
   ```

6. Open <http://127.0.0.1:8081/demo>, choose GOST or an Xray configuration, and select **Run 50 flows**. Expand each flow to inspect the requested and observed TLS record sizes. Select **Run CENKL analysis** to analyze the saved proxy-link capture. The small sample is for demonstration, not a stable detectability estimate.

Private samples, captures and job outputs are stored in the ignored `work/` directory. See [PIPELINE.md](PIPELINE.md) for capture and scoring details.

### GitHub Actions

Fork the repository and enable Actions in the fork. From its Actions tab:

- **Combined CENKL batch test** downloads a public CESNET sample, replays two batches through GOST, scores them and merges their histograms before calculating one combined score. Download the results artifact from the run.
- **Four-hour GOST throughput** measures verified replay throughput and saves a CSV. Its captures are deleted after verification, so that workflow cannot score the completed run.
- **Submitted proxy smoke test** takes a public GitHub repository and setup notes. Add an OpenRouter key as the repository Actions secret `OPENROUTER_API_KEY` or `OPENROUTER`. Set the repository Actions variable `OPENROUTER_MODEL` to a coding-capable model slug such as `moonshotai/kimi-k2.5` or `z-ai/glm-5.3`, according to your budget. The workflow proposes a Docker setup and tests a three-record replay. It can retry using test feedback. The new retry path is still being validated.

The CESNET converter treats packet sizes as surrogate TLS record sizes. It does not recreate the original packet timing.

### Server settings and reports

For SMTP report delivery, copy the example configuration and fill in the operator's SMTP and optional OpenRouter settings:

```sh
cp service/.env.example service/.env
```

The local service loads this file at startup. A developer may enter an email address for a local preset model run. Automatic scoring and email delivery for an arbitrary submitted repository are not yet connected. See [SERVICE.md](SERVICE.md) for the exact settings, report preview and delivery commands, and hosted pilot configuration.

## Demo page

With Docker Desktop running, start the local demo from this repository's root:

```sh
go run ./cmd/cenkl-demo
```

Open [http://127.0.0.1:8080](http://127.0.0.1:8080). Choose 20, 100, or 500 events and click **Generate and run**. The page saves a random flow under `work/`, runs the two containers, and compares every server log entry with the saved directions and sizes. It shows the match count, a button to view server logs, and a link to download the saved flow. The demo runs only on your computer and uses a dedicated Docker Compose project that it cleans up after each run. The random flow is for demonstration, not a substitute for CenKL's traffic model.

**Continuous mode** repeatedly generates and verifies flows of 1 to 100 records, with length chosen uniformly. Click **Start**, watch the flow and record counts update, then click **Stop**. The active flow completes before the containers stop. Every flow is saved as `work/demo-flow-<seed>.json`, its server log as `work/demo-server-<seed>.log`, and a JSON Lines journal lists completed flows with timestamps and file paths. Download the journal from the page or find it at `work/demo-continuous-<timestamp>.jsonl`. A failed flow stops the mode and displays the error; completed entries remain saved. This mode is bounded by available disk space and is intended for local demonstrations.

## Run on one computer

You need Go 1.22 or newer and OpenSSL. From the repository root, create a local test certificate:

```sh
mkdir -p work
openssl req -x509 -newkey rsa:2048 -nodes -keyout work/server-key.pem -out work/server-cert.pem -days 1 -subj '/CN=localhost' -addext 'subjectAltName=DNS:localhost,IP:127.0.0.1'
```

In Terminal 1, start the server:

```sh
go run ./cmd/cenkl-server
```

In Terminal 2, run the client:

```sh
go run ./cmd/cenkl-replay
```

Both use [`examples/flows.json`](examples/flows.json) by default. The example requests a 1,000-byte client record, a 500-byte client record, then a 1,400-byte server record. The server prints `expected_record` and `observed_record` for each entry and exits after the flow finishes. The certificate files stay in `work/`, which Git ignores.

To run the **two-container version**, follow [DOCKER.md](DOCKER.md). The containers communicate through Docker's private network on port 9000; the port is not published to the host.

To run the **four-container GOST proxy experiment**, follow [PROXY.md](PROXY.md). For all proxy configurations, captures, and CENKL comparison, follow [PIPELINE.md](PIPELINE.md).

For an outer-link PCAP and a one-hour or unlimited sequence of saved flows, use the capture runner in [PROXY.md](PROXY.md). The HTML page is a separate direct replay demo and does not capture proxy packets.

Aaron's five-column TLS record sample has its own importer, [documented in PROXY.md](PROXY.md). It adds the missing 5-byte TLS header to each supplied size. This is different from the older [CenKL model CSV importer](CENKL_IMPORT.md), whose signed values come from a TCP packet payload model.

## Use another flow list

Pass the **same JSON file to both programs** with `-input PATH`. One flow opens one TLS connection. Events are processed in list order:

```json
{
  "flows": [
    {
      "id": "example",
      "events": [
        {"direction": "client_to_server", "size": 1000},
        {"direction": "server_to_client", "size": 100},
        {"direction": "client_to_server", "size": 500}
      ]
    }
  ]
}
```

`size` is the **full encrypted TLS 1.3 record length**, including its 5-byte header and encryption overhead. The supported range is 23 through 16,406 bytes. The programs subtract 22 bytes of TLS overhead to determine how many dummy data bytes to send for each record. A one-byte readiness signal is sent after the handshake so the server starts measuring before the first scheduled record; that signal is excluded from the comparison log but would appear in a full network capture. It must be accounted for before using this setup to evaluate a proxy with CenKL.

The optional [CenKL CSV importer](CENKL_IMPORT.md) converts signed size/direction CSV rows into this JSON format. CenKL's generated sizes are based on **TCP packet payloads**, so treating those numbers as TLS record sizes is only a provisional mapping. It needs review before using imported flows as research data.

## Verify the code

```sh
go test ./...
```

See [DESIGN.md](DESIGN.md) for the design and remaining research decisions.
