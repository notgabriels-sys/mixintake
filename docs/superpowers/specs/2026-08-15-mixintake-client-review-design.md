# Mixintake client-review HTML brief — design

**Date:** 2026-08-15
**Status:** Approved through Gabriel's standing instruction to continue building useful GitHub tools autonomously.

## Problem

Mixintake already makes a declared mix/mastering job brief auditable in Markdown and CSV. That
works for source control and spreadsheet review, but it leaves an engineer to reformat the
essential client conversation: which required source material is still declared missing, which
deliverables remain only proposed, and what those declarations do and do not prove.

## Decision

Add a self-contained `MIX_INTAKE_BRIEF.html` to the existing local output bundle. It presents
the same `IntakePlan` and `Assessment` as the current Markdown/CSV artifacts in a browser-ready,
print-friendly review document. It joins the manifest as a third generated content artifact with
its own SHA-256 and byte count.

The page is deliberately an intake review, not a client portal, upload destination, receipt,
approval, agreement, or delivery record. A human may open it locally or use the browser's own
print command, but Mixintake will not send it, generate a PDF, open a browser, receive files, or
perform an external action.

## User-facing behavior

`mixintake build INTAKE.toml --output NEW_DIRECTORY` will additionally write:

- `MIX_INTAKE_BRIEF.html` — a static local review page for declared job context, source
  requests, deliverable scope, and unresolved declared follow-up.

The page will always label itself `DECLARED INTAKE REVIEW — NOT SENT`. It will also surface the
existing assessment result and the existing all-caps boundary. When the assessment has
unresolved declarations, it will show the missing required source IDs and proposed deliverable
IDs in a dedicated follow-up section. These remain human-declared labels, not proof that a
source arrived or that a deliverable/relationship was approved.

## Rendering and safety

Data flow:

```text
IntakePlan + Assessment
        |
        +--> render_html()
        |      |
        |      +--> MIX_INTAKE_BRIEF.html
        |
        +--> existing artifact manifest + SHA-256/byte records
```

`render_html(plan, assessment)` will use only existing in-memory declarations and assessment
values. Every declaration-derived value rendered into HTML, including job metadata, source and
deliverable identifiers, labels, status fields, requests, format descriptions, notes, and
follow-up labels, will pass through Python's standard-library `html.escape` with attribute
escaping enabled. Literal HTML, CSS, headings, and policy language remain developer-controlled.

The artifact will have no JavaScript, inline event handler, remote font, stylesheet, image,
iframe, URL, source path, local path, network operation, or runtime package dependency. It uses
semantic tables, internal CSS, system fonts, responsive layout, and `@media print` only.

## Bundle and manifest behavior

The existing fresh-output policy remains unchanged: an existing output path fails before any
bundle is written. `MIX_INTAKE_BRIEF.html` becomes the third named content artifact in the
manifest. The manifest continues to contain only declared job context, unresolved declaration
IDs, and generated artifact evidence; it will not add source-file, output-directory, client
contact, rights, payment, agreement, delivery, or approval data.

## Explicit non-goals

- No audio/source upload, receipt, inspection, format/loudness/peak QC, rights check, DAW
  control, or source hash.
- No email, web hosting, client portal, tracking, analytics, payment, rate, contract,
  booking, delivery, approval, or PDF automation.
- No change to Mixintake's TOML schema, status calculation, CSV, or declared-boundary meaning.
- No use of real project, artist, source-file, or client data in tests or examples.

## Acceptance criteria

1. A normal build creates `MIX_INTAKE_BRIEF.html` and the manifest records its correct hash and
   byte count alongside the Markdown and CSV artifacts.
2. The page makes the current declared status, unresolved IDs, source checklist, deliverable
   checklist, and existing non-receipt/non-agreement boundary visible.
3. Hostile declaration text is rendered as literal text rather than browser markup.
4. The tool remains local-only, dependency-free at runtime, and non-overwriting.
5. The full suite, lint, formatter, compilation, source/wheel smoke test, and focused security
   review pass before a draft PR is opened.
