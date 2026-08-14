"""Configuration parsing for Mixintake declared mix/mastering intake briefs."""

import tomllib
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Job:
    """Declared client-side context for one mix or mastering intake."""

    title: str
    client: str
    project: str
    service: str
    requirements_basis: str


@dataclass(frozen=True)
class Source:
    """One declared source-material request and human-declared receipt state."""

    id: str
    position: int
    label: str
    required: bool
    state: str
    request: str
    notes: str


@dataclass(frozen=True)
class Deliverable:
    """One declared project output expectation and its human-declared scope state."""

    id: str
    position: int
    label: str
    format_description: str
    state: str
    notes: str


@dataclass(frozen=True)
class IntakePlan:
    """An ordered declared intake plan for one mixing or mastering job."""

    job: Job
    sources: tuple[Source, ...]
    deliverables: tuple[Deliverable, ...]


def required_text(value: object, field: str) -> str:
    """Return nonempty declared text or reject an ambiguous TOML field."""
    if not isinstance(value, str) or not (text := value.strip()):
        raise ValueError(f"{field} must be a nonempty string")
    return text


def optional_text(value: object, field: str) -> str:
    """Return optional declared text while retaining a deliberately blank note field."""
    if not isinstance(value, str):
        raise TypeError(f"{field} must be a string")
    return value.strip()


def positive_position(value: object, field: str) -> int:
    """Return a positive declared ordering number while rejecting bools and fractions."""
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"{field} must be a positive integer")
    return value


def require_unique_contiguous(
    items: tuple[Source, ...] | tuple[Deliverable, ...], kind: str
) -> None:
    """Reject ambiguous IDs and incomplete declared ordering for one checklist kind."""
    if not items:
        raise ValueError(f"intake requires at least one declared {kind}")
    if len({item.id.casefold() for item in items}) != len(items):
        raise ValueError(f"{kind} IDs must be unique without regard to case")
    if [item.position for item in items] != list(range(1, len(items) + 1)):
        raise ValueError(f"{kind} positions must be contiguous and begin at 1")


def load_plan(path: Path) -> IntakePlan:
    """Load an intake declaration without receiving, opening, or inspecting any source files."""
    with Path(path).open("rb") as handle:
        document = tomllib.load(handle)

    job_document = document["job"]
    job = Job(
        title=required_text(job_document["title"], "job title"),
        client=required_text(job_document["client"], "job client"),
        project=required_text(job_document["project"], "job project"),
        service=required_text(job_document["service"], "job service"),
        requirements_basis=required_text(
            job_document["requirements_basis"], "job requirements_basis"
        ),
    )
    if job.service not in {"mixing", "mastering", "mix-and-master"}:
        raise ValueError("job service must be mixing, mastering, or mix-and-master")

    sources = tuple(
        Source(
            id=required_text(item["id"], "source id"),
            position=positive_position(item["position"], "source position"),
            label=required_text(item["label"], "source label"),
            required=item["required"],
            state=required_text(item["state"], "source state"),
            request=required_text(item["request"], "source request"),
            notes=optional_text(item["notes"], "source notes"),
        )
        for item in document["sources"]
    )
    if any(not isinstance(source.required, bool) for source in sources):
        raise TypeError("source required must be a boolean")
    ordered_sources = tuple(sorted(sources, key=lambda source: source.position))
    require_unique_contiguous(ordered_sources, "source")
    if any(source.state not in {"missing", "received", "not-needed"} for source in ordered_sources):
        raise ValueError("source state must be missing, received, or not-needed")

    deliverables = tuple(
        Deliverable(
            id=required_text(item["id"], "deliverable id"),
            position=positive_position(item["position"], "deliverable position"),
            label=required_text(item["label"], "deliverable label"),
            format_description=required_text(
                item["format_description"], "deliverable format_description"
            ),
            state=required_text(item["state"], "deliverable state"),
            notes=optional_text(item["notes"], "deliverable notes"),
        )
        for item in document["deliverables"]
    )
    ordered_deliverables = tuple(sorted(deliverables, key=lambda deliverable: deliverable.position))
    require_unique_contiguous(ordered_deliverables, "deliverable")
    if any(
        deliverable.state not in {"proposed", "confirmed", "not-needed"}
        for deliverable in ordered_deliverables
    ):
        raise ValueError("deliverable state must be proposed, confirmed, or not-needed")
    return IntakePlan(
        job=job,
        sources=ordered_sources,
        deliverables=ordered_deliverables,
    )
