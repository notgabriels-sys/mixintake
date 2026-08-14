"""Behavioral tests for Mixintake declared follow-up assessment."""

from mixintake import config, service


def make_plan(source_state: str, deliverable_state: str) -> config.IntakePlan:
    """Create one fictional source/declaration pair with selected human-declared states."""
    return config.IntakePlan(
        job=config.Job(
            title="Example mix intake",
            client="Example Client",
            project="Example Project",
            service="mixing",
            requirements_basis="Client- and engineer-declared intake brief.",
        ),
        sources=(
            config.Source(
                id="stems",
                position=1,
                label="Declared consolidated stems",
                required=True,
                state=source_state,
                request="One consolidated stem set from the agreed session start.",
                notes="",
            ),
        ),
        deliverables=(
            config.Deliverable(
                id="mix-print",
                position=1,
                label="Declared stereo mix print",
                format_description="Artist-declared delivery format.",
                state=deliverable_state,
                notes="",
            ),
        ),
    )


def test_assess_marks_required_missing_source_or_proposed_deliverable_as_follow_up() -> None:
    """The client-facing intake must make unreceived inputs and open scope choices explicit."""
    assessment = service.assess(make_plan("missing", "proposed"))

    assert assessment.status == "needs-follow-up"
    assert assessment.missing_required_source_ids == ("stems",)
    assert assessment.proposed_deliverable_ids == ("mix-print",)


def test_assess_marks_received_required_sources_and_confirmed_scope_as_declared() -> None:
    """A declared status remains intentionally narrower than real transfer or agreement evidence."""
    assessment = service.assess(make_plan("received", "confirmed"))

    assert assessment.status == "declared"
    assert assessment.missing_required_source_ids == ()
    assert assessment.proposed_deliverable_ids == ()
