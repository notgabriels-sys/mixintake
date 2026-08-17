"""Command-line interface for offline declared Mixintake briefs."""

import argparse
import sys
import tomllib
from collections.abc import Sequence
from pathlib import Path

from mixintake.config import IntakePlan, load_plan
from mixintake.report import (
    DECLARED_BOUNDARY,
    FOLLOW_UP_BOUNDARY,
    render_followup,
    write_bundle,
)
from mixintake.service import Assessment, assess


def build_parser() -> argparse.ArgumentParser:
    """Build Mixintake's deliberately small, offline command-line interface."""
    parser = argparse.ArgumentParser(
        prog="mixintake",
        description="Validate and render a declared mix or mastering intake brief.",
    )
    subcommands = parser.add_subparsers(dest="command", required=True)

    check = subcommands.add_parser(
        "check",
        help="read a declared mix/mastering intake and report its declared status",
    )
    check.add_argument("plan", type=Path, help="path to a mix-intake TOML file")

    build = subcommands.add_parser(
        "build",
        help="write a new printable declared mix/mastering intake folder",
    )
    build.add_argument("plan", type=Path, help="path to a mix-intake TOML file")
    build.add_argument(
        "--output",
        "-o",
        type=Path,
        required=True,
        help="new output directory for Markdown, CSV, and manifest",
    )

    followup = subcommands.add_parser(
        "followup",
        help="write a declared follow-up draft for unresolved sources and deliverables",
    )
    followup.add_argument("plan", type=Path, help="path to a mix-intake TOML file")
    followup.add_argument(
        "--output",
        "-o",
        type=Path,
        default=None,
        help="optional output file path for the follow-up draft",
    )
    return parser


def load_declared_plan(path: Path) -> IntakePlan | None:
    """Load human-authored TOML and translate ordinary authoring errors for the CLI."""
    try:
        return load_plan(path)
    except (KeyError, OSError, TypeError, ValueError, tomllib.TOMLDecodeError) as error:
        print(f"mixintake: invalid plan: {error}", file=sys.stderr)
        return None


def render_status(plan: IntakePlan, assessment: Assessment) -> str:
    """Describe declared follow-up state without asserting any external file or agreement fact."""
    boundary = FOLLOW_UP_BOUNDARY if assessment.status == "needs-follow-up" else DECLARED_BOUNDARY
    lines = [
        f"Declared status: {assessment.status}",
        f"Declared sources: {len(plan.sources)}",
        f"Declared deliverables: {len(plan.deliverables)}",
        f"Boundary: {boundary}",
    ]
    if assessment.missing_required_source_ids:
        lines.append(
            "Missing required declared sources: "
            + ", ".join(assessment.missing_required_source_ids)
        )
    if assessment.proposed_deliverable_ids:
        lines.append(
            "Proposed declared deliverables: " + ", ".join(assessment.proposed_deliverable_ids)
        )
    return "\n".join(lines)


def status_code(assessment: Assessment) -> int:
    """Return an attention exit status until required inputs and scope are explicitly declared."""
    return 0 if assessment.status == "declared" else 2


def main(argv: Sequence[str] | None = None) -> int:
    """Run Mixintake without receiving, inspecting, transferring, or modifying source material."""
    arguments = build_parser().parse_args(argv)
    plan = load_declared_plan(arguments.plan)
    if plan is None:
        return 1

    assessment = assess(plan)
    if arguments.command == "check":
        print(render_status(plan, assessment))
        return status_code(assessment)

    if arguments.command == "followup":
        draft = render_followup(plan, assessment)
        if arguments.output is None:
            print(draft)
            return status_code(assessment)

        try:
            if arguments.output.exists():
                raise FileExistsError(
                    f"refusing to overwrite existing follow-up draft: {arguments.output}"
                )
            arguments.output.write_text(draft, encoding="utf-8")
        except OSError as error:
            print(f"mixintake: unable to write follow-up draft: {error}", file=sys.stderr)
            return 1
        print(f"Wrote mixintake follow-up draft: {arguments.output}")
        return status_code(assessment)

    try:
        write_bundle(plan, assessment, arguments.output)
    except OSError as error:
        print(f"mixintake: unable to write mix intake bundle: {error}", file=sys.stderr)
        return 1
    print(render_status(plan, assessment))
    print(f"Wrote declared mix intake bundle: {arguments.output}")
    return status_code(assessment)


if __name__ == "__main__":
    raise SystemExit(main())
