"""Day 221 - Levered IRR Sensitivity Grid: Error Quiz. Find and fix three bugs."""

DEBT_TO_EQUITY = 1.2222
AMORT_DRAG = 0.012


def unlevered_irr(exit_cap_rate):
    return 0.10 - (exit_cap_rate - 0.055) * 2.0


def levered_irr(exit_cap_rate, debt_rate):
    unlevered = unlevered_irr(exit_cap_rate)
    return unlevered + (unlevered - debt_rate) * DEBT_TO_EQUITY - AMORT_DRAG


def build_grid(exit_cap_rates, debt_rates):
    return [
        [levered_irr(exit_cap_rate, debt_rate) for exit_cap_rate in exit_cap_rates]
        for debt_rate in debt_rates
    ]


def is_negative_leverage(exit_cap_rate, debt_rate):
    return levered_irr(exit_cap_rate, debt_rate) < debt_rate


def format_row(row):
    return "".join(f"{value * 100:>9.2%}" for value in row)


if __name__ == "__main__":
    exit_cap_rates = [0.0550, 0.0600, 0.0650]
    debt_rates = [0.0450, 0.0550, 0.0650]

    grid = build_grid(exit_cap_rates, debt_rates)
    print(f"cap {exit_cap_rates[0]:.2%} / debt {debt_rates[2]:.2%} -> {grid[0][2]:.2%}")

    print(f"cap 7.10%, debt 6.50% negative? {is_negative_leverage(0.0710, 0.0650)}")
    print(f"cap 8.00%, debt 6.50% negative? {is_negative_leverage(0.0800, 0.0650)}")

    print(f"formatted row: {format_row(grid[0])}")