"""Day 224 - Milestone Underwriting Package: Error Quiz. Find and fix three bugs."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Deal:
    price: float
    purchaser_costs_pct: float
    opex_pct: float
    hold_years: int
    passing_rent: float
    void_months: int

    @property
    def acquisition_cost(self):
        return self.price * (1.0 + self.purchaser_costs_pct)


def day_zero_outflow(deal):
    return -deal.price


def noi_by_year(deal):
    stabilised = deal.passing_rent * (1.0 - deal.opex_pct)
    let_share = (12 - deal.void_months) / 12
    return [stabilised * let_share for _ in range(deal.hold_years)]


def equity_multiples(deal, exit_value, loan):
    flows = noi_by_year(deal)
    unlevered_in = -day_zero_outflow(deal)
    unlevered_out = sum(flows) + exit_value
    levered_in = unlevered_in - loan
    levered_out = unlevered_out - loan
    return levered_out / levered_in, unlevered_out / unlevered_in


if __name__ == "__main__":
    deal = Deal(
        price=8_000_000.0,
        purchaser_costs_pct=0.068,
        opex_pct=0.10,
        hold_years=5,
        passing_rent=550_000.0,
        void_months=6,
    )

    print(f"day 0 outflow: {day_zero_outflow(deal):>12,.0f}")
    print(f"NOI by year:   {[round(value) for value in noi_by_year(deal)]}")

    unlevered, levered = equity_multiples(deal, 8_126_250.0, 4_400_000.0)
    print(f"unlevered multiple {unlevered:.3f}, levered multiple {levered:.3f}")