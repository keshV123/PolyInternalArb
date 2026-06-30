"""Config loader. Copy config.example.yaml -> config.yaml."""
from __future__ import annotations

from dataclasses import dataclass

import yaml


@dataclass
class Config:
    poll_interval_seconds: int
    shortlist_max_sum_yes: float
    min_edge: float
    fee_buffer: float
    min_liquidity: float
    gamma: str
    clob: str
    jsonl_path: str

    @classmethod
    def load(cls, path: str = "config.yaml") -> "Config":
        with open(path) as f:
            raw = yaml.safe_load(f) or {}
        ep = raw.get("endpoints", {})
        out = raw.get("output", {})
        return cls(
            poll_interval_seconds=raw.get("poll_interval_seconds", 60),
            shortlist_max_sum_yes=raw.get("shortlist_max_sum_yes", 0.99),
            min_edge=raw.get("min_edge", 0.005),
            fee_buffer=raw.get("fee_buffer", 0.0),
            min_liquidity=raw.get("min_liquidity", 5000),
            gamma=ep.get("gamma", "https://gamma-api.polymarket.com"),
            clob=ep.get("clob", "https://clob.polymarket.com"),
            jsonl_path=out.get("jsonl_path", "data/opportunities.jsonl"),
        )
