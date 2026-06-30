# PolyInternalArb — internal field-arb **capacity logger**

A **read-only** logger for risk-free arbitrage *inside* Polymarket: mutually-exclusive,
exhaustive (negRisk) multi-outcome boards where the **sum of all YES asks is below
$1.00**. Buy one YES of every outcome, exactly one resolves to $1.00 → the gap is
locked, risk-free profit. Same venue, same oracle → **no cross-venue resolution risk.**

> **It never places an order and never needs a key.** It exists to answer ONE
> question that nobody can eyeball: **not "do internal arbs exist"** (they do — a
> live SA-inflation board priced at Σ=0.907 = +9.3% riskless), **but "how much
> capital can you actually deploy at that rate, how often?"** — i.e. *capacity*.

## Why this is a logger, not a bot
We verified a real one live: **South Africa Annual Inflation 2026**, Σ YES = $0.907,
+9.3% locked — but the thinnest leg had only **~6 shares**, so the whole arb was
**~$0.52**. The *rate* (≈18% annualized, riskless) is great; the *size* is tiny.
Whether the firehose of these aggregates to a real allocation is unknown — so this
measures it before anyone writes execution code. Run it for weeks; the JSONL is the
answer.

Sister project: `~/Documents/PolyKalshiScanner` (cross-venue Kalshi↔Polymarket).
Kept separate on purpose — different risk model, different code.

## Install & run
```bash
cd ~/Documents/PolyInternalArb
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp config.example.yaml config.yaml

python run.py scan --once     # one pass
python run.py scan            # continuous — builds the capacity time series
PYTHONPATH=. python tests/test_fieldarb.py   # tests
```

## How it works
1. **Stage 1 (cheap):** pull all active **negRisk** events (mutually-exclusive +
   exhaustive by construction) with liquidity ≥ threshold; sum each board's gamma
   `bestAsk` across legs; shortlist boards where Σ < `shortlist_max_sum_yes`.
2. **Stage 2 (verify live):** for shortlisted boards only, pull the **live CLOB
   order book** per leg (real best ask + size), because gamma's cached ask can be
   stale/unsized.
3. Compute `back_edge = 1 − Σ(live YES asks)`, the **binding size** (min leg size →
   max complete sets), capital, locked profit, and annualized return; log to JSONL.

## What each logged row tells you
`back_edge` = $/set locked · `binding_size` = sets you can build before the thin
leg dries · `capital`/`locked_profit` = $ in / $ out at best ask · `annualized` =
the rate, given days to resolution. **Watch the distribution of `locked_profit` and
`capital` over time — that's the capacity verdict.**

## Honest limitations
- **negRisk = the safety guarantee.** We only evaluate negRisk boards because that
  flag makes the outcome set a true exhaustive partition (Σ fair = $1.00). Non-negRisk
  multi-market events are NOT safe to sum (missing-outcome / nesting traps).
- **Binding size is a conservative floor.** It's the size at each leg's *best* ask;
  you can often walk deeper while Σ < $1.00, so true capacity ≥ this. Depth-integration
  is a v2 TODO.
- **No execution, no leg-risk handling.** Buying N legs that don't all fill is the
  hard part of *trading* this — out of scope for a logger.
- **Capital lockup** (until each board resolves) and **competition** (visible to every
  API user; the scraps left are the ones too small for serious bots) both cap real yield.

## Roadmap
- **v0.1 (this):** log capacity. Decide if there's a real allocation here.
- **v0.2:** book-depth integration (true capacity, not just best-ask size); lay-the-field
  side; per-board resolution tracking to confirm realized vs theoretical edge.
- **Only if the data justifies it →** an executor with proper multi-leg / partial-fill
  handling.

Background, verdict, and the SA-funding/legal context live in the vault:
`50-personal/finance/prediction-market-arbitrage.md`.
