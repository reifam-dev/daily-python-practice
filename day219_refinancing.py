"""Day 219 - Refinancing and Prepayment.

A refinance in year N is four movements, not one. The new loan is sized
on the asset's CURRENT value, not on what it originally cost - that is
the whole point of refinancing an asset that has grown. The old loan is
repaid at its OUTSTANDING balance, which an amortising loan has been
reducing all along. The prepayment fee is charged on that outstanding
balance too, never on the original principal, which would overstate it.
What reaches the equity is only what is left: new loan less old balance
less fee. Debt service then changes for every year after the refinance,
so the cash flows have to be rebuilt, not patched - PCPP1 standard.
"""
from __future__ import annotations

from dataclasses import dataclass

from day206_levered_returns import loan_balance, monthly_payment


@dataclass(frozen=True)
class RefinanceTerms:
    """The new loan on offer, plus what breaking the old one costs."""

    current_value: float
    new_ltv: float
    new_rate: float
    new_amort_years: int
    prepayment_fee_pct: float

    def __post_init__(self) -> None:
        if not 0.0 < self.new_ltv <= 1.0:
            raise ValueError("new_ltv must be above 0 and at most 1")
        if self.prepayment_fee_pct < 0.0:
            raise ValueError("prepayment_fee_pct cannot be negative")


def size_new_loan(terms: RefinanceTerms) -> float:
    """The new loan is a percentage of CURRENT value, not of original cost."""
    return terms.current_value * terms.new_ltv


def prepayment_fee(outstanding: float, fee_pct: float) -> float:
    """The fee is charged on what is still owed, not on the original principal."""
    return outstanding * fee_pct


def refinance(
    original_loan: float,
    original_rate: float,
    original_amort_years: int,
    years_elapsed: int,
    terms: RefinanceTerms,
) -> dict[str, float]:
    """Everything the refinance moves, with the net cash to equity last."""
    outstanding = loan_balance(
        original_loan, original_rate, original_amort_years, years_elapsed * 12
    )
    new_loan = size_new_loan(terms)
    fee = prepayment_fee(outstanding, terms.prepayment_fee_pct)
    net_proceeds = new_loan - outstanding - fee

    old_service = monthly_payment(original_loan, original_rate, original_amort_years) * 12
    new_service = monthly_payment(new_loan, terms.new_rate, terms.new_amort_years) * 12

    return {
        "outstanding_balance": outstanding,
        "new_loan": new_loan,
        "prepayment_fee": fee,
        "net_proceeds": net_proceeds,
        "old_annual_service": old_service,
        "new_annual_service": new_service,
    }


def rebuild_equity_flows(
    unlevered: list[float],
    original_loan: float,
    original_rate: float,
    original_amort_years: int,
    refi_year: int,
    terms: RefinanceTerms,
) -> list[float]:
    """Equity flows with the old service before the refinance and the new one after."""
    if not 1 <= refi_year < len(unlevered):
        raise ValueError("refi_year must fall inside the hold period")

    moves = refinance(original_loan, original_rate, original_amort_years, refi_year, terms)
    hold_years = len(unlevered) - 1

    flows = list(unlevered)
    flows[0] += original_loan
    for year in range(1, refi_year + 1):
        flows[year] -= moves["old_annual_service"]
    flows[refi_year] += moves["net_proceeds"]
    for year in range(refi_year + 1, hold_years + 1):
        flows[year] -= moves["new_annual_service"]

    flows[-1] -= loan_balance(
        moves["new_loan"], terms.new_rate, terms.new_amort_years, (hold_years - refi_year) * 12
    )
    return flows


if __name__ == "__main__":
    terms = RefinanceTerms(
        current_value=9_500_000.0,
        new_ltv=0.60,
        new_rate=0.0495,
        new_amort_years=25,
        prepayment_fee_pct=0.01,
    )
    moves = refinance(4_500_000.0, 0.055, 25, years_elapsed=3, terms=terms)
    for name, value in moves.items():
        print(f"{name:22s} {value:>12,.0f}")

    print(f"fee on original principal (wrong) {prepayment_fee(4_500_000.0, 0.01):>12,.0f}")

    unlevered = [-8_544_000.0, 495_000.0, 495_000.0, 374_000.0, 252_000.0, 9_091_500.0]
    flows = rebuild_equity_flows(unlevered, 4_500_000.0, 0.055, 25, 3, terms)
    print([round(flow) for flow in flows])

    try:
        rebuild_equity_flows(unlevered, 4_500_000.0, 0.055, 25, 9, terms)
    except ValueError as exc:
        print(f"Rejected: {exc}")