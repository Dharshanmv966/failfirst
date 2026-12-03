"""Immutable release inputs and acquisition for the generalization study."""
from spike.common import Blocked, git, mirror, read, record, save

# Actual import roots also define the production tree for historical reversals.
PROJECTS = {
    "pallets/click": ("8.1.8", ("src/click",)),
    "pallets/jinja": ("3.1.6", ("src/jinja2",)),
    "pypa/packaging": ("24.2", ("src/packaging",)),
    "python-attrs/attrs": ("24.3.0", ("src/attr", "src/attrs")),
    "pallets/werkzeug": ("3.1.3", ("src/werkzeug",)),
    "pallets/flask": ("3.1.0", ("src/flask",)),
    "pallets/itsdangerous": ("2.2.0", ("src/itsdangerous",)),
    "pallets/markupsafe": ("3.0.2", ("src/markupsafe",)),
    "pytest-dev/pluggy": ("1.5.0", ("src/pluggy",)),
}


def acquire(retry=False):
    rows = {r["repo"]: r for r in read("round4/sources")}
    for repo, (tag, _) in PROJECTS.items():
        if repo in rows and (rows[repo]["commit_sha"] or not retry):
            continue
        row = record("release", repo=repo, ref=tag, source="release")
        try:
            row["commit_sha"] = git(["rev-parse", "--verify", "refs/tags/" + tag + "^{commit}"], mirror(repo))
            row["reason"] = "resolved"
        except Blocked as exc:
            row.update(reason=exc.reason, detail=exc.detail)
        rows[repo] = row
        save("round4/sources", rows.values())
        print(repo, row["reason"], flush=True)
    return rows


if __name__ == "__main__":
    acquire()
