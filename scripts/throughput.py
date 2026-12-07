"""Time sequential GOST batches including conversion, Compose startup and capture."""
import json
import runpy
import shutil
import subprocess
import time
from pathlib import Path

convert = runpy.run_path("scripts/import-cesnet.py")["convert"]
work = Path("work")
sample = work / "batch.json"
total = skip = cycles = 0
start = time.monotonic()
with (work / "throughput.csv").open("w", buffering=1) as journal:
    def checkpoint(line):
        print(line)
        print(line, file=journal)

    checkpoint("elapsed_seconds,verified_total,flows_per_second,dataset_cycle,last_row")
    while time.monotonic() - start < 14400:
        sample.unlink(missing_ok=True)
        try:
            convert(work / "source.h5", sample, 1000, skip)
        except ValueError as error:
            if not skip or not str(error).startswith("only "):
                raise
            cycles += 1
            skip = 0
            continue
        skip = int(json.loads(sample.read_text())["flows"][-1]["id"].rsplit("-", 1)[1])
        before = set(work.glob("proxy-run-*"))
        result = subprocess.run(["bash", "scripts/run-proxy.sh", "once", str(sample)],
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        if result.returncode:
            raise SystemExit(result.stdout[-2000:])
        directory, = set(work.glob("proxy-run-*")) - before
        row = (directory / "journal.tsv").read_text().splitlines()[-1].split("\t")
        if row[2:5] != ["1000", "1000", "verified"]:
            raise SystemExit("Batch verification failed")
        total += 1000
        elapsed = time.monotonic() - start
        checkpoint(f"{elapsed:.2f},{total},{total/elapsed:.3f},{cycles},{skip}")
        shutil.rmtree(directory)
