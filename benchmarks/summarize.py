"""Render laptop measurements from k6 exports and PostgreSQL plans."""
import json
from pathlib import Path

DIR = Path(__file__).resolve().parent


def read(name):
    return json.loads((DIR / name).read_text())


def report():
    cfg = read("config.json")
    host = read("machine.json")
    container = read("container.json")
    hw = host["hardware"]
    size = json.loads((DIR.parent / "results/round4/screens/pypa_packaging.jsonl").read_text().splitlines()[0])["test_count"]
    lines = ["# Local service benchmarks", "",
             f"Laptop measurements on a {hw['machine_name']} with {hw['chip_type']}, {host['logical_cpus']} logical CPUs, "
             f"{hw['physical_memory']} RAM and macOS {host['host']}. The Docker Linux guest reported {container['cpus']} CPUs. "
             "Client and service shared the laptop. Each configuration ran once, in increasing worker order, against a growing database. "
             "Short runs, warm caches, client CPU and worker startup can affect comparisons. These are service request timings.",
             "", "The ingest scenario ramped from " + str(cfg["ingest"]["startRate"]) + " through "
             + " to ".join(str(stage["target"]) for stage in cfg["ingest"]["stages"]) + " offered requests/s. "
             f"Duplicate storms used {cfg['duplicate']['vus']} concurrent clients with one pre-existing key. Downloads and stats "
             f"used {cfg['stats']['vus']} clients each. A download checked the entire gzip body. Large ingest sent "
             f"{size:,} synthetic outcomes per unique run from a single client, matching the Round 4 packaging collection size. "
             "Each scenario checked both response semantics and the expected change in stored run count.",
             "", "| API workers | Scenario | Requests | p50 ms | p95 ms | p99 ms | Completed req/s | HTTP errors |",
             "|---:|---|---:|---:|---:|---:|---:|---:|"]
    results = {}
    for workers in cfg["workers"]:
        for scenario in ("ingest", "duplicate", "download", "stats", "large"):
            m = read(f"raw/{workers}w-{scenario}.json")["metrics"]
            latency, req = m["http_req_duration"], m["http_reqs"]
            results[workers, scenario] = req["rate"]
            lines.append(f"| {workers} | {scenario} | {req['count']} | {latency['med']:.2f} | "
                         f"{latency['p(95)']:.2f} | {latency['p(99)']:.2f} | {req['rate']:.2f} | "
                         f"{100*m['http_req_failed']['value']:.2f}% |")
    plans = read("plans.json")
    lines.extend(["", "## Database plans", "",
                  f"EXPLAIN ANALYZE with buffers on a transaction-local copy of {plans['rows']:,} measured rows. "
                  "The before scan had no indexes. The after scan had the service's run lookup and rank indexes. "
                  "The sample targets the load-test repository. Each timing is a single execution.",
                  "", "| Query | Before plan | Before ms | After plan | After ms |", "|---|---|---:|---|---:|"])
    def scans(plan):
        return [plan["Node Type"]] + [n for p in plan.get("Plans", []) for n in scans(p)]
    for name, pair in plans["queries"].items():
        before, after = (pair[key][0] for key in ("before", "after"))
        lines.append(f"| {name} | {' / '.join(scans(before['Plan']))} | {before['Execution Time']:.3f} "
                     f"| {' / '.join(scans(after['Plan']))} | {after['Execution Time']:.3f} |")
    waits = read("waits.json")
    active = [w for w in waits if w["active_sessions"]]
    blocked = [w for w in active if w["auth_waiters"]]
    lines.extend(["", "## Bottleneck and next experiment", "",
                  f"During the four-worker run, {len(blocked)} of {len(active)} samples with active database sessions "
                  f"showed a lock wait on the per-token rate-counter update. The peak was {max(w['auth_waiters'] for w in waits)} "
                  "simultaneous waiters on that update. Authenticated reads also write this shared row. "
                  "The single-repository workload concentrates contention. A follow-up should compare multiple active tokens "
                  "and a sharded limiter with equivalent quotas before changing the deployment.",
                  "", f"The large-body endpoint completed {results[1,'large']:.2f} requests/s with one worker and "
                  f"{results[4,'large']:.2f} with four. One load client serializes those requests. "
                  "Separating client JSON encoding, server validation and database write time would locate the dominant cost. "
                  "These runs do not establish a service capacity ceiling or a CI time saving.",
                  "", "## Reproduce", "",
                  "Start the dedicated local Compose stack as in the README. Provision example/bench and set TOKEN_FILE to its private token file. "
                  "Set RATE_PER_MINUTE high enough for the offered load. For each worker setting, export API_WORKERS, "
                  "run `docker compose -p failfirst-mvp up -d --wait api`, check /health and invoke "
                  "`python -m benchmarks.run \"$API_WORKERS\"`. Use a private database containing only synthetic workload data. "
                  "Capture waits.sql during the final run and plans.sql afterwards using psql -qAtX -v ON_ERROR_STOP=1. "
                  "Save the outputs as waits.json and plans.json under benchmarks. Run `python -m benchmarks.summarize`.",
                  "", "Sources include [k6 exports](../benchmarks/raw/), [workloads](../benchmarks/config.json), "
                  "[machine](../benchmarks/machine.json), [container](../benchmarks/container.json), "
                  "[wait samples](../benchmarks/waits.json), [plans](../benchmarks/plans.json) and the "
                  "[packaging screen](../results/round4/screens/pypa_packaging.jsonl)."])
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    (DIR.parent / "docs/benchmarks.md").write_text(report())
