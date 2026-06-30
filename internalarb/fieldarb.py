"""The field-arb math. Pure (no httpx/yaml) so it's unit-testable.

Back-the-field on a mutually-exclusive, exhaustive partition of N outcomes:
  cost  = Σ yes_ask           (buy one YES of every outcome)
  payoff= $1.00               (exactly one outcome resolves Yes)
  edge  = 1.00 - cost         (locked, risk-free if the partition is complete)

binding_size = the min size available at any leg's best ask -> the number of
complete sets you can assemble before the thinnest leg is exhausted. This is a
CONSERVATIVE capacity floor: you could often walk deeper into the books while
still profitable (Σ asks < 1), so true capacity >= this. (Depth-integration is
a v2 TODO; see README.)
"""
from __future__ import annotations

from typing import Optional

from internalarb.models import FieldOpportunity, Leg


def evaluate_board(
    board: str,
    event_id: str,
    legs: list[Leg],
    end_date: Optional[str],
    days_to_resolve: Optional[float],
    liquidity: Optional[float],
    fee_buffer: float,
    min_edge: float,
    now: str,
) -> Optional[FieldOpportunity]:
    """Return a FieldOpportunity if the board has a complete set of live asks and
    its after-buffer back-the-field edge >= min_edge, else None."""
    if not legs:
        return None
    # A missing/zero ask on ANY leg means the partition can't be fully bought ->
    # the back-the-field arb is not actually executable. Refuse it.
    if any(l.yes_ask is None or l.yes_ask <= 0 for l in legs):
        return None

    sum_yes = sum(l.yes_ask for l in legs)
    back_edge = 1.0 - sum_yes - fee_buffer
    if back_edge < min_edge:
        return None

    sizes = [l.yes_size for l in legs if l.yes_size is not None]
    binding = min(sizes) if sizes else 0.0
    capital = sum_yes * binding
    locked = back_edge * binding
    roc = back_edge / sum_yes if sum_yes else 0.0
    ann = roc * (365.0 / days_to_resolve) if days_to_resolve and days_to_resolve > 0 else None

    return FieldOpportunity(
        board=board,
        event_id=event_id,
        n_outcomes=len(legs),
        sum_yes_ask=round(sum_yes, 4),
        back_edge=round(back_edge, 4),
        return_on_cost=round(roc, 4),
        binding_size=round(binding, 2),
        capital=round(capital, 2),
        locked_profit=round(locked, 2),
        end_date=end_date,
        days_to_resolve=round(days_to_resolve, 1) if days_to_resolve else None,
        annualized=round(ann, 4) if ann is not None else None,
        liquidity=round(liquidity, 0) if liquidity is not None else None,
        timestamp=now,
    )
