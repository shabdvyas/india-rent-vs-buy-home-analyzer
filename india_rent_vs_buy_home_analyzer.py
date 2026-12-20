#!/usr/bin/env python3
"""
India Rent vs Buy Home Analyzer
Compares renting vs buying a home in India over a chosen horizon: EMI, appreciation, rent growth, maintenance and opportunity cost of the down payment.

Author: Shabd Vyas — AI Engineer
Website: https://shabdvyas.in
LinkedIn: https://www.linkedin.com/in/shabdvyas

Stdlib only. Run `python3 india_rent_vs_buy_home_analyzer.py` for a non-interactive demo.

"""
from __future__ import annotations

import argparse
import math
import statistics
from dataclasses import dataclass, field
from typing import Iterable, Sequence


# ---------------------------------------------------------------------------
# Small shared helpers (kept dependency-free on purpose)
# ---------------------------------------------------------------------------

def clamp(value: float, low: float, high: float) -> float:
    """Return *value* limited to the inclusive [low, high] range."""
    return max(low, min(high, value))


def pct(part: float, whole: float) -> float:
    """Percentage of *part* in *whole*; 0.0 when whole is zero."""
    return 0.0 if whole == 0 else 100.0 * part / whole


def inr(amount: float) -> str:
    """Format an amount in Indian style, e.g. Rs 12,34,567."""
    sign = "-" if amount < 0 else ""
    whole = int(round(abs(amount)))
    s = str(whole)
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        parts = []
        while len(head) > 2:
            parts.insert(0, head[-2:])
            head = head[:-2]
        if head:
            parts.insert(0, head)
        s = ",".join(parts + [tail])
    return f"{sign}Rs {s}"


def num(value: float, digits: int = 1) -> str:
    """Compact number formatting without trailing noise."""
    return f"{value:,.{digits}f}"


def bar(label: str, value: float, maximum: float, width: int = 28) -> str:
    """One ASCII bar row, scaled against *maximum*."""
    filled = 0 if maximum <= 0 else int(round(width * clamp(value / maximum, 0, 1)))
    return f"  {label:<26} {'#' * filled}{'.' * (width - filled)} {num(value)}"


def score_band(score: float) -> str:
    """Human label for a 0-100 score."""
    if score >= 85:
        return "Excellent"
    if score >= 70:
        return "Good"
    if score >= 55:
        return "Fair - room to improve"
    if score >= 40:
        return "Needs attention"
    return "Action needed"


def mean(values: Sequence[float]) -> float:
    return statistics.fmean(values) if values else 0.0


def median(values: Sequence[float]) -> float:
    return statistics.median(values) if values else 0.0


@dataclass
class Report:
    """Structured result returned by analyze()."""

    title: str
    rows: list[tuple[str, str]] = field(default_factory=list)
    chart: list[tuple[str, float]] = field(default_factory=list)
    score: float = 0.0
    recommendations: list[str] = field(default_factory=list)

    def render(self) -> str:
        lines = ["=" * 68, self.title, "=" * 68]
        for key, value in self.rows:
            lines.append(f"  {key:<34} {value}")
        if self.chart:
            lines.append("-" * 68)
            top = max(v for _, v in self.chart) or 1.0
            lines.extend(bar(k, v, top) for k, v in self.chart)
        lines.append("-" * 68)
        lines.append(f"  Overall score: {self.score:.0f}/100  ({score_band(self.score)})")
        if self.recommendations:
            lines.append("  Recommendations:")
            lines.extend(f"   - {r}" for r in self.recommendations)
        return "\n".join(lines)


def validate_positive(**values: float) -> None:
    """Raise ValueError naming the first non-positive input."""
    for name, value in values.items():
        if value is None or (isinstance(value, (int, float)) and value < 0):
            raise ValueError(f"{name} must not be negative, got {value!r}")


def analyze(home_price: float = 9000000, down_payment_pct: float = 20,
            loan_rate_pct: float = 8.5, loan_years: int = 20,
            monthly_rent: float = 30000, rent_growth_pct: float = 5,
            appreciation_pct: float = 6, horizon_years: int = 10,
            invest_return_pct: float = 11) -> Report:
    """Compare buy vs rent+invest over the horizon."""
    validate_positive(home_price=home_price, monthly_rent=monthly_rent)
    down = home_price * down_payment_pct / 100
    loan = home_price - down
    r = loan_rate_pct / 100 / 12
    n = loan_years * 12
    payment = loan * r * (1 + r) ** n / ((1 + r) ** n - 1)
    balance, interest_paid = loan, 0.0
    for _ in range(horizon_years * 12):
        interest = balance * r
        interest_paid += interest
        balance -= payment - interest
    home_value = home_price * (1 + appreciation_pct / 100) ** horizon_years
    maintenance = home_price * 0.01 * horizon_years
    buy_net_worth = home_value - max(balance, 0) - maintenance
    # Rent path: invest down payment + monthly (EMI - rent) difference.
    portfolio = down
    rent = monthly_rent
    rm = (1 + invest_return_pct / 100) ** (1 / 12) - 1
    total_rent = 0.0
    for year in range(horizon_years):
        for _ in range(12):
            portfolio = portfolio * (1 + rm) + max(payment - rent, 0)
            total_rent += rent
        rent *= 1 + rent_growth_pct / 100
    winner = "Buying" if buy_net_worth > portfolio else "Renting + investing"
    rows = [("Home price", inr(home_price)), ("Down payment", inr(down)),
            ("EMI", inr(payment)), ("Starting rent", f"{inr(monthly_rent)}/month"),
            (f"Home value after {horizon_years}y", inr(home_value)),
            ("Loan balance remaining", inr(max(balance, 0))),
            ("Interest paid by then", inr(interest_paid)),
            ("BUY: net worth", inr(buy_net_worth)),
            ("Total rent paid", inr(total_rent)),
            ("RENT+INVEST: portfolio", inr(portfolio)),
            ("Winner on numbers", winner)]
    chart = [("Buy net worth", buy_net_worth), ("Rent+invest", portfolio)]
    score = clamp(50 + pct(buy_net_worth - portfolio, home_price), 0, 100)
    recs = ["Numbers ignore emotion: stability, freedom to renovate, job mobility.",
            "Buying usually needs 7+ years in the same home to beat renting.",
            "Try different appreciation/rent-growth values - small changes flip the result."]
    return Report("Rent vs buy analysis", rows, chart, score, recs)


def demo_reports() -> list[Report]:
    return [analyze(),
            analyze(home_price=15000000, monthly_rent=45000, horizon_years=15),
            analyze(home_price=6000000, monthly_rent=35000, horizon_years=5,
                    appreciation_pct=4)]

def demo() -> None:
    """Run built-in example scenarios (no keyboard input needed)."""
    print("India Rent vs Buy Home Analyzer - demo scenarios\n")
    for report in demo_reports():
        print(report.render())
        print()


def main() -> None:
    parser = argparse.ArgumentParser(description="Compares renting vs buying a home in India over a chosen horizon: EMI, appreciation, rent growth, maintenance and opportunity cost of the down payment.")
    parser.add_argument("--demo", action="store_true",
                        help="run the built-in demo (this is also the default)")
    parser.parse_args()
    demo()


if __name__ == "__main__":
    main()
