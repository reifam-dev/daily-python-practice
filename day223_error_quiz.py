"""Day 223 - Command-Line Interface: Error Quiz. Find and fix three bugs."""
import argparse
import json
import sys
import tempfile
from pathlib import Path

EXIT_OK = 0
EXIT_DATA_ERROR = 1


def build_parser():
    parser = argparse.ArgumentParser(prog="underwrite")
    subparsers = parser.add_subparsers(dest="command", metavar="COMMAND")

    run = subparsers.add_parser("run")
    run.add_argument("deal_file", type=Path)
    run.add_argument("--exit-cap-rate", default=None)

    sweep = subparsers.add_parser("sweep")
    sweep.add_argument("deal_file", type=Path)
    sweep.add_argument("--step", type=float, default=0.005)
    return parser


def load_deal(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ValueError(f"no such deal file: {path}") from exc


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        deal = load_deal(args.deal_file)
        if args.command == "run":
            cap_rate = args.exit_cap_rate if args.exit_cap_rate is not None else deal["exit_cap_rate"]
            print(f"exit value: GBP {deal['passing_rent'] / cap_rate:,.0f}")
        else:
            print(f"step {args.step}")
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return EXIT_OK
    return EXIT_OK


def attempt(argv):
    try:
        return main(argv)
    except SystemExit as exc:
        return f"SystemExit({exc.code})"
    except Exception as exc:
        return f"{type(exc).__name__}"


if __name__ == "__main__":
    deal_file = Path(tempfile.gettempdir()) / "day223_deal.json"
    deal_file.write_text(json.dumps({"passing_rent": 430000, "exit_cap_rate": 0.06}))

    print(f"no subcommand:  {attempt([])}")
    print(f"cap override:   {attempt(['run', str(deal_file), '--exit-cap-rate', '0.065'])}")
    print(f"missing file:   {attempt(['run', '/tmp/day223_nope.json'])}")