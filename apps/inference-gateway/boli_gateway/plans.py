"""Plan limits (PRD section 10.6). Do not invent values; change them in the PRD first."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Plan:
    rpm: int
    concurrency: int
    chars_per_min: int
    max_chars_per_request: int


PLANS: dict[str, Plan] = {
    "free": Plan(10, 1, 2_000, 1_000),
    "starter": Plan(60, 2, 20_000, 5_000),
    "creator": Plan(180, 5, 80_000, 20_000),
    "pro": Plan(600, 15, 400_000, 50_000),
    "business": Plan(1_800, 40, 1_500_000, 100_000),
}
PLAN_ORDER = ["free", "starter", "creator", "pro", "business", "enterprise"]


def plan_for(name: str) -> Plan:
    return PLANS.get(name, PLANS["business"])  # enterprise: dedicated endpoint, negotiated
