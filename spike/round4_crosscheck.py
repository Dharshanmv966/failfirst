"""Independently count first failures inside a quarter-suite budget."""
import json
from collections import defaultdict
from spike.common import RESULTS


def check(rows, body):
    counts = defaultdict(lambda: [0, 0])
    for folder, cohort in (("mutants", "mutants"), ("reconstructed", "reconstructed A")):
        for path in (RESULTS / "round4" / folder).glob("*.jsonl"):
            for line in path.read_text().splitlines():
                case = json.loads(line)
                if case["reason"] != "kept":
                    continue
                variants = [(cohort, case["scores"])]
                if case.get("variant_b") == "kept":
                    variants.append(("reconstructed B", case["b_scores"]))
                for group, scores in variants:
                    for score in scores:
                        for repo in (case["repo"], "pooled"):
                            pair = counts[group, repo, score["method"]]
                            pair[0] += 4 * score["first_position"] <= score["total_tests"]
                            pair[1] += 1
    table = {(r["cohort"], r["repo"], r["method"]): r["budget"]["25"][0][:2]
             for r in rows if r["bucket"] == "all"}
    if table != counts:
        raise ValueError("STOP: independently counted recall differs from the report aggregates")
    for (group, repo, method), (h, n) in counts.items():
        if method == "coverage_lines":
            hits, total = counts[group, repo, "original"]
            expected = f"| {group} | {repo} | {h}/{n} | {hits}/{total} |"
            if expected not in body.splitlines():
                raise ValueError("STOP: independent count differs from rendered table: " + expected)
    return counts


if __name__ == "__main__":
    from spike.common import read
    verified = check(read("round4/metrics"), (RESULTS / "feasibility_report.md").read_text())
    for (group, repo, method), (hits, n) in verified.items():
        if repo == "pooled" and method == "coverage_lines":
            print(group, hits, "/", n)
