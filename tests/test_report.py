"""Behavioral tests for Mixintake human-readable intake outputs."""

import json

from mixintake import config, report, service


def example_plan() -> config.IntakePlan:
    """Create a fictional intake with declared follow-up work for report behavior tests."""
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
                state="missing",
                request="One consolidated stem set from the agreed session start.",
                notes="Do not infer alignment from this declaration.",
            ),
            config.Source(
                id="notes",
                position=2,
                label="Declared mix notes",
                required=False,
                state="received",
                request="A short creative-priority note.",
                notes="",
            ),
        ),
        deliverables=(
            config.Deliverable(
                id="mix-print",
                position=1,
                label="Declared stereo mix print",
                format_description="Artist-declared delivery format.",
                state="proposed",
                notes="Confirm the exact format directly with the client.",
            ),
        ),
    )


def test_render_markdown_keeps_declared_follow_up_and_intake_boundary_visible() -> None:
    """A brief must surface unresolved inputs without treating a text field as receipt evidence."""
    plan = example_plan()

    content = report.render_markdown(plan, service.assess(plan))

    assert "# Mix intake: Example mix intake" in content
    assert "INTAKE NEEDS DECLARED FOLLOW-UP" in content
    assert "SOURCE RECEIPT, AUDIO CONTENT, FORMAT, RIGHTS" in content
    assert "Missing required declared sources: stems" in content
    assert "Proposed declared deliverables: mix-print" in content
    assert "One consolidated stem set from the agreed session start." in content
    assert "Confirm the exact format directly with the client." in content


def test_render_csv_makes_source_and_deliverable_checklists_spreadsheet_ready() -> None:
    """A single portable table should retain the requested material and proposed output details."""
    content = report.render_csv(example_plan())

    assert content.splitlines()[0] == ("section,id,position,label,required,state,details,notes")
    assert "source,stems,1,Declared consolidated stems,true,missing," in content
    assert "deliverable,mix-print,1,Declared stereo mix print,,proposed," in content


def test_render_followup_drafts_only_unresolved_items() -> None:
    """Follow-up text must focus on unresolved input and scope declarations."""
    plan = example_plan()

    content = report.render_followup(plan, service.assess(plan))

    assert "Mix intake follow-up draft: Example mix intake" in content
    assert "Missing required declared sources:" in content
    assert "Proposed declared deliverables:" in content
    assert "- stems:" in content
    assert "- mix-print:" in content
    assert "No follow-up declarations are currently pending." not in content


def test_render_followup_marks_declared_state_as_done() -> None:
    """A zero-follow-up intake should explicitly say no follow-up is needed."""
    plan = config.IntakePlan(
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
                state="received",
                request="One consolidated stem set from the agreed session start.",
                notes="",
            ),
        ),
        deliverables=(
            config.Deliverable(
                id="mix-print",
                position=1,
                label="Declared stereo mix print",
                format_description="Artist- and engineer-declared delivery format.",
                state="confirmed",
                notes="",
            ),
        ),
    )

    content = report.render_followup(plan, service.assess(plan))

    assert "No follow-up declarations are currently pending." in content
    assert "Missing required declared sources" not in content
    assert "Proposed declared deliverables" not in content


def test_write_bundle_creates_a_portable_intake_brief_without_local_paths(
    tmp_path,
) -> None:
    """A client-facing handoff must retain only declared text and generated artifact facts."""
    output_dir = tmp_path / "mix-intake"
    plan = example_plan()

    report.write_bundle(plan, service.assess(plan), output_dir)

    assert sorted(path.name for path in output_dir.iterdir()) == [
        "MIX_INTAKE_BRIEF.md",
        "intake-checklist.csv",
        "manifest.json",
    ]
    manifest = json.loads((output_dir / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["declared_status"] == "needs-follow-up"
    assert manifest["assessment"]["missing_required_source_ids"] == ["stems"]
    assert str(tmp_path) not in json.dumps(manifest)
