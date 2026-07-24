"""Command-line interface."""

from __future__ import annotations

from datetime import date, datetime, time, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import typer
from pydantic import ValidationError
from rich.console import Console
from rich.table import Table

from call_recording_retriever.application.retrieve_recordings import RetrieveRecordings
from call_recording_retriever.application.verify_manifest import verify_manifest
from call_recording_retriever.domain.models import Direction, SearchWindow
from call_recording_retriever.domain.phone import normalize_phone
from call_recording_retriever.infrastructure.config import Settings
from call_recording_retriever.infrastructure.filesystem_repository import FilesystemRunRepository
from call_recording_retriever.infrastructure.ringcentral_gateway import RingCentralGateway

app = typer.Typer(no_args_is_help=True, help="Retrieve and audit RingCentral call recordings.")
console = Console()


@app.command()
def retrieve(
    direction: Direction = typer.Option(..., case_sensitive=False),
    phone: str = typer.Option(..., help="Caller for inbound calls; callee for outbound calls."),
    call_date: date = typer.Option(..., "--date", formats=["%Y-%m-%d"]),
    approximate_time: str | None = typer.Option(None, "--time", help="Local time as HH:MM."),
    window: int = typer.Option(45, min=1, help="Minutes before and after --time."),
    timezone: str = typer.Option("America/Chicago", help="IANA timezone name."),
    output_dir: Path | None = typer.Option(None),
    dry_run: bool = typer.Option(False, help="Inspect metadata without downloading audio."),
    skip_duplicates: bool = typer.Option(False, help="Do not write duplicate audio content."),
) -> None:
    """Locate a call session and retrieve all recording segments."""
    try:
        settings = Settings()
        zone = ZoneInfo(timezone)
    except ValidationError as exc:
        console.print(f"[red]Configuration error:[/red] {exc}")
        raise typer.Exit(2) from exc
    except ZoneInfoNotFoundError as exc:
        console.print(f"[red]Unknown timezone:[/red] {timezone}")
        raise typer.Exit(2) from exc

    normalized = normalize_phone(phone)
    if not normalized:
        raise typer.BadParameter("Phone must contain digits.", param_hint="--phone")

    start, end = _build_window(call_date, approximate_time, window, zone)
    search = SearchWindow(direction=direction, phone=normalized, start=start, end=end)
    gateway = RingCentralGateway(
        client_id=settings.rc_client_id,
        client_secret=settings.rc_client_secret,
        jwt=settings.rc_jwt,
        server_url=settings.rc_server_url,
        max_retries=settings.max_retries,
        retry_base_seconds=settings.retry_base_seconds,
    )
    repository = FilesystemRunRepository(output_dir or settings.output_dir)
    use_case = RetrieveRecordings(gateway, repository)

    try:
        result = use_case.execute(search, download=not dry_run, skip_duplicates=skip_duplicates)
    except LookupError as exc:
        console.print(f"[yellow]{exc}[/yellow]")
        raise typer.Exit(1) from exc

    table = Table(title="Retrieval summary")
    table.add_column("Metric")
    table.add_column("Value")
    table.add_row("Correlated records", str(result.matching_records))
    table.add_row("Recording objects", str(len(result.artifacts)))
    table.add_row("Run directory", str(result.run_dir))
    table.add_row("Manifest", str(result.manifest_file))
    console.print(table)


@app.command("config-check")
def config_check() -> None:
    """Validate required environment configuration."""
    try:
        settings = Settings()
    except ValidationError as exc:
        console.print(f"[red]Configuration is invalid.[/red]\n{exc}")
        raise typer.Exit(2) from exc
    console.print(f"[green]Configuration is valid.[/green] Server: {settings.rc_server_url}")


@app.command()
def verify(manifest: Path = typer.Argument(..., exists=True, dir_okay=False)) -> None:
    """Verify downloaded files against SHA-256 values in a manifest."""
    results = verify_manifest(manifest)
    failures = [item for item in results if not item.valid]
    for item in results:
        marker = "[green]PASS[/green]" if item.valid else "[red]FAIL[/red]"
        console.print(f"{marker} {item.file}: {item.message}")
    if failures:
        raise typer.Exit(1)


def _build_window(
    call_date: date,
    approximate_time: str | None,
    window_minutes: int,
    zone: ZoneInfo,
) -> tuple[datetime, datetime]:
    if approximate_time:
        parsed_time = time.fromisoformat(approximate_time)
        center = datetime.combine(call_date, parsed_time, tzinfo=zone)
        delta = timedelta(minutes=window_minutes)
        return center - delta, center + delta
    start = datetime.combine(call_date, time.min, tzinfo=zone)
    return start, start + timedelta(days=1)
