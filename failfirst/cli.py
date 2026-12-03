"""Translate capture/prioritize arguments to a single pytest invocation."""
import argparse
import sys
import pytest


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    split = args.index("--") if "--" in args else len(args)
    parser = argparse.ArgumentParser(prog="failfirst")
    commands = parser.add_subparsers(dest="command", required=True)
    capture = commands.add_parser("capture")
    capture.add_argument("--snapshot", required=True)
    capture.add_argument("--package", required=True)
    prioritize = commands.add_parser("prioritize")
    prioritize.add_argument("--parent", required=True)
    for command in (capture, prioritize):
        command.add_argument("--report")
    options = parser.parse_args(args[:split])
    flags = args[split + 1:]
    if options.command == "capture":
        flags.extend([f"--failfirst-save={options.snapshot}", f"--cov={options.package}", "--cov-context=test"])
    else:
        flags.extend([f"--failfirst-parent={options.parent}", "--failfirst-run=capture"])
    if options.report:
        flags.append(f"--failfirst-report={options.report}")
    return pytest.main(flags)


if __name__ == "__main__":
    raise SystemExit(main())
