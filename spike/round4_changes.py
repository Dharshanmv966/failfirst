"""Mine and describe production reversals and their fix-aware tests."""
import ast
from pathlib import PurePosixPath

from spike.common import git
from spike.round4_sources import PROJECTS

# Reviewed subjects from the pinned histories. Include ordinary behavioral fixes.
# Only the intersection with message, date, production and test criteria is used.
REVIEWED = {
    "pallets/click": "c53d373 f67c2bb 07c909f 762c97e 82f377c 0551bf5 0f71fe7 7d05a59 ffd43e9 70c673d afc86c7 61f8101 af2da1e 20280d4 449d38f aa4a38e e002dbc",
    "pallets/jinja": "66587ce9 ee832194 e45bc745 56a72464 7232b824 679af7f8 1655128c 051df10c",
    "pypa/packaging": "cf2cbe2 a716c52 c52d2b3 c1346df e120b49 a6c9bc4 068a0b5 30554f5 150c9a6",
    "pallets/flask": "7203feab de8429ff e82db2ca 4995a775 1af8f957 1d5abfad bda295d3 cabda593 d7b6c1f6",
    "pallets/werkzeug": "afc4ea7b 7326de64 b28001e0 f516c400 7ab3823f a3a313a3 89ce5e5a 15cf425c f01c6cd5",
    "python-attrs/attrs": "6c89173 1921da6 6fda0a4 09161fc f5683b8 88e2896 fd7538f fd9ff13",
    "pallets/itsdangerous": "876ce6f",
}


def classify(paths, roots):
    prod = sorted(p for p in paths if p.startswith("src/") or any(p == r or p.startswith(r + "/") for r in roots))
    tests = sorted(p for p in paths if PurePosixPath(p).parts[0] in {"tests", "testing"})
    return prod, tests


def mine(bare, repo, release):
    # Supplement short release histories with reviewed, pinned later histories.
    history_ref = {"pallets/click": "refs/tags/8.5.1", "pallets/flask": "49943b5a94413a530761350f04e896f76e8d620e"}.get(repo, release)
    history = git(["log", "--no-merges", "--since=2022-12-01", "--format=%H", "-i",
                   "--extended-regexp", "--grep=fix|bug|regression", history_ref], bare)
    jobs = []
    for sha in history.splitlines():
        if not any(sha.startswith(prefix) for prefix in REVIEWED.get(repo, "").split()):
            continue
        before = git(["rev-parse", sha + "^1"], bare)
        paths = git(["diff", "--no-renames", "--name-only", "-z", before, sha], bare).rstrip("\x00").split("\x00")
        prod, tests = classify(paths, PROJECTS[repo][1])
        if tests and any(p.endswith(".py") for p in prod):
            jobs.append(dict(parent_sha=sha, pre_fix_sha=before, files=prod, test_files=tests,
                             changed_files=paths, defect_group_id="reverse-" + sha))
    return jobs


def definitions(source):
    """Map pytest's class/function names to source, including decorators and params."""
    lines = source.splitlines()
    found = {}
    def visit(nodes, prefix):
        for node in nodes:
            if isinstance(node, ast.ClassDef):
                visit(node.body, prefix + node.name + "::")
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                start = min([node.lineno] + [d.lineno for d in node.decorator_list])
                found[prefix + node.name] = "\n".join(lines[start - 1:node.end_lineno])
    visit(ast.parse(source).body, "")
    return found


def fix_aware(bare, job, nodes):
    affected = set()
    for path in job["test_files"]:
        candidates = [n for n in nodes if n.partition("::")[0] == path]
        if not candidates:
            continue
        revisions = [job["pre_fix_sha"], job["parent_sha"]]
        if not path.endswith(".py") or not git(["ls-tree", revisions[0], "--", path], bare):
            affected.update(candidates)
            continue
        old, new = (definitions(git(["show", f"{sha}:{path}"], bare)) for sha in revisions)
        for node in candidates:
            name = node.partition("::")[2].split("[", 1)[0]
            if name not in new or old.get(name) != new[name]:
                affected.add(node)
    return affected


def buckets(files, diff_lines, seen):
    labels = ["small" if diff_lines <= 10 else "large"]
    if len(files) > 1:
        labels.append("multi-file")
    if set(files) - seen:
        labels.append("absent-file")
    return labels
