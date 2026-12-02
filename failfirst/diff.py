"""Map zero-context Git hunks into the coordinate system of the parent coverage."""
import os
import re
import subprocess

HUNK = re.compile(rb"^@@ -(\d+)(?:,(\d+))? \+\d+(?:,\d+)? @@", re.M)


def git_bytes(root, *args):
    return subprocess.check_output(["git", *args], cwd=root, stderr=subprocess.PIPE, timeout=30)


def changed_lines(root, parent, child):
    # The NUL-delimited raw entries give exact names even for tabs, quotes or newlines.
    raw = git_bytes(root, "diff", "-U0", "--inter-hunk-context=0", "--find-renames",
                    "--no-ext-diff", "--no-textconv", "--no-color", "--raw", "-z", "-p",
                    parent, child, "--")
    if not raw:
        return {}
    listing, patch = raw.split(b"\0\0", 1)
    fields = iter(listing.split(b"\0"))
    paths = []
    for entry in fields:
        status = entry.split()[-1][:1]
        old = os.fsdecode(next(fields))
        if status in (b"R", b"C"):
            next(fields)
        paths.append(old if status != b"A" and old.endswith(".py") else None)

    changes = {}
    sections = re.split(rb"^diff --git ", patch, flags=re.M)[1:]
    for path, section in zip(paths, sections, strict=True):
        if path is None:
            continue
        changed = changes.setdefault(path, set())
        length = None
        for match in HUNK.finditer(section):
            start = int(match[1])
            count = int(match[2] or 1)
            if count:
                changed.update(range(start, start + count))
            else:
                if length is None:
                    blob = git_bytes(root, "show", f"{parent}:{path}")
                    length = blob.count(b"\n") + int(bool(blob) and not blob.endswith(b"\n"))
                changed.update(n for n in (start, start + 1) if 1 <= n <= length)
    return changes
