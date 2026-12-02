"""Replay first-parent commits. Parent features are captured in a different checkout."""
from concurrent.futures import ThreadPoolExecutor
from failfirst.diff import changed_lines
from spike.common import (Blocked, COLLECT, Checkout, FLAKY, INSTALL, git,
                          record, save, workers)
from spike.comparison import classify
from spike.harness import prepare
from spike.stage2 import run_rows


def pairs(bare, tip, limit):
    lines = git(["rev-list", "--first-parent", "--parents", f"--max-count={limit}", tip], bare)
    return [(parts[0], parts[1] if len(parts) > 1 else None)
            for parts in (line.split() for line in reversed(lines.splitlines()))]


def replay(bare, repo, sha, parent, roots, timeout, source="historical", case=None,
           prepare_tree=prepare, evidence_dir="real", require_green=False):
    group = case or repo.replace("/", "_") + "-" + sha
    meta = dict(repo=repo, commit_sha=sha, parent_sha=parent, source=source, defect_group_id=group)
    key = evidence_dir + "/" + group
    prior, first, repeat, changed, failures = [], [], [], [], []
    points = {}
    detail, phase, complete = None, "resolve_parent", False
    try:
        if not parent:
            raise Blocked("no_parent", "Root commit has no previous suite")
        changed = git(["diff", "--name-only", parent, sha], bare).splitlines()
        points = changed_lines(bare, parent, sha)
        phase = "parent"
        with Checkout(bare, parent) as tree:
            prior = run_rows(tree, prepare_tree(tree), roots, timeout,
                             {**meta, "commit_sha": parent, "parent_sha": None}, "prior", True)
        if require_green and any(r["outcome"] == FLAKY for r in prior):
            raise Blocked("control_failed", "Fixed control had failing tests")
        phase = "candidate"
        with Checkout(bare, sha) as tree:
            env = prepare_tree(tree)
            measured = next((r["wall_s"] for r in prior if r["record_type"] == "suite"), None)
            candidate_timeout = min(timeout, 3 * measured) if measured is not None else timeout
            first = run_rows(tree, env, roots, candidate_timeout, meta, "first")
            if any(r["outcome"] == FLAKY for r in first):
                phase = "confirmation"
                repeat = run_rows(tree, env, roots, candidate_timeout, meta, "repeat")
        reason, failures = classify(prior, first, repeat)
        complete = True
    except Blocked as exc:
        reason, detail = exc.reason, exc.detail
    save(key, prior + first + repeat)
    return record("change", **meta, run_id=group, reason=reason, detail=detail, phase=phase,
                  replay_complete=complete, candidate_suite_completed=bool(first), prior=key, prior_run="prior",
                  evidence=key, files=changed, changed_lines={p: sorted(v) for p, v in points.items()}, failing_ids=failures,
                  outcome={"collection_error": COLLECT, "install_error": INSTALL}.get(reason))


def batch(bare, repo, tip, roots, timeout, limit):
    def one(pair):
        return replay(bare, repo, *pair, roots, timeout)
    with ThreadPoolExecutor(max_workers=workers()) as pool:
        return list(pool.map(one, pairs(bare, tip, limit)))
