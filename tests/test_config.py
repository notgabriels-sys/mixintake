"""Behavioral tests for Mixintake declared job-scope parsing."""

import textwrap

import pytest

from mixintake import config


def source_block(
    identifier="stems",
    position=1,
    label="Declared consolidated stems",
    required="true",
    state="received",
    request="One consolidated stem set from the agreed session start.",
    notes="",
):
    """Return a fictional source-material declaration for parser behavior tests."""
    return textwrap.dedent(
        f"""
        [[sources]]
        id = "{identifier}"
        position = {position}
        label = "{label}"
        required = {required}
        state = "{state}"
        request = "{request}"
        notes = "{notes}"
        """
    ).strip()


def deliverable_block(
    identifier="mix-print",
    position=1,
    label="Declared stereo mix print",
    format_description="Artist-declared delivery format.",
    state="confirmed",
    notes="",
):
    """Return a fictional deliverable declaration for parser behavior tests."""
    return textwrap.dedent(
        f"""
        [[deliverables]]
        id = "{identifier}"
        position = {position}
        label = "{label}"
        format_description = "{format_description}"
        state = "{state}"
        notes = "{notes}"
        """
    ).strip()


def write_plan(directory, sources=None, deliverables=None, service="mixing"):
    """Write a deliberately fictional mix/mastering intake plan."""
    plan_path = directory / "intake.toml"
    plan_path.write_text(
        textwrap.dedent(
            f"""
            [job]
            title = "Example mix intake"
            client = "Example Client"
            project = "Example Project"
            service = "{service}"
            requirements_basis = "Client- and engineer-declared intake brief."

            {sources or source_block()}

            {deliverables or deliverable_block()}
            """
        ).strip(),
        encoding="utf-8",
    )
    return plan_path


def test_load_plan_sorts_declared_sources_and_deliverables_by_position(
    tmp_path,
) -> None:
    """The printed intake must retain one stable declaration order for each checklist."""
    plan_path = write_plan(
        tmp_path,
        sources="\n\n".join(
            [
                source_block(identifier="notes", position=2, label="Declared mix notes"),
                source_block(identifier="stems", position=1),
            ]
        ),
        deliverables="\n\n".join(
            [
                deliverable_block(identifier="instrumental", position=2),
                deliverable_block(identifier="mix-print", position=1),
            ]
        ),
    )

    plan = config.load_plan(plan_path)

    assert plan.job.service == "mixing"
    assert [source.id for source in plan.sources] == ["stems", "notes"]
    assert [deliverable.id for deliverable in plan.deliverables] == [
        "mix-print",
        "instrumental",
    ]


def test_load_plan_rejects_duplicate_source_ids_or_noncontiguous_positions(
    tmp_path,
) -> None:
    """Ambiguous source identifiers or gaps cannot make a handoff look fully specified."""
    plan_path = write_plan(
        tmp_path,
        sources="\n\n".join(
            [
                source_block(identifier="stems", position=1),
                source_block(identifier="STEMS", position=2, label="Other stems"),
            ]
        ),
    )

    with pytest.raises(ValueError, match="source IDs must be unique"):
        config.load_plan(plan_path)


def test_load_plan_rejects_unknown_state_or_service(tmp_path) -> None:
    """An unclear declared status must not silently appear as an agreed intake outcome."""
    plan_path = write_plan(tmp_path, service="editing")

    with pytest.raises(ValueError, match="service"):
        config.load_plan(plan_path)


def test_load_plan_rejects_non_boolean_required_field(tmp_path) -> None:
    """Requiredness must be explicit because it changes whether the intake needs follow-up."""
    plan_path = write_plan(tmp_path, sources=source_block(required='"usually"'))

    with pytest.raises(TypeError, match="required"):
        config.load_plan(plan_path)


def test_load_plan_rejects_an_unknown_deliverable_state(tmp_path) -> None:
    """A delivery expectation needs an implemented declaration state, not an ambiguous synonym."""
    plan_path = write_plan(tmp_path, deliverables=deliverable_block(state="approved"))

    with pytest.raises(ValueError, match="deliverable state"):
        config.load_plan(plan_path)
