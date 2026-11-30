"""Day 220 - Scenario Manager: Error Quiz. Find and fix three bugs."""


class Assumptions:
    notes = []

    def __init__(self, exit_cap_rate, rental_growth, void_months):
        self.exit_cap_rate = exit_cap_rate
        self.rental_growth = rental_growth
        self.void_months = void_months

    def replace(self, **changes):
        merged = {
            "exit_cap_rate": self.exit_cap_rate,
            "rental_growth": self.rental_growth,
            "void_months": self.void_months,
        }
        merged.update(changes)
        return Assumptions(**merged)


def standard_scenarios(base):
    upside = base.replace(exit_cap_rate=base.exit_cap_rate - 0.0050, rental_growth=0.035)
    downside = upside.replace(exit_cap_rate=base.exit_cap_rate + 0.0075, void_months=9)
    return [("base", base), ("upside", upside), ("downside", downside)]


def exit_value(assumptions, passing_rent, years):
    grown = passing_rent * (1.0 + assumptions.rental_growth) ** years
    let_months = max(0, 12 - assumptions.void_months)
    return grown * let_months / 12 * 0.90 / assumptions.exit_cap_rate


def rank(scenarios, passing_rent, years):
    scored = [(name, exit_value(a, passing_rent, years)) for name, a in scenarios]
    return sorted(scored, key=lambda pair: pair[0], reverse=True)


if __name__ == "__main__":
    base = Assumptions(exit_cap_rate=0.0600, rental_growth=0.025, void_months=3)
    scenarios = standard_scenarios(base)

    downside = dict(scenarios)["downside"]
    print(f"downside growth {downside.rental_growth:.3f}, cap {downside.exit_cap_rate:.4f}")

    scenarios[1][1].notes.append("cap rate compressed")
    print(f"notes on base: {base.notes}")

    print(f"ranked: {[name for name, _ in rank(scenarios, 430_000.0, 5)]}")