import json
from pathlib import Path

import click

from round_trip_experiment.measure_code_distance import measure_code_distance
from round_trip_experiment.measure_git_diff import measure_git_diff
from round_trip_experiment.measure_paired_lines import measure_paired_lines

DIRECTORY = click.Path(exists=True, file_okay=False, path_type=Path, resolve_path=True)
# The gbnf javascript package is written in TypeScript.
ALIASES = {"javascript": "typescript"}
LANGUAGE = click.option("--language", type=click.Choice(["python", "typescript", "javascript"]), required=True)
A = click.option("--a", type=DIRECTORY, required=True)
B = click.option("--b", type=DIRECTORY, required=True)
EXCLUDE = click.option("--exclude", multiple=True, help="fnmatch pattern against each relative path and its parts")


def report(measure, language: str, a: Path, b: Path, exclude: tuple[str, ...]) -> None:
    try:
        result = measure(language=ALIASES.get(language, language), a=a, b=b, exclude=list(exclude))
    except Exception as e:
        raise click.ClickException(str(e))
    click.echo(json.dumps(result))


@click.group()
def cli() -> None:
    pass


@cli.command()
@LANGUAGE
@A
@B
@EXCLUDE
def levenshtein(language: str, a: Path, b: Path, exclude: tuple[str, ...]) -> None:
    """Token, character and path edit distance between two codebases."""
    report(measure_code_distance, language, a, b, exclude)


@cli.command("git-diff")
@LANGUAGE
@A
@B
@EXCLUDE
def git_diff(language: str, a: Path, b: Path, exclude: tuple[str, ...]) -> None:
    """Normalized git diffstat from the reference `a` to the port `b`."""
    report(measure_git_diff, language, a, b, exclude)


@cli.command("paired-lines")
@LANGUAGE
@A
@B
@EXCLUDE
def paired_lines(language: str, a: Path, b: Path, exclude: tuple[str, ...]) -> None:
    """Normalized lines shared between one-to-one paired files of `a` and `b`."""
    report(measure_paired_lines, language, a, b, exclude)
