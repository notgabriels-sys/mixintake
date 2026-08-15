"""Human-readable declared intake brief rendering for Mixintake."""

import csv
import hashlib
import json
from html import escape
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


def html_text(value: object) -> str:
    """Render a declared value as text rather than browser-interpreted markup."""
    return escape(str(value), quote=True)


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


def render_html(plan: IntakePlan, assessment: Assessment) -> str:
    """Render a self-contained local intake-review page without receiving or sending files."""
    boundary = FOLLOW_UP_BOUNDARY if assessment.status == "needs-follow-up" else DECLARED_BOUNDARY
    source_rows = []
    for source in plan.sources:
        required = "Required" if source.required else "Optional"
        source_rows.append(
            "\n".join(
                [
                    "      <tr>",
                    f'        <td class="numeric">{html_text(source.position)}</td>',
                    f"        <td>{html_text(source.label)}</td>",
                    f"        <td>{required}</td>",
                    f"        <td>{html_text(source.state)}</td>",
                    f'        <td class="prose">{html_text(source.request)}</td>',
                    f'        <td class="prose">{html_text(source.notes)}</td>',
                    "      </tr>",
                ]
            )
        )
    deliverable_rows = []
    for deliverable in plan.deliverables:
        deliverable_rows.append(
            "\n".join(
                [
                    "      <tr>",
                    f'        <td class="numeric">{html_text(deliverable.position)}</td>',
                    f"        <td>{html_text(deliverable.label)}</td>",
                    f'        <td class="prose">{html_text(deliverable.format_description)}</td>',
                    f"        <td>{html_text(deliverable.state)}</td>",
                    f'        <td class="prose">{html_text(deliverable.notes)}</td>',
                    "      </tr>",
                ]
            )
        )

    follow_up_sections = []
    if assessment.missing_required_source_ids:
        missing_ids = "".join(
            f"\n          <li>{html_text(source_id)}</li>"
            for source_id in assessment.missing_required_source_ids
        )
        follow_up_sections.append(
            "\n".join(
                [
                    "      <div>",
                    "        <h3>Missing required declared sources</h3>",
                    f"        <ul>{missing_ids}\n        </ul>",
                    "      </div>",
                ]
            )
        )
    if assessment.proposed_deliverable_ids:
        proposed_ids = "".join(
            f"\n          <li>{html_text(deliverable_id)}</li>"
            for deliverable_id in assessment.proposed_deliverable_ids
        )
        follow_up_sections.append(
            "\n".join(
                [
                    "      <div>",
                    "        <h3>Proposed declared deliverables</h3>",
                    f"        <ul>{proposed_ids}\n        </ul>",
                    "      </div>",
                ]
            )
        )
    follow_up = "\n".join(follow_up_sections)
    if not follow_up:
        follow_up = (
            "      <p>Every required source and deliverable has a declared settled state. "
            "That remains a human declaration, not proof of source receipt, scope agreement, "
            "or delivery.</p>"
        )

    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html_text(plan.job.title)} — intake review</title>
  <style>
    :root {{
      color: #202124;
      background: #f3f1ec;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    }}

    * {{ box-sizing: border-box; }}

    body {{
      margin: 0;
      background: #f3f1ec;
      line-height: 1.45;
    }}

    main {{
      width: min(100% - 2rem, 72rem);
      margin: 2rem auto;
      padding: clamp(1.5rem, 4vw, 4rem);
      background: #ffffff;
      box-shadow: 0 0.8rem 3rem rgb(24 28 32 / 12%);
    }}

    h1, h2, h3, p {{ margin: 0; }}

    h1 {{
      max-width: 36rem;
      font-size: clamp(2rem, 5vw, 4.25rem);
      line-height: 1;
      letter-spacing: -0.05em;
    }}

    h2 {{
      margin-bottom: 0.75rem;
      font-size: 0.9rem;
      letter-spacing: 0.08em;
      text-transform: uppercase;
    }}

    h3 {{
      color: #675b4b;
      font-size: 0.78rem;
      letter-spacing: 0.06em;
      text-transform: uppercase;
    }}

    .eyebrow, .draft-state {{
      font-size: 0.78rem;
      font-weight: 700;
      letter-spacing: 0.08em;
      text-transform: uppercase;
    }}

    .eyebrow {{ color: #675b4b; }}

    .draft-state {{
      display: inline-block;
      margin-top: 1.5rem;
      padding: 0.4rem 0.55rem;
      color: #ffffff;
      background: #202124;
    }}

    .boundary {{
      margin-top: 1.25rem;
      color: #675b4b;
      font-size: 0.75rem;
      font-weight: 700;
      letter-spacing: 0.04em;
      text-transform: uppercase;
    }}

    .metadata {{
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 1rem 2rem;
      margin-top: 2.5rem;
    }}

    .metadata div, .follow-up div {{ border-top: 1px solid #d9d7d0; padding-top: 0.45rem; }}

    dt {{
      color: #675b4b;
      font-size: 0.7rem;
      font-weight: 700;
      letter-spacing: 0.08em;
      text-transform: uppercase;
    }}

    dd {{ margin: 0.15rem 0 0; font-weight: 600; }}

    section {{ margin-top: 3rem; }}

    .follow-up {{
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 1rem 2rem;
    }}

    .follow-up p {{ grid-column: 1 / -1; }}

    ul {{ margin: 0.55rem 0 0; padding-left: 1.1rem; }}

    table {{ width: 100%; border-collapse: collapse; font-size: 0.88rem; }}

    th, td {{ padding: 0.65rem 0.45rem; border-bottom: 1px solid #d9d7d0; text-align: left; }}

    th {{
      color: #675b4b;
      font-size: 0.68rem;
      letter-spacing: 0.06em;
      text-transform: uppercase;
      vertical-align: bottom;
    }}

    .numeric {{ text-align: right; white-space: nowrap; }}

    .prose {{ white-space: pre-wrap; }}

    footer {{
      margin-top: 3rem;
      padding-top: 1rem;
      border-top: 1px solid #202124;
      font-size: 0.82rem;
    }}

    @media (max-width: 44rem) {{
      main {{ width: 100%; margin: 0; box-shadow: none; }}
      .metadata, .follow-up {{ grid-template-columns: 1fr; }}
      table {{ display: block; overflow-x: auto; }}
    }}

    @media print {{
      :root, body {{ background: #ffffff; }}
      main {{ width: auto; margin: 0; padding: 0; box-shadow: none; }}
      table {{ font-size: 8pt; }}
      th, td {{ padding: 0.3rem 0.2rem; }}
      section, tr {{ break-inside: avoid; }}
    }}
  </style>
</head>
<body>
  <main>
    <header>
      <p class="eyebrow">Local client-review document</p>
      <h1>{html_text(plan.job.title)}</h1>
      <p class="draft-state">DECLARED INTAKE REVIEW — NOT SENT</p>
      <p class="boundary">{html_text(boundary)}</p>
      <dl class="metadata">
        <div>
          <dt>Declared status</dt>
          <dd>{html_text(assessment.status)}</dd>
        </div>
        <div>
          <dt>Requested service</dt>
          <dd>{html_text(plan.job.service)}</dd>
        </div>
        <div>
          <dt>Client</dt>
          <dd>{html_text(plan.job.client)}</dd>
        </div>
        <div>
          <dt>Project</dt>
          <dd>{html_text(plan.job.project)}</dd>
        </div>
      </dl>
    </header>

    <section>
      <h2>Declared follow-up</h2>
      <div class="follow-up">
{follow_up}
      </div>
    </section>

    <section>
      <h2>Declared source-material checklist</h2>
      <table>
        <thead>
          <tr>
            <th>#</th>
            <th>Label</th>
            <th>Required</th>
            <th>Declared state</th>
            <th>Requested material</th>
            <th>Notes</th>
          </tr>
        </thead>
        <tbody>
{chr(10).join(source_rows)}
        </tbody>
      </table>
    </section>

    <section>
      <h2>Declared deliverable scope</h2>
      <table>
        <thead>
          <tr>
            <th>#</th>
            <th>Label</th>
            <th>Format detail</th>
            <th>Declared state</th>
            <th>Notes</th>
          </tr>
        </thead>
        <tbody>
{chr(10).join(deliverable_rows)}
        </tbody>
      </table>
    </section>

    <section>
      <h2>Declared intake basis</h2>
      <p class="prose">{html_text(plan.job.requirements_basis)}</p>
    </section>

    <footer>
      This is a local human-declared intake review. It has not been sent and does not receive
      or inspect source files, establish source receipt, verify audio content or format, confirm
      rights or scope agreement, implement revisions, deliver assets, or prove approval.
    </footer>
  </main>
</body>
</html>
"""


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
    intake_html = render_html(plan, assessment)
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
            "MIX_INTAKE_BRIEF.html": artifact_record(intake_html),
            "intake-checklist.csv": artifact_record(intake_checklist),
        },
    }

    output_path.mkdir(parents=True)
    (output_path / "MIX_INTAKE_BRIEF.md").write_text(intake_brief, encoding="utf-8")
    (output_path / "MIX_INTAKE_BRIEF.html").write_text(intake_html, encoding="utf-8")
    (output_path / "intake-checklist.csv").write_text(intake_checklist, encoding="utf-8")
    (output_path / "manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
