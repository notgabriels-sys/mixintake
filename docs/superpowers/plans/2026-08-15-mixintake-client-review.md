# Mixintake client-review HTML brief — implementation plan

> **Implementation note:** Work on `codex/mixintake-client-review`. The product decision and
> boundaries are defined in
> `docs/superpowers/specs/2026-08-15-mixintake-client-review-design.md`.

## Goal

Add a safe, self-contained `MIX_INTAKE_BRIEF.html` to Mixintake's existing local review packet
without changing its input schema, declared-state assessment, file-receipt boundary, or
non-overwriting behavior.

## Task 1: Establish safe HTML-renderer behavior with a failing test

**Files:**

- Modify: `tests/test_report.py`
- Modify: `src/mixintake/report.py`

1. Add a `render_html(plan, assessment)` test using the fictional plan. Assert it shows the
   local unsent state, existing follow-up boundary, unresolved source/deliverable IDs, and
   representative source/deliverable declarations.
2. Create a second fictional plan with hostile HTML-sensitive text across job values, source
   identifiers/labels/requests/notes, and deliverable identifiers/labels/format/notes. Assert
   escaped text is present and raw `<script>` markup is absent.
3. Run the focused test and confirm it fails because `render_html` does not exist.
4. Add a standard-library `html.escape` helper and a semantic, self-contained renderer. Route
   every declaration-derived text value through that helper; use only static structure and CSS.
5. Rerun the focused test, lint, and formatter until it passes.

## Task 2: Include the HTML brief in the bundle and manifest test-first

**Files:**

- Modify: `tests/test_report.py`
- Modify: `src/mixintake/report.py`

1. Extend the existing output test to expect `MIX_INTAKE_BRIEF.html` beside the Markdown, CSV,
   and manifest files.
2. Assert the generated HTML contains its visible draft/boundary state and the manifest records
   its SHA-256 and byte count matching the file.
3. Run the focused test and confirm it fails before the writer is changed.
4. Render the HTML in `write_bundle`, include its fixed filename in the artifact map, and write
   it only after the existing fresh-output rejection check.
5. Rerun the full report test module. Preserve existing output-path refusal behavior.

## Task 3: Document the right manual handoff

**Files:**

- Modify: `README.md`

1. Update the feature and output-bundle lists to include the HTML review page and correct the
   manifest artifact count.
2. Explain that the browser page can be opened or printed manually, but Mixintake does not send
   email, generate a PDF, open a browser, receive files, or establish approval.
3. Keep existing wording clear that `received`/`confirmed` are human declarations, not proof of
   actual audio receipt, quality, agreement, or delivery.

## Task 4: Verify and publish without overclaiming

**Files:**

- Verify: changed source, tests, docs, package artifacts, and generated fictional output

1. Run `pytest -q`, `ruff check src tests`, `ruff format --check src tests`, and
   `python -m compileall -q src` in an isolated environment.
2. Build sdist/wheel, install the wheel in a fresh environment, run the fictional CLI example,
   and verify that its settled-declaration exit code remains `0`, that there are three hashed
   artifacts, and that no local path appears in the manifest.
3. Run `git diff --check` and a focused security diff review of escaping, static HTML resources,
   fixed artifact paths, and no-receipt/no-external-action boundaries.
4. Push normally and open a **draft** PR against `codex/initial-implementation`. Do not merge,
   mark ready, or claim actual client receipt, approval, payment, or delivery.
