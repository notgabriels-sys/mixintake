"""Human-readable declared intake brief rendering for Mixintake."""

import csv
import hashlib
import json
from io import StringIO
from pathlib import Path

from mixintake.config import IntakePlan
from mixintake.service import Assessment

DECLARED_BOUNDARY = (
    "DECLARED MIX/MASTERING INTAKE - SOURCE RECEIPT, AUDIO CONTENT, FORMAT, RIGHTS, SCOPE "
    "AGREEMENT, REVISION, DELIVERY, AND APPROVAL UNVERIFIED"
)
FOLLOW_UP_BOUNDARY = (
    "INTAKE NEEDS DECLARED FOLLOW-UP - REQUIRED SOURCE OR SCOPE DECLARATIONS REMAIN OPEN; "
    "SOURCE RECEIPT, AUDIO CONTENT, FORMAT, RIGHTS, SCOPE AGREEMENT, REVISION, DELIVERY, AND "
    "APPROVAL UNVERIFIED"
)


def markdown_cell(value: str) -> str:
    """Keep declared text within one portable Markdown table cell."""
    return (
        value.replace("\\", "\\\\")
        .replace("|", "\\|")
        .replace("\r\n", "\n")
        .replace("\r", "\n")
        .replace("\n", "<br>")
    )


def render_markdown(plan: IntakePlan, assessment: Assessment) -> str:
    """Render a declared job intake brief without receiving, checking, or changing source files."""
    boundary = FOLLOW_UP_BOUNDARY if assessment.status == "needs-follow-up" else DECLARED_BOUNDARY
    lines = [
        f"# Mix intake: {plan.job.title}",
        "",
        "## Declared intake status",
        "",
        f"**Status:** {assessment.status}",
        "",
        f"**Boundary:** {boundary}",
        "",
        f"**Client:** {plan.job.client}",
        f"**Project:** {plan.job.project}",
        f"**Requested service:** {plan.job.service}",
        f"**Declared basis:** {plan.job.requirements_basis}",
        "",
    ]
    if assessment.missing_required_source_ids:
        lines.extend(
            [
                "**Missing required declared sources: "
                + ", ".join(assessment.missing_required_source_ids)
                + "**",
                "",
            ]
        )
    if assessment.proposed_deliverable_ids:
        lines.extend(
            [
                "**Proposed declared deliverables: "
                + ", ".join(assessment.proposed_deliverable_ids)
                + "**",
                "",
            ]
        )

    lines.extend(
        [
            "## Declared source-material checklist",
            "",
            "| Position | Label | Required | Declared state | Requested material | Notes |",
            "| ---: | --- | --- | --- | --- | --- |",
        ]
    )
    for source in plan.sources:
        lines.append(
            "| "
            f"{source.position} | {markdown_cell(source.label)} | "
            f"{str(source.required).lower()} | {markdown_cell(source.state)} | "
            f"{markdown_cell(source.request)} | {markdown_cell(source.notes)} |"
        )

    lines.extend(
        [
            "",
            "## Declared deliverable scope",
            "",
            "| Position | Label | Format detail | Declared state | Notes |",
            "| ---: | --- | --- | --- | --- |",
        ]
    )
    for deliverable in plan.deliverables:
        lines.append(
            "| "
            f"{deliverable.position} | {markdown_cell(deliverable.label)} | "
            f"{markdown_cell(deliverable.format_description)} | "
            f"{markdown_cell(deliverable.state)} | {markdown_cell(deliverable.notes)} |"
        )
    return "\n".join(lines) + "\n"


def render_csv(plan: IntakePlan) -> str:
    """Render declared source and deliverable rows in a single portable intake table."""
    fields = (
        "section",
        "id",
        "position",
        "label",
        "required",
        "state",
        "details",
        "notes",
    )
    buffer = StringIO()
    writer = csv.DictWriter(buffer, fieldnames=fields, lineterminator="\n")
    writer.writeheader()
    for source in plan.sources:
        writer.writerow(
            {
                "section": "source",
                "id": source.id,
                "position": source.position,
                "label": source.label,
                "required": str(source.required).lower(),
                "state": source.state,
                "details": source.request,
                "notes": source.notes,
            }
        )
    for deliverable in plan.deliverables:
        writer.writerow(
            {
                "section": "deliverable",
                "id": deliverable.id,
                "position": deliverable.position,
                "label": deliverable.label,
                "required": "",
                "state": deliverable.state,
                "details": deliverable.format_description,
                "notes": deliverable.notes,
            }
        )
    return buffer.getvalue()


