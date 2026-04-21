#!/usr/bin/env python3
"""
rename_to_snake.py
Recursively renames files and folders to snake_case.

Rules:
  - All lowercase
  - Spaces and dashes replaced with underscores
  - Hidden files/folders (starting with .) skipped by default

Install dependencies:
    pip install typer rich

Usage:
    python rename_to_snake.py PATH
    python rename_to_snake.py PATH --dry-run
    python rename_to_snake.py PATH --include-hidden
    python rename_to_snake.py --help
"""

import os
import re
from pathlib import Path
from typing import Annotated

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich import box

app = typer.Typer(
    name="rename-to-snake",
    help="Recursively rename files and folders to [bold cyan]snake_case[/bold cyan].",
    rich_markup_mode="rich",
    add_completion=False,
)

console = Console()


# ─────────────────────────────────────────────
# Core logic
# ─────────────────────────────────────────────


def to_snake_case(name: str) -> str:
    """Convert a name to snake_case: lowercase, spaces/dashes → underscores."""
    name = name.lower()
    name = re.sub(r"[\s\-]+", "_", name)
    name = re.sub(r"_+", "_", name)
    name = name.strip("_")
    return name


def needs_rename(name: str) -> bool:
    return name != to_snake_case(name)


def is_hidden(name: str) -> bool:
    return name.startswith(".")


def compute_new_name(old_name: str, is_file: bool) -> str:
    if is_file:
        stem, ext = os.path.splitext(old_name)
        return to_snake_case(stem) + ext.lower()
    return to_snake_case(old_name)


# ─────────────────────────────────────────────
# Walk & collect
# ─────────────────────────────────────────────


def walk(
    root: Path,
    include_hidden: bool,
) -> list[tuple[Path, str, str, bool]]:
    """
    Walk bottom-up and collect items that need renaming.
    Returns list of (old_path, old_name, new_name, is_file).
    """
    items: list[tuple[Path, str, str, bool]] = []

    for dirpath, dirnames, filenames in os.walk(root, topdown=False):
        current = Path(dirpath)

        if not include_hidden:
            if is_hidden(dirpath.replace(f"{str(root)}/", "")):
                continue

        if not include_hidden:
            dirnames[:] = [d for d in dirnames if not is_hidden(d)]

        # Files
        for fname in filenames:
            if not include_hidden and is_hidden(fname):
                continue
            new_name = compute_new_name(fname, is_file=True)
            if new_name != fname:
                items.append((current / fname, fname, new_name, True))

        # The directory itself (never rename root)
        if current.resolve() == root.resolve():
            continue

        dname = current.name
        if not include_hidden and is_hidden(dname):
            continue
        new_dname = compute_new_name(dname, is_file=False)
        if new_dname != dname:
            items.append((current, dname, new_dname, False))

    return items


# ─────────────────────────────────────────────
# Rich output helpers
# ─────────────────────────────────────────────


def build_table(
    items: list[tuple[Path, str, str, bool]],
    dry_run: bool,
) -> Table:
    mode_label = "[yellow]DRY RUN[/yellow]" if dry_run else "[green]RENAMED[/green]"

    table = Table(
        box=box.ROUNDED,
        show_header=True,
        header_style="bold magenta",
        border_style="bright_black",
        expand=True,
        title=f"  {mode_label}  ",
        title_style="bold",
    )
    table.add_column("Type", style="cyan", width=8, justify="center")
    table.add_column("Before", style="red")
    table.add_column("", width=3, justify="center")
    table.add_column("After", style="green")

    folders = [(p, o, n) for p, o, n, f in items if not f]
    files = [(p, o, n) for p, o, n, f in items if f]

    for old_path, old_name, new_name in folders:
        table.add_row("📁 dir", old_name, "→", new_name)

    if folders and files:
        table.add_section()

    for old_path, old_name, new_name in files:
        table.add_row("📄 file", old_name, "→", new_name)

    return table


def print_summary(renamed: int, skipped: int, dry_run: bool) -> None:
    color = "yellow" if dry_run else "green"
    verb = "Would rename" if dry_run else "Renamed"
    text = (
        f"[{color}]{verb}:[/{color}] [bold]{renamed}[/bold] item(s)   "
        f"[bright_black]Skipped (collision):[/bright_black] [bold]{skipped}[/bold]"
    )
    console.print(Panel(text, border_style=color, padding=(0, 2)))


# ─────────────────────────────────────────────
# CLI
# ─────────────────────────────────────────────


@app.command()
def main(
    path: Annotated[
        Path,
        typer.Argument(
            help="Root directory to process.",
            show_default=False,
        ),
    ],
    dry_run: Annotated[
        bool,
        typer.Option(
            "--dry-run",
            "-n",
            help="Preview changes [bold]without[/bold] renaming anything.",
            rich_help_panel="Options",
        ),
    ] = False,
    include_hidden: Annotated[
        bool,
        typer.Option(
            "--include-hidden",
            "-H",
            help="Also process hidden files/folders (names starting with [cyan].[/cyan]).",
            rich_help_panel="Options",
        ),
    ] = False,
):
    """
    Recursively rename files and folders inside [bold cyan]PATH[/bold cyan] to [bold]snake_case[/bold].

    \b
    Rules applied:
      • All characters lowercased
      • Spaces and dashes ( - ) replaced with underscores ( _ )
      • Consecutive underscores collapsed into one
      • Hidden entries (dot-files/folders) skipped by default

    \b
    Examples:
      rename_to_snake.py ./my_project
      rename_to_snake.py ./my_project --dry-run
      rename_to_snake.py ./my_project --include-hidden
    """
    root = path.resolve()

    if not root.is_dir():
        console.print(f"[bold red]Error:[/bold red] '{root}' is not a valid directory.")
        raise typer.Exit(code=1)

    console.print()
    console.print(
        Panel(
            f"[bold]Path:[/bold]   [cyan]{root}[/cyan]\n"
            f"[bold]Mode:[/bold]   {'[yellow]Dry Run[/yellow] — no changes will be made' if dry_run else '[green]Live[/green] — files will be renamed'}\n"
            f"[bold]Hidden:[/bold] {'[dim]included[/dim]' if include_hidden else '[dim]skipped[/dim]'}",
            title="[bold magenta]🐍  rename-to-snake[/bold magenta]",
            border_style="magenta",
            padding=(0, 2),
        )
    )
    console.print()

    items = walk(root, include_hidden=include_hidden)

    if not items:
        console.print(
            "[bold green]✔  Everything is already snake_case. Nothing to rename.[/bold green]"
        )
        console.print()
        return

    console.print(build_table(items, dry_run=dry_run))
    console.print()

    if dry_run:
        print_summary(renamed=len(items), skipped=0, dry_run=True)
        console.print()
        return

    # Actually rename
    renamed = 0
    skipped = 0

    for old_path, old_name, new_name, _ in items:
        new_path = old_path.parent / new_name
        if new_path.exists():
            console.print(
                f"  [yellow]⚠  Skipping[/yellow] [red]{old_name}[/red] "
                f"→ [green]{new_name}[/green]  [bright_black](already exists)[/bright_black]"
            )
            skipped += 1
            continue
        old_path.rename(new_path)
        renamed += 1

    console.print()
    print_summary(renamed=renamed, skipped=skipped, dry_run=False)
    console.print()


if __name__ == "__main__":
    app()
