"""Scan loop: find negRisk field-arbs, verify live, log capacity to JSONL.

READ-ONLY. Never authenticates, never places an order. The JSONL it produces
over days/weeks is the deliverable — it answers the only open question:
how much capital can be deployed at what rate, how often, on real boards.
"""
from __future__ import annotations

import json
import os
import time
from datetime import datetime, timezone

import httpx
from rich.console import Console
from rich.table import Table

from internalarb.config import Config
from internalarb.fieldarb import evaluate_board
from internalarb.polymarket import Polymarket, _f

console = Console()


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _days_to(end_date) -> float | None:
    if not end_date:
        return None
    try:
        e = datetime.fromisoformat(str(end_date).replace("Z", "+00:00"))
        return (e - datetime.now(timezone.utc)).total_seconds() / 86400.0
    except Exception:
        return None


def scan_once(cfg: Config, pm: Polymarket):
    events = pm.negrisk_events(cfg.min_liquidity)
    # stage 1 — cheap gamma shortlist
    shortlist = [e for e in events if (s := pm.gamma_sum_yes(e)) is not None and s < cfg.shortlist_max_sum_yes]
    # stage 2 — verify live + size
    opps = []
    for e in shortlist:
        legs = pm.live_legs(e)
        opp = evaluate_board(
            board=(e.get("title") or "")[:48],
            event_id=str(e.get("id") or e.get("slug") or ""),
            legs=legs,
            end_date=e.get("endDate"),
            days_to_resolve=_days_to(e.get("endDate")),
            liquidity=_f(e.get("liquidity")),
            fee_buffer=cfg.fee_buffer,
            min_edge=cfg.min_edge,
            now=now_iso(),
        )
        if opp:
            opps.append(opp)
    opps.sort(key=lambda o: -o.locked_profit)
    return opps, len(events), len(shortlist)


def render(opps, n_events, n_short) -> None:
    head = f"[dim]{now_iso()}  negRisk boards: {n_events}  shortlisted: {n_short}  confirmed: {len(opps)}[/]"
    console.print(head)
    if not opps:
        return
    t = Table(title="Internal field-arbs (live, after buffer)")
    for c in ("board", "N", "ΣYES", "edge", "ROC%", "size", "capital$", "locked$", "days", "ann%"):
        t.add_column(c, overflow="fold")
    for o in opps:
        t.add_row(
            o.board[:30], str(o.n_outcomes), f"{o.sum_yes_ask:.3f}", f"{o.back_edge:+.3f}",
            f"{o.return_on_cost*100:.1f}", f"{o.binding_size:.0f}", f"{o.capital:.2f}",
            f"{o.locked_profit:.2f}", "?" if o.days_to_resolve is None else f"{o.days_to_resolve:.0f}",
            "?" if o.annualized is None else f"{o.annualized*100:.0f}",
        )
    console.print(t)


def log_opps(opps, path) -> None:
    if not opps:
        return
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "a") as f:
        for o in opps:
            f.write(json.dumps(o.__dict__) + "\n")


def run_scan(config_path: str = "config.yaml", once: bool = False) -> None:
    cfg = Config.load(config_path)
    console.print("[green]Polymarket internal field-arb logger — READ-ONLY, no orders.[/]")
    with httpx.Client(timeout=20.0, headers={"User-Agent": "poly-internalarb/0.1"}) as http:
        pm = Polymarket(cfg.gamma, cfg.clob, http)
        while True:
            try:
                opps, ne, ns = scan_once(cfg, pm)
                render(opps, ne, ns)
                log_opps(opps, cfg.jsonl_path)
            except Exception as e:  # noqa: BLE001 keep the loop alive
                console.print(f"[red]scan error:[/] {e}")
            if once:
                break
            time.sleep(cfg.poll_interval_seconds)
