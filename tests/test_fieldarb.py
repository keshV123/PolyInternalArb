"""Pure tests for the field-arb math. No httpx/yaml needed.

Run:  PYTHONPATH=. python tests/test_fieldarb.py
  or: PYTHONPATH=. python -m pytest tests/
"""
from internalarb.fieldarb import evaluate_board
from internalarb.models import Leg


def test_sa_inflation_real_numbers():
    # The live SA Annual Inflation 2026 board: 10 buckets, Σ=0.907, thin leg ~6 shares.
    legs = [
        Leg("<2.6%", 0.112, 27.72), Leg("2.6-2.9%", 0.008, 5.94), Leg("2.9-3.2%", 0.181, 25.0),
        Leg("3.2-3.5%", 0.004, 19.66), Leg("3.5-3.8%", 0.085, 43.95), Leg("3.8-4.1%", 0.035, 20.36),
        Leg("4.1-4.4%", 0.091, 395.73), Leg("4.4-4.7%", 0.17, 5.62), Leg("4.7-5.0%", 0.003, 30.0),
        Leg(">5.0%", 0.218, 101.0),
    ]
    opp = evaluate_board("SA Inflation 2026", "ev1", legs, "2027-01-15T00:00:00Z", 180.0, 31976.0,
                         fee_buffer=0.0, min_edge=0.005, now="now")
    assert opp is not None
    assert abs(opp.sum_yes_ask - 0.907) < 1e-6
    assert abs(opp.back_edge - 0.093) < 1e-6
    assert opp.binding_size == 5.62          # the thinnest leg
    assert abs(opp.capital - 0.907 * 5.62) < 1e-2
    assert abs(opp.locked_profit - 0.093 * 5.62) < 1e-2
    assert opp.annualized is not None and opp.annualized > 0  # ~0.093/0.907 * 365/180


def test_missing_leg_is_refused():
    # one leg has no live ask -> cannot back the full field -> no opportunity
    legs = [Leg("a", 0.30, 10.0), Leg("b", None, None), Leg("c", 0.30, 10.0)]
    assert evaluate_board("b", "e", legs, None, None, 9999, 0.0, 0.005, "now") is None


def test_vig_board_rejected():
    # Σ YES = 1.02 -> negative edge -> rejected
    legs = [Leg("a", 0.52, 10.0), Leg("b", 0.50, 10.0)]
    assert evaluate_board("vig", "e", legs, None, None, 9999, 0.0, 0.005, "now") is None


if __name__ == "__main__":
    test_sa_inflation_real_numbers()
    test_missing_leg_is_refused()
    test_vig_board_rejected()
    print("ok — field-arb math tests passed")
