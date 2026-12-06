"""Day 223 - Command-Line Interface.

A tool other people run needs three things the library underneath does not.
Subcommands, declared with add_subparsers(dest=..., required=True) - without
required, running the tool bare leaves dest set to None and the next line
crashes instead of printing usage. Typed arguments, because argparse hands
back strings unless told otherwise, and "0.06" * 2 is a silent disaster
rather than an error. And honest exit codes: 0 only on success, 2 for a
usage error (argparse's own convention), 1 for input that parsed but could
not be used - a tool that exits 0 on failure breaks every && chain and
every CI step that depends on it. main() therefore RETURNS the code and
only the __name__ guard calls sys.exit - PCPP1 standard.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

EXIT_OK = 0
EXIT_DATA_ERROR = 1
EXIT_USAGE_ERROR = 2

REQUIRED_FIELDS = ("price", "passing_rent", "exit_cap_rate")


def build_parser() -> argparse.ArgumentParser:
    """Two subcommands, both required to be named explicitly."""
    parser = argparse.ArgumentParser(
        prog="underwrite",
        description="Underwrite a deal from a JSON file, or run a one-way sensitivity.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True, metavar="COMMAND")

    run = subparsers.add_parser("run", help="underwrite a deal described in a JSON file")
    run.add_argument("deal_file", type=Path, help="path to the deal JSON file")
    run.add_argument(
        "--exit-cap-rate",
        type=float,
        default=None,
        help="override the exit cap rate, as a decimal (0.06, not 6)",
    )

    sweep = subparsers.add_parser("sweep", help="vary the exit cap rate over a range")
    sweep.add_argument("deal_file", type=Path, help="path to the deal JSON file")
    sweep.add_argument("--from", dest="low", type=float, required=True, help="lowest cap rate")
    sweep.add_argument("--to", dest="high", type=float, required=True, help="highest cap rate")
    sweep.add_argument("--step", type=float, default=0.005, help="increment (default 0.005)")

    return parser


def load_deal(path: Path) -> dict[str, float]:
    """Read and validate the deal file, raising ValueError on anything unusable."""
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ValueError(f"no such deal file: {path}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"{path} is not valid JSON: {exc.msg}") from exc

    if not isinstance(raw, dict):
        raise ValueError(f"{path} must hold a JSON object")
    missing = [field for field in REQUIRED_FIELDS if field not in raw]
    if missing:
        raise ValueError(f"{path} is missing {', '.join(missing)}")
    return raw


def value_at_cap_rate(deal: dict[str, float], exit_cap_rate: float) -> float:
    """Deliberately small: the CLI, not the maths, is the subject of the day."""
    if exit_cap_rate <= 0.0:
        raise ValueError("exit_cap_rate must be positive")
    return deal["passing_rent"] / exit_cap_rate


def main(argv: list[str] | None = None) -> int:
    """Return the exit code; never call sys.exit from inside a function under test."""
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        deal = load_deal(args.deal_file)
        if args.command == "run":
            cap_rate = args.exit_cap_rate if args.exit_cap_rate is not None else deal["exit_cap_rate"]
            value = value_at_cap_rate(deal, cap_rate)
            print(f"exit value at {cap_rate:.2%}: GBP {value:,.0f}")
        else:
            if args.step <= 0.0:
                raise ValueError("--step must be positive")
            cap_rate = args.low
            while cap_rate <= args.high + 1e-12:
                print(f"{cap_rate:.2%}  GBP {value_at_cap_rate(deal, cap_rate):,.0f}")
                cap_rate += args.step
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return EXIT_DATA_ERROR
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())