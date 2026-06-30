"""Data containers. Pure, no deps."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass
class Leg:
    """One outcome of a mutually-exclusive, exhaustive (negRisk) board.

    yes_ask is the live best ask to BUY this outcome's YES token, in dollars.
    yes_size is the size available at that best ask (shares). None = no live offer.
    """

    outcome: str
    yes_ask: Optional[float]
    yes_size: Optional[float]


@dataclass
class FieldOpportunity:
    """A back-the-field arb on a complete negRisk partition.

    Buy YES on every outcome for sum_yes_ask; exactly one resolves to $1.00, so
    back_edge = 1 - sum_yes_ask is locked profit per complete set (risk-free IF
    the board is genuinely mutually-exclusive + exhaustive, which negRisk guarantees).

    The whole point of logging these is the CAPACITY columns: binding_size /
    capital / locked_profit / annualized tell you whether the edge is a real
    allocation or just lunch money.
    """

    board: str
    event_id: str
    n_outcomes: int
    sum_yes_ask: float
    back_edge: float            # 1 - sum_yes_ask - fee_buffer (per complete set)
    return_on_cost: float       # back_edge / sum_yes_ask
    binding_size: float         # min leg size at best ask -> max complete sets
    capital: float              # sum_yes_ask * binding_size (deployable at best ask)
    locked_profit: float        # back_edge * binding_size (riskless $ at this size)
    end_date: Optional[str]
    days_to_resolve: Optional[float]
    annualized: Optional[float]  # return_on_cost * 365/days (simple)
    liquidity: Optional[float]
    timestamp: str
