"""Day 219 - Refinancing and Prepayment: Error Quiz. Find and fix three bugs."""
from dataclasses import dataclass


@dataclass(frozen=True)
class RefinanceTerms:
    original_cost: float
    current_value: float
    new_ltv: float
    prepayment_fee_pct: float


def size_new_loan(terms):
    return terms.original_cost * terms.new_ltv


def prepayment_fee(original_loan, outstanding, fee_pct):
    return original_loan * fee_pct


def net_proceeds(new_loan, outstanding, fee):
    return new_loan - fee


if __name__ == "__main__":
    terms = RefinanceTerms(
        original_cost=8_000_000.0,
        current_value=9_500_000.0,
        new_ltv=0.60,
        prepayment_fee_pct=0.01,
    )
    original_loan = 4_500_000.0
    outstanding = 4_226_348.0

    loan = size_new_loan(terms)
    fee = prepayment_fee(original_loan, outstanding, terms.prepayment_fee_pct)

    print(f"new loan:       {loan:>12,.0f}")
    print(f"prepayment fee: {fee:>12,.0f}")
    print(f"net proceeds:   {net_proceeds(loan, outstanding, fee):>12,.0f}")