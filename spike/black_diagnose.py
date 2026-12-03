"""Print up to twenty failing tests from Black's pinned Round 3 release."""
from spike.common import Checkout, git, mirror, read, record, save
from spike.harness import run_suite
from spike.round3 import BLACK, RELEASE, environment


def main():
    screen, = read("round3/screen")
    bare = mirror(BLACK)
    sha = git(["rev-parse", RELEASE + "^{commit}"], bare)
    reasons = {}
    with Checkout(bare, sha) as tree:
        cases, _, wall = run_suite(tree, environment(tree, BLACK), (), 3 * screen["wall_s"],
                                   cov=False, diagnostics=reasons)
    rows = [record("diagnosis", repo=BLACK, commit_sha=sha, test_id=node,
                   detail=reasons[node], wall_s=wall) for node, _, _ in cases if node in reasons][:20]
    save("round4/black_diagnosis", rows)
    for row in rows:
        print(row["test_id"], " ".join(row["detail"].split()))
    return rows


if __name__ == "__main__":
    main()
