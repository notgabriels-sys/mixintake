"""Declared follow-up assessment for Mixintake."""

from dataclasses import dataclass

from mixintake.config import IntakePlan


@dataclass(frozen=True)
class Assessment:
    """Narrow declared intake state with visibly unresolved human-follow-up items."""

    status: str
    missing_required_source_ids: tuple[str, ...]
    proposed_deliverable_ids: tuple[str, ...]


def assess(plan: IntakePlan) -> Assessment:
    """Assess only written intake declarations without receiving or validating source material."""
    missing_required_source_ids = tuple(
        source.id for source in plan.sources if source.required and source.state == "missing"
    )
    proposed_deliverable_ids = tuple(
        deliverable.id for deliverable in plan.deliverables if deliverable.state == "proposed"
    )
    status = (
        "needs-follow-up" if missing_required_source_ids or proposed_deliverable_ids else "declared"
    )
    return Assessment(
        status=status,
        missing_required_source_ids=missing_required_source_ids,
        proposed_deliverable_ids=proposed_deliverable_ids,
    )
