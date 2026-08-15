# Mixintake

Mixintake turns a human-authored TOML plan into a concise mix/mastering intake
brief: a readable Markdown statement of declared scope, a browser-review page,
a checklist CSV, and a path-free manifest with hashes for the three generated
content files.

It is an intake-coordination tool, not a file receiver, audio checker, or
contract system. It does **not** access or receive client files, open a DAW,
decode audio, measure format/loudness/peak, verify source alignment, inspect
rights or licenses, calculate fees/taxes, form an agreement, implement a mix
or master, deliver assets, or establish approval.

## What it gives you

- Validates ordered, unique source-material declarations and output-scope
  declarations.
- Keeps required source requests separate from optional context.
- Makes missing required sources and proposed deliverables visible at the top
  of the intake brief.
- Renders `MIX_INTAKE_BRIEF.md`, a self-contained `MIX_INTAKE_BRIEF.html`, and
  an `intake-checklist.csv` suitable for source review, a browser review, or a
  spreadsheet/email draft.
- Writes a path-free `manifest.json` with SHA-256 and byte counts for the three
  generated content files.
- Refuses to overwrite an existing output folder.

## What `declared` means

`declared` means every required source row is written as `received` or
`not-needed`, and every deliverable row is written as `confirmed` or
`not-needed`. These are **human-declared fields** in TOML, not independent
proof that a file arrived, that the file is usable, that format requirements
are correct, that scope/terms are agreed, or that any delivery occurred.

## Install and try it

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install .

mixintake check examples/mixintake-example.toml
mixintake build examples/mixintake-example.toml --output ./mix-intake
```

The example is completely fictional. Copy it to a new TOML file and replace
the declared labels and text with the current job brief; it contains no client,
artist, project, source-file, or delivery data.

## Commands and exit codes

```text
mixintake check INTAKE.toml
mixintake build INTAKE.toml --output NEW_DIRECTORY
```

`check` is read-only. `build` creates one new review folder and fails instead
of replacing a prior intake packet.

| Exit code | Meaning |
| ---: | --- |
| `0` | Every required source and deliverable has a declared settled state; no actual receipt/agreement/delivery is verified. |
| `2` | The plan parsed, but a required source is `missing` or a deliverable is `proposed`. |
| `1` | The TOML is invalid, unreadable, or a new intake bundle could not be written. |

## Output bundle

```text
mix-intake/
├── MIX_INTAKE_BRIEF.html
├── MIX_INTAKE_BRIEF.md
├── intake-checklist.csv
└── manifest.json
```

Open `MIX_INTAKE_BRIEF.html` locally when a clean visual review or print layout
is useful. Any browser print/PDF action is initiated by you; Mixintake does not
generate a PDF, open a browser, send a brief, receive source files, or establish
source receipt, agreement, delivery, or approval.

The manifest includes only declared job context, unresolved declaration IDs,
and generated-artifact hashes/byte counts. It deliberately contains no local
paths, source-file bytes/hashes, banking information, client agreement,
recipient data, delivery record, or approval claim.

## TOML shape

Every intake has one `[job]` table plus one or more `[[sources]]` and
`[[deliverables]]` rows:

```toml
[job]
title = "Example mix intake"
client = "Example Client"
project = "Example Project"
service = "mixing" # mixing, mastering, or mix-and-master
requirements_basis = "Client- and engineer-declared intake brief."

[[sources]]
id = "stems"
position = 1
label = "Declared consolidated stems"
required = true
state = "missing" # missing, received, or not-needed
request = "One consolidated stem set from the agreed session start."
notes = "Optional human context."

[[deliverables]]
id = "mix-print"
position = 1
label = "Declared stereo mix print"
format_description = "Artist-declared delivery format."
state = "proposed" # proposed, confirmed, or not-needed
notes = "Optional human context."
```

Positions are contiguous beginning at `1` within each section. IDs are unique
without regard to case. `format_description` is an explanation you declare;
it is not parsed or validated as a technical audio specification. Use a
separate file-level QC workflow on actual files when they are available.

## Development

```sh
python -m pip install -e '.[dev]'
python -m pytest -q
python -m ruff check src tests
python -m ruff format --check src tests
```

Released under the [MIT License](LICENSE).
