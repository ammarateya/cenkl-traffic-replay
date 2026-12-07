#!/usr/bin/env python3
"""Replay and score two CESNET batches, then merge their CENKL histograms."""
import json
import os
import runpy
import shutil
import subprocess
from pathlib import Path

work = Path("work")
out = work / "combined-test"
profiles = out / "profiles"
profiles.mkdir(parents=True, exist_ok=True)
convert = runpy.run_path("scripts/import-cesnet.py")["convert"]
upstream = Path(os.environ.get("CENKL_UPSTREAM", work / "cenkl-upstream")).resolve()
obfs = upstream / "cenkl/target/release/obfs"
model = upstream / "models/size_direction/markov_order_1/hist.bin"
skip = 0
results = []
for batch in range(1, 3):
    sample = out / f"input-{batch}.json"
    convert(work / "source.h5", sample, 100, skip)
    skip = int(json.loads(sample.read_text())["flows"][-1]["id"].rsplit("-", 1)[1])
    before = set(work.glob("proxy-run-*"))
    subprocess.run(["bash", "scripts/run-proxy.sh", "once", str(sample)], check=True)
    directory, = set(work.glob("proxy-run-*")) - before
    subprocess.run(["bash", "scripts/analyze-cenkl.sh", str(directory)], check=True,
                   env={**os.environ, "MIN_OUTER_FLOWS": "1"})
    outer = len((directory / "obfuscation.filtered.log").read_text().splitlines()) - 1
    cumulative = json.loads((directory / "divergence-cumulative.json").read_text())
    shutil.copyfile(directory / "proxy-hist.bin", profiles / f"batch-{batch}.bin")
    results.append({"batch": batch, "verified_input_flows": 100, "zeek_accepted": outer,
                    "cumulative_kl_45": cumulative[-1]})
    # Keep the capture until the batch analysis has succeeded and the histogram is saved.
    shutil.rmtree(directory)

combined = out / "combined-hist.bin"
divergence = out / "combined-divergence.bin"
subprocess.run([str(obfs), "histograms", "merge", "--input", str(profiles), "--output", str(combined)], check=True)
subprocess.run([str(obfs), "histograms", "divergence", "--left", str(combined), "--right", str(model), "--output", str(divergence)], check=True)
output = subprocess.check_output([str(obfs), "divergence", "cumulative", "--input", str(divergence)], text=True)
combined_scores = json.loads(output)
summary = {"input": "CESNET packet sizes mapped to TLS records (surrogate)", "batches": results,
           "combined_verified_inputs": sum(r["verified_input_flows"] for r in results),
           "combined_zeek_accepted": sum(r["zeek_accepted"] for r in results),
           "combined_cumulative_kl_45": combined_scores[-1],
           "note": "The model additionally filters flows with fewer than 10 TLS data packets."}
(out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
print(json.dumps(summary, indent=2))
