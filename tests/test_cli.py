"""Behavioral tests for Mixintake's command-line interface."""

from pathlib import Path

from mixintake.cli import main


def write_plan(
    directory: Path,
    source_state: str = "received",
    deliverable_state: str = "confirmed",
) -> Path:
    """Write a deliberately fictional mix intake plan for CLI behavior tests."""
    plan_path = directory / "intake.toml"
    plan_path.write_text(
        f"""
[job]
title = "Example mix intake"
client = "Example Client"
project = "Example Project"
service = "mixing"
requirements_basis = "Client- and engineer-declared intake brief."

[[sources]]
id = "stems"
position = 1
label = "Declared consolidated stems"
required = true
state = "{source_state}"
request = "One consolidated stem set from the agreed session start."
notes = ""

[[deliverables]]
id = "mix-print"
position = 1
label = "Declared stereo mix print"
format_description = "Artist-declared delivery format."
state = "{deliverable_state}"
notes = ""
""".strip(),
        encoding="utf-8",
    )
    return plan_path


def test_check_reports_a_declared_intake_without_creating_a_brief(tmp_path, capsys) -> None:
    """Check must read a declaration but leave its directory unchanged."""
    plan_path = write_plan(tmp_path)

    exit_code = main(["check", str(plan_path)])

    captured = capsys.readouterr()
    assert exit_code == 0
    assert "Declared status: declared" in captured.out
    assert "SOURCE RECEIPT, AUDIO CONTENT, FORMAT, RIGHTS" in captured.out
    assert sorted(path.name for path in tmp_path.iterdir()) == ["intake.toml"]


def test_build_writes_a_new_portable_mix_intake_bundle(tmp_path, capsys) -> None:
    """Build must produce the declared client brief, checklist CSV, and manifest."""
    plan_path = write_plan(tmp_path)
    output_dir = tmp_path / "mix-intake"

    exit_code = main(["build", str(plan_path), "--output", str(output_dir)])

    captured = capsys.readouterr()
    assert exit_code == 0
    assert "Wrote declared mix intake bundle" in captured.out
    assert sorted(path.name for path in output_dir.iterdir()) == [
        "MIX_INTAKE_BRIEF.md",
        "intake-checklist.csv",
        "manifest.json",
    ]


def test_check_returns_attention_status_when_required_inputs_or_scope_are_open(
    tmp_path, capsys
) -> None:
    """A missing required source or proposed deliverable must remain visible for follow-up."""
    plan_path = write_plan(tmp_path, source_state="missing", deliverable_state="proposed")

    exit_code = main(["check", str(plan_path)])

    captured = capsys.readouterr()
    assert exit_code == 2
    assert "Declared status: needs-follow-up" in captured.out
    assert "Missing required declared sources: stems" in captured.out
    assert "Proposed declared deliverables: mix-print" in captured.out


def test_followup_prints_declared_next_actions_to_stdout(tmp_path, capsys) -> None:
    """Follow-up should surface only unresolved declarations and preserve status semantics."""
    plan_path = write_plan(tmp_path, source_state="missing", deliverable_state="proposed")

    exit_code = main(["followup", str(plan_path)])

    captured = capsys.readouterr()
    assert exit_code == 2
    assert "Missing required declared sources:" in captured.out
    assert "Proposed declared deliverables:" in captured.out
    assert "No follow-up declarations are currently pending." not in captured.out


def test_followup_writes_a_draft_file_when_requested(tmp_path, capsys) -> None:
    """A follow-up draft file should be write-only and declaration-driven."""
    plan_path = write_plan(tmp_path, source_state="missing", deliverable_state="proposed")
    followup_file = tmp_path / "followup.txt"

    exit_code = main(["followup", str(plan_path), "--output", str(followup_file)])

    captured = capsys.readouterr()
    assert exit_code == 2
    assert followup_file.read_text(encoding="utf-8")
    assert "Wrote mixintake follow-up draft" in captured.out


def test_cli_reports_an_invalid_intake_without_a_traceback(tmp_path, capsys) -> None:
    """Human-editable declaration errors should yield one concise command-line error."""
    plan_path = write_plan(tmp_path, source_state="uploaded")

    exit_code = main(["check", str(plan_path)])

    captured = capsys.readouterr()
    assert exit_code == 1
    assert captured.out == ""
    assert "mixintake: invalid plan:" in captured.err
    assert "source state must be missing, received, or not-needed" in captured.err