def render_followup(plan: IntakePlan, assessment: Assessment) -> str:
    """Render a plain-text follow-up draft for unresolved declarations.

    The output is declaration-driven and does not include any file/approval truth.
    """
    boundary = FOLLOW_UP_BOUNDARY if assessment.status == "needs-follow-up" else DECLARED_BOUNDARY
    lines = [
        f"Mix intake follow-up draft: {plan.job.title}",
        "",
        f"Client: {plan.job.client}",
        f"Project: {plan.job.project}",
        f"Service: {plan.job.service}",
        f"Boundary: {boundary}",
        "",
        f"Declared status: {assessment.status}",
        "",
    ]

    if not assessment.missing_required_source_ids and not assessment.proposed_deliverable_ids:
        lines.append("No follow-up declarations are currently pending.")
        return "\n".join(lines) + "\n"

    if assessment.missing_required_source_ids:
        lines.extend(["Missing required declared sources:"])
        sources_by_id = {source.id: source for source in plan.sources}
        for source_id in assessment.missing_required_source_ids:
            source = sources_by_id[source_id]
            lines.append(f"- {source.id}: {source.label} (request: {source.request})")
            if source.notes:
                lines.append(f"  Notes: {source.notes}")

    if assessment.proposed_deliverable_ids:
        if assessment.missing_required_source_ids:
            lines.append("")
        lines.extend(["Proposed declared deliverables:"])
        deliverables_by_id = {deliverable.id: deliverable for deliverable in plan.deliverables}
        for deliverable_id in assessment.proposed_deliverable_ids:
            deliverable = deliverables_by_id[deliverable_id]
            lines.append(
                f"- {deliverable.id}: {deliverable.label} "
                f"(format: {deliverable.format_description})"
            )
            if deliverable.notes:
                lines.append(f"  Notes: {deliverable.notes}")

    lines.extend(
        [
            "",
            "Reply with the missing source declarations and confirmation for each proposed",
            "scope item before build can move to a declared status.",
        ]
    )
    return "\n".join(lines) + "\n"


def artifact_record(content: str) -> dict[str, int | str]:
    """Describe a generated text artifact without including its local output location."""
    encoded = content.encode("utf-8")
    return {"sha256": hashlib.sha256(encoded).hexdigest(), "bytes": len(encoded)}


def write_bundle(plan: IntakePlan, assessment: Assessment, output_dir: Path) -> None:
    """Write a new portable declared-intake folder and never overwrite a prior handoff."""
    output_path = Path(output_dir)
    if output_path.exists():
        raise FileExistsError(f"refusing to overwrite existing output: {output_path}")

    intake_brief = render_markdown(plan, assessment)
    intake_checklist = render_csv(plan)
    boundary = FOLLOW_UP_BOUNDARY if assessment.status == "needs-follow-up" else DECLARED_BOUNDARY
    manifest = {
        "schema_version": 1,
        "tool": "mixintake",
        "declared_status": assessment.status,
        "boundary": boundary,
        "job": {
            "title": plan.job.title,
            "client": plan.job.client,
            "project": plan.job.project,
            "service": plan.job.service,
            "requirements_basis": plan.job.requirements_basis,
        },
        "assessment": {
            "missing_required_source_ids": list(assessment.missing_required_source_ids),
            "proposed_deliverable_ids": list(assessment.proposed_deliverable_ids),
        },
        "artifacts": {
            "MIX_INTAKE_BRIEF.md": artifact_record(intake_brief),
            "intake-checklist.csv": artifact_record(intake_checklist),
        },
    }

    output_path.mkdir(parents=True)
    (output_path / "MIX_INTAKE_BRIEF.md").write_text(intake_brief, encoding="utf-8")
    (output_path / "intake-checklist.csv").write_text(intake_checklist, encoding="utf-8")
    (output_path / "manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
