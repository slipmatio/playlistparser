import logging
import re
from functools import partial
from typing import TYPE_CHECKING

from playlistparser.exceptions import MissingFieldError
from playlistparser.track import Track
from playlistparser.utils import csv_field, decoded_text, required

if TYPE_CHECKING:
    from collections.abc import Iterable, Iterator
    from typing import BinaryIO

    from playlistparser import FieldName

logger = logging.getLogger(__name__)

TITLE_COL = "Title"
ARTIST_COL = "Artist"
ALBUM_COL = "Album"
YEAR_COL = "Year"
BPM_COL = "BPM"
LENGTH_COL = "Length"
FILE_COL = "File name"
HISTORY_PATH_MARKER = "#history#"
# Engine DJ writes a quote inside a quoted field as it is, such as the inch mark of `"R To The A 7"",`. A quote ends the
# field only if the start of another field, or the end of the row, comes after it.
FIELD = re.compile(
    r'(?:"(?P<quoted>.*?)"(?=,(?:"|[^",\s]*(?:,|\Z))|\Z)|(?P<plain>[^,]*))(?:,|\Z)',
    re.DOTALL,
)
ROW_NUMBER = re.compile(r"\d+,")


def split_row(line: str) -> list[str]:
    """Return the fields. One that still starts with a quote has no end in *line*."""
    row: list[str] = []
    position = 0
    while position < len(line):
        field = FIELD.match(line, position)
        if field is None:
            break
        quoted = field["quoted"]
        row.append(field["plain"] if quoted is None else quoted.replace('""', '"'))
        position = field.end()
    return row


def iter_rows(lines: Iterable[str]) -> Iterator[list[str]]:
    """Join the lines of a row, because a quoted field can contain line breaks.

    The row number stops a broken row from taking in the next rows.
    """
    unfinished = ""
    for line in lines:
        if unfinished != "" and ROW_NUMBER.match(line) is not None:
            yield split_row(unfinished)
            unfinished = ""
        row = split_row((unfinished + line).rstrip("\r\n"))
        if any(field.startswith('"') and field.count('"') == 1 for field in row):
            unfinished += line
        else:
            yield row
            unfinished = ""
    if unfinished != "":
        yield split_row(unfinished)


def resolve_history_metadata(
    *,
    title: str,
    artist: str,
    track_path: str,
) -> tuple[str, str]:
    """Recover metadata embedded in titles by Engine DJ history exports.

    Returns an empty artist when none could be recovered, so the caller can
    tell a genuinely missing artist from a defaulted one.
    """
    if artist:
        return artist, title

    if HISTORY_PATH_MARKER in track_path:
        history_artist, separator, history_title = title.partition(" - ")
        if separator and history_artist.strip() and history_title.strip():
            return history_artist.strip(), history_title.strip()

    return "", title


def iter_tracks(
    file: BinaryIO,
    *,
    require: frozenset[FieldName] = frozenset(),
    default_artist: str = "Unknown Artist",
) -> Iterator[Track]:
    """Engine DJ supports: title, artist, album, year, duration, bpm, file_path.

    Yields one :class:`~playlistparser.track.Track` per playlist row.
    """
    with decoded_text(file, encoding="utf-8") as text:
        rows = iter_rows(text)
        raw_header = next(rows, None)
        if raw_header is None:
            return

        headers = [header.strip() for header in raw_header]
        columns: dict[str, int] = {name: position for position, name in enumerate(headers)}

        for lineno, row in enumerate(rows, start=2):
            try:
                title = required(csv_field(row, columns, TITLE_COL), "title", require, line=lineno) or "Unknown"

                track_path = csv_field(row, columns, FILE_COL)
                artist, title = resolve_history_metadata(
                    title=title,
                    artist=csv_field(row, columns, ARTIST_COL),
                    track_path=track_path,
                )
                field = partial(required, require=require, line=lineno, track_title=title)

                artist = field(artist, "artist") or default_artist
                album = field(csv_field(row, columns, ALBUM_COL), "album")
                year = field(csv_field(row, columns, YEAR_COL), "year")
                field(track_path, "file_path")

                raw_bpm = field(csv_field(row, columns, BPM_COL), "bpm")
                try:
                    bpm = float(raw_bpm) if raw_bpm else 0.0
                except ValueError:
                    bpm = 0.0

                raw_duration = field(csv_field(row, columns, LENGTH_COL), "duration")
                try:
                    playtime = int(raw_duration) if raw_duration else 0
                except ValueError:
                    playtime = 0

                yield Track(
                    title=title,
                    artist=artist,
                    album=album,
                    year=year,
                    duration=playtime,
                    bpm=bpm,
                    file_path=track_path,
                )
            except MissingFieldError:
                raise
            except (IndexError, ValueError, TypeError) as exc:
                logger.debug("Skipping line %d: %s", lineno, exc)
