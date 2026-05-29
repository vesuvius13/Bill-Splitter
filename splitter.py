"""Pure-Python split logic. No Streamlit imports here so it stays testable."""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Item:
    name: str
    price: float           # line total (qty * unit_price)
    category: str          # "food" | "drink"
    qty: int = 1
    # individual-mode inputs (only used when mode == "individual"):
    assignees: list[str] = field(default_factory=list)         # used when qty == 1
    unit_allocations: dict[str, float] = field(default_factory=dict)  # used when qty > 1


def compute_split(
    items: list[Item],
    people: list[str],
    food_mode: str,      # "equal" | "individual"
    drink_mode: str,     # "equal" | "individual"
    extras: float = 0.0, # tax + service + tip combined
) -> dict[str, float]:
    """Return {person: amount_owed}. Extras are distributed proportionally
    to each person's pre-extras subtotal."""
    totals = {p: 0.0 for p in people}
    if not people:
        return totals

    for it in items:
        mode = food_mode if it.category == "food" else drink_mode
        if mode == "equal":
            share = it.price / len(people)
            for p in people:
                totals[p] += share
            continue

        # individual
        if it.qty > 1 and it.unit_allocations:
            allocated = sum(it.unit_allocations.values())
            if allocated <= 0:
                # nothing allocated — fall back to equal
                share = it.price / len(people)
                for p in people:
                    totals[p] += share
            else:
                unit_price = it.price / it.qty
                for p, units in it.unit_allocations.items():
                    if p in totals:
                        totals[p] += unit_price * units
                # any unallocated units → split equally
                unallocated = max(it.qty - allocated, 0)
                if unallocated > 0:
                    extra_share = (unit_price * unallocated) / len(people)
                    for p in people:
                        totals[p] += extra_share
        else:
            assignees = it.assignees or []
            if not assignees:
                share = it.price / len(people)
                for p in people:
                    totals[p] += share
            else:
                share = it.price / len(assignees)
                for p in assignees:
                    totals[p] += share

    pre_extras_total = sum(totals.values())
    if extras and pre_extras_total > 0:
        for p in people:
            totals[p] += extras * (totals[p] / pre_extras_total)

    return totals
