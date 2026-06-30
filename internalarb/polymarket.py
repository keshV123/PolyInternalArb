"""Polymarket read-only client (Gamma events + CLOB books). No key, no orders.

Two-stage by design so we don't hammer the CLOB:
  stage 1 (cheap): read each negRisk event's gamma `bestAsk` per leg, sum them.
  stage 2 (verify): for shortlisted boards only, pull LIVE CLOB best ask + size
                    per leg, because gamma's cached bestAsk can be stale/unsized.
"""
from __future__ import annotations

import json

import httpx

from internalarb.models import Leg


def _f(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


class Polymarket:
    def __init__(self, gamma: str, clob: str, client: httpx.Client):
        self.gamma = gamma.rstrip("/")
        self.clob = clob.rstrip("/")
        self.http = client

    def negrisk_events(self, min_liquidity: float, max_pages: int = 20) -> list[dict]:
        """All active negRisk events with >=3 open markets and liquidity >= min.

        negRisk == True is what guarantees the outcomes are mutually exclusive AND
        exhaustive (exactly one resolves Yes) — which is what makes Σ(yes_ask) < 1
        a VALID risk-free arb rather than a non-partition artifact.
        """
        out: list[dict] = []
        offset = 0
        for _ in range(max_pages):
            evs = self.http.get(
                f"{self.gamma}/events",
                params={"active": "true", "closed": "false", "limit": 100, "offset": offset},
            ).json()
            if isinstance(evs, dict):
                evs = evs.get("data") or []
            if not evs:
                break
            for e in evs:
                if not isinstance(e, dict) or not e.get("negRisk"):
                    continue
                mks = [m for m in (e.get("markets") or []) if isinstance(m, dict) and not m.get("closed")]
                if len(mks) < 3:
                    continue
                if (_f(e.get("liquidity")) or 0) < min_liquidity:
                    continue
                out.append(e)
            offset += 100
        return out

    def gamma_sum_yes(self, event: dict):
        """Stage 1: Σ of gamma `bestAsk` across legs. None if any leg lacks an ask."""
        asks = [_f(m.get("bestAsk")) for m in (event.get("markets") or []) if not m.get("closed")]
        if not asks or any(a is None or a <= 0 for a in asks):
            return None
        return sum(asks)

    def live_legs(self, event: dict) -> list[Leg]:
        """Stage 2: live CLOB best ask + size per leg."""
        legs: list[Leg] = []
        for m in event.get("markets") or []:
            if m.get("closed"):
                continue
            toks = m.get("clobTokenIds")
            if isinstance(toks, str):
                try:
                    toks = json.loads(toks)
                except Exception:
                    toks = []
            yes_tok = toks[0] if toks else None
            price, size = self._best_ask(yes_tok) if yes_tok else (None, None)
            label = (m.get("groupItemTitle") or m.get("question") or "")[:40]
            legs.append(Leg(label, price, size))
        return legs

    def _best_ask(self, token_id: str):
        try:
            book = self.http.get(f"{self.clob}/book", params={"token_id": token_id}).json()
            asks = book.get("asks") or []
            best = min(asks, key=lambda a: float(a["price"])) if asks else None
            return (float(best["price"]), float(best["size"])) if best else (None, None)
        except Exception:
            return (None, None)
