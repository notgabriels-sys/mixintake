"""Behavioral tests for Mixintake human-readable intake outputs."""

import hashlib
import json
from dataclasses import replace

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


def test_render_html_keeps_follow_up_visible_and_escapes_declared_text() -> None:
    """A browser-review page must keep every hostile declaration as literal visible text."""
    plan = example_plan()
    hostile_plan = replace(
        plan,
        job=replace(
            plan.job,
            title='<script>alert("title")</script>',
            client="Client & <review>",
            project="Project <draft>",
            service="mixing & <mastering>",
            requirements_basis="Basis & <human review>",
        ),
        sources=(
            replace(
                plan.sources[0],
                id="source<script>",
                label="Source & <label>",
                request="Request & <details>",
                notes="Notes & <follow-up>",
            ),
            *plan.sources[1:],
        ),
        deliverables=(
            replace(
                plan.deliverables[0],
                id="deliverable<script>",
                label="Deliverable & <label>",
                format_description="Format & <details>",
                notes="Notes & <confirmation>",
            ),
        ),
    )

    content = report.render_html(hostile_plan, service.assess(hostile_plan))
    visible_text = " ".join(content.split())

    assert "<!doctype html>" in content.lower()
    assert "DECLARED INTAKE REVIEW — NOT SENT" in content
    assert "INTAKE NEEDS DECLARED FOLLOW-UP" in content
    assert "Missing required declared sources" in visible_text
    assert "Proposed declared deliverables" in visible_text
    assert "&lt;script&gt;alert(&quot;title&quot;)&lt;/script&gt;" in content
    assert "Client &amp; &lt;review&gt;" in content
    assert "Source &amp; &lt;label&gt;" in content
    assert "deliverable&lt;script&gt;" in content
    assert "Format &amp; &lt;details&gt;" in content
    assert '<script>alert("title")</script>' not in content
    assert "<script" not in content
    assert "<link " not in content


def test_render_csv_makes_source_and_deliverable_checklists_spreadsheet_ready() -> None:
    """A single portable table should retain the requested material and proposed output details."""
    content = report.render_csv(example_plan())

    assert content.splitlines()[0] == ("section,id,position,label,required,state,details,notes")
    assert "source,stems,1,Declared consolidated stems,true,missing," in content
    assert "deliverable,mix-print,1,Declared stereo mix print,,proposed," in content


def test_write_bundle_creates_a_portable_intake_brief_without_local_paths(
    tmp_path,
) -> None:
    """A client-facing handoff must retain only declared text and generated artifact facts."""
    output_dir = tmp_path / "mix-intake"
    plan = example_plan()

    report.write_bundle(plan, service.assess(plan), output_dir)

    assert sorted(path.name for path in output_dir.iterdir()) == [
        "MIX_INTAKE_BRIEF.html",
        "MIX_INTAKE_BRIEF.md",
        "intake-checklist.csv",
        "manifest.json",
    ]
    html_brief = output_dir / "MIX_INTAKE_BRIEF.html"
    html_content = html_brief.read_text(encoding="utf-8")
    assert "DECLARED INTAKE REVIEW — NOT SENT" in html_content
    assert "SOURCE RECEIPT, AUDIO CONTENT, FORMAT, RIGHTS" in html_content
    manifest = json.loads((output_dir / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["declared_status"] == "needs-follow-up"
    assert manifest["assessment"]["missing_required_source_ids"] == ["stems"]
    assert manifest["artifacts"]["MIX_INTAKE_BRIEF.html"]["bytes"] == html_brief.stat().st_size
    assert (
        manifest["artifacts"]["MIX_INTAKE_BRIEF.html"]["sha256"]
        == hashlib.sha256(html_brief.read_bytes()).hexdigest()
    )
    assert str(tmp_path) not in json.dumps(manifest)
