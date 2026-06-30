#!/usr/bin/env python3
"""Polymarket internal (negRisk) field-arb logger. READ-ONLY — never trades.

Measures CAPACITY of risk-free internal arbs: scans mutually-exclusive,
exhaustive multi-outcome boards where Σ(all YES asks) < $1.00, verifies them
live, and logs edge + deployable size + annualized rate to JSONL over time.

Usage:
    python run.py scan --once      # one pass
    python run.py scan             # continuous (build the capacity time series)
"""
from __future__ import annotations

import argparse

from internalarb.scanner import run_scan


def main() -> None:
    ap = argparse.ArgumentParser(description="Polymarket internal field-arb logger (read-only)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("scan", help="scan negRisk boards and log field-arb opportunities")
    s.add_argument("--config", default="config.yaml")
    s.add_argument("--once", action="store_true", help="one pass then exit")
    args = ap.parse_args()
    if args.cmd == "scan":
        run_scan(args.config, once=args.once)


if __name__ == "__main__":
    main()
