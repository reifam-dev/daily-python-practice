"""Day 221 - Levered IRR Sensitivity Grid.

Day 188's grid varied growth against cap rate on an unlevered figure.
Putting LEVERED IRR in the cells adds a second dimension of risk, because
the debt rate changes both the cash flows and whether leverage helps at
all. Three traps. A grid is indexed grid[row][column] and the row axis is
whichever list the outer loop walks - transposing it silently reports the
wrong cell. Negative leverage is a property of the ASSET against the debt:
it is the UNLEVERED IRR that must be compared with the debt rate, not the
levered IRR, which is the thing being explained. And a rate formatted with
:.2% is already multiplied by a hundred, so doing it by hand first gives
563.00% instead of 5.63% - PCPP1 standard.
"""
from __future__ import annotations

from day178_npv_irr import irr
from day206_levered_returns import levered_cash_flows
from day187_cap_rate_valuation import value_from_cap_rate


def unlevered_flows(
    price: float, noi: float, hold_years: int, exit_cap_rate: float, selling_costs_pct: float
) -> list[float]:
    """Buy, collect NOI each year, sell at the exit cap rate net of selling costs."""
    exit_value = value_from_cap_rate(noi, exit_cap_rate) * (1.0 - selling_costs_pct)
    flows = [-price] + [noi] * hold_years
    flows[-1] += exit_value
    return flows


def levered_irr(
    price: float,
    noi: float,
    hold_years: int,
    exit_cap_rate: float,
    debt_rate: float,
    ltv: float,
    amort_years: int = 25,
    selling_costs_pct: float = 0.015,
) -> float:
    """Levered IRR for one cell of the grid."""
    unlevered = unlevered_flows(price, noi, hold_years, exit_cap_rate, selling_costs_pct)
    flows = levered_cash_flows(unlevered, price * ltv, debt_rate, amort_years)
    return irr(flows, low=-0.9, high=2.0)


def build_grid(
    price: float,
    noi: float,
    hold_years: int,
    exit_cap_rates: list[float],
    debt_rates: list[float],
    ltv: float,
) -> list[list[float]]:
    """Rows are exit cap rates, columns are debt rates: grid[row][column]."""
    if not exit_cap_rates or not debt_rates:
        raise ValueError("both axes need at least one value")
    return [
        [
            levered_irr(price, noi, hold_years, exit_cap_rate, debt_rate, ltv)
            for debt_rate in debt_rates
        ]
        for exit_cap_rate in exit_cap_rates
    ]


def is_negative_leverage(
    price: float,
    noi: float,
    hold_years: int,
    exit_cap_rate: float,
    debt_rate: float,
    selling_costs_pct: float = 0.015,
) -> bool:
    """Leverage hurts when the ASSET earns less than the debt costs.

    Testing the levered IRR instead looks equivalent, and on the textbook
    identity it is - but amortisation and selling costs break that identity,
    so the two tests disagree in exactly the band that matters.
    """
    unlevered = unlevered_flows(price, noi, hold_years, exit_cap_rate, selling_costs_pct)
    return irr(unlevered, low=-0.9, high=2.0) < debt_rate


def format_grid(
    grid: list[list[float]], exit_cap_rates: list[float], debt_rates: list[float]
) -> str:
    """Exit cap rates down the side, debt rates across the top."""
    header = "exit cap |" + "".join(f"{rate:>9.2%}" for rate in debt_rates)
    lines = [header, "-" * len(header)]
    for exit_cap_rate, row in zip(exit_cap_rates, grid, strict=True):
        cells = "".join(f"{value:>9.2%}" for value in row)
        lines.append(f"{exit_cap_rate:>8.2%} |{cells}")
    return "\n".join(lines)


if __name__ == "__main__":
    price, noi, hold_years, ltv = 8_544_000.0, 495_000.0, 5, 0.55
    exit_cap_rates = [0.0550, 0.0600, 0.0650]
    debt_rates = [0.0450, 0.0550, 0.0650]

    grid = build_grid(price, noi, hold_years, exit_cap_rates, debt_rates, ltv)
    print(format_grid(grid, exit_cap_rates, debt_rates))

    print(f"\ngrid[0][2] = cap {exit_cap_rates[0]:.2%}, debt {debt_rates[2]:.2%}: {grid[0][2]:.2%}")

    for exit_cap_rate in exit_cap_rates:
        for debt_rate in debt_rates:
            if is_negative_leverage(price, noi, hold_years, exit_cap_rate, debt_rate):
                print(f"negative leverage at cap {exit_cap_rate:.2%}, debt {debt_rate:.2%}")

    try:
        build_grid(price, noi, hold_years, [], debt_rates, ltv)
    except ValueError as exc:
        print(f"Rejected: {exc}")