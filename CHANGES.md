# Changelog

## 4.4.2 (TBA)

- Fix: Engine DJ writes quotes inside a field without escaping them. A title such as `Y.M.C.A. (12" Version)` is
  now read as it is, and a quote at the end of a field no longer moves the values of that row.

## 4.4.1 (2026-09-10)

- Fix: a file whose bytes do not decode as its detected format now raises `UnknownFormatError`
  instead of `UnicodeDecodeError`. A plain text track list named `.txt` was treated as a Rekordbox
  export and crashed on the missing UTF-16 byte order mark.

## 4.4.0 (2026-08-06)

- Fix: Traktor playlists are now yielded in playlist order. Playlists without a `PLAYLIST` node
  still fall back to collection order.
- Fix: `require=["artist"]` now raises `MissingFieldError` in every parser.
- Fix: a malformed `.nml` now raises `MalformedPlaylistError`.
- Fix: Traktor progress totals count playlist entries rather than collection entries, so
  `on_progress` no longer reports a total far larger than the number of tracks yielded.
- Fix: an empty Traktor `PLAYLIST` node now yields no tracks instead of falling back to the whole
  `COLLECTION`.
- Fix: `require=[...]` is applied to the tracks a Traktor playlist actually selects; an unreferenced
  library track missing a required field no longer aborts the parse.

## 4.3.0 (2026-08-01)

- Feat: add a `playlistparser` command line entry point — `uvx playlistparser parse FILE` prints a
  numbered `artist - title` list and a summary. Adding `--json` outputs every parsed field of every
  track plus a `summary` key.
- Fix: parse artist and title metadata properly from Engine DJ history exports with cloud entries.
- Fix: `__version__` had drifted behind the packaged version.

## 4.2.0 (2026-07-29)

- Feat: add optional parsing progress callbacks with track and byte counts.
- Feat: report exact source track totals from Traktor headers and delimited-file pre-passes.
- Refactor: open playlist files once per streaming pass and pass file objects to format parsers.

## 4.1.0 (2026-07-26)

- Feat: add normalized album, musical key, and vendor identity fields.
- Feat: expose Traktor locations and audio identities.
- Fix: preserve decimal BPM values and round them once to one decimal place.

## 4.0.0 (2026-05-26)

Performance upgrades, better typing, better error handling and general dx.

- Breaking: removed `parse()`, `get_tracks()`, `verbose=`, and the five individual `require_*`
  booleans from v3. Use `require=[...]` on `PlaylistParser` instead.
- Breaking: all parsers are now streaming generators; the v3 `parser()` wrappers are removed.
- Feat: single `PlaylistParser` class as the only public entry point. Streaming via `for track in
PlaylistParser(path)` is the default; `.to_list()` is the explicit eager escape hatch.
- Feat: `PlaylistParser.playlist_type` property — detects format eagerly for `.nml`/`.txt`, lazily
  (CSV sniff) for `.csv`; bypassed entirely when `as_type=` is supplied.
- Feat: `PlaylistParser.track_count` and `PlaylistParser.total_duration` aggregate properties; both
  materialise once and reuse a private cache on subsequent reads.
- Feat: `FieldName` type alias and full exception hierarchy (`PlaylistParserError`,
  `UnknownFormatError`, `MalformedPlaylistError`, `MissingFieldError`) exported from package root.
- Fix: all `require=` fields now correctly raise `MissingFieldError` across all parsers.
- Fix: Traktor yields `duration=0` when `PLAYTIME` is absent instead of crashing.
- Perf: Rekordbox streams via `io.TextIOWrapper`; Traktor uses `lxml.etree.iterparse`; CSV parsers
  use `csv.reader` with a header-index map.
- Breaking: requires Python 3.14+.
- Refactor: `Track` is now a frozen, slotted dataclass with equality, hash, and repr.
- Refactor: explicit `encoding=` on every `open()` call; `logging` replaces `print()`.

### Migrating from v3 to v4

```python
# --- v3 ---
pl = PlaylistParser(
    "set.nml",
    require_title=True,
    require_duration=False,
    verbose=True,
)
pl.parse()
tracks = pl.get_tracks()

# --- v4 ---
pl = PlaylistParser("set.nml", require=["title"])
tracks = pl.to_list()  # or just: list(pl)
for track in pl:  # streaming, no materialisation
    print(track)
```

| v3                                              | v4                                                            |
| ----------------------------------------------- | ------------------------------------------------------------- |
| `PlaylistParser(path, require_title=True, ...)` | `PlaylistParser(path, require=["title", ...])`                |
| `PlaylistParser(path, require_fp=True)`         | `PlaylistParser(path, require=["file_path"])`                 |
| `pl.parse()` then `pl.get_tracks()`             | `pl.to_list()` or `for track in pl:`                          |
| `pl.verbose = True`                             | _(removed — library uses `logging` now)_                      |
| `Track(..., year="2024-01")`                    | `Track(..., year="2024")` — still accepts `str` or `int`      |
| `track.as_dict(no_meta=True)`                   | `track.as_dict(no_meta=True)` — `no_meta` is now keyword-only |
| `except Exception` on bad format                | `except UnknownFormatError`                                   |
| `except Exception` on missing field             | `except MissingFieldError`                                    |
| _(no base class)_                               | `except PlaylistParserError` catches all library exceptions   |
| _(no exception)_                                | `MalformedPlaylistError` on corrupt/unreadable playlist files |

**Other changes:**

- `Track` is now frozen (immutable) and hashable.
- `PlaylistParser.playlist_type`, `.track_count`, `.total_duration` are available as properties.
- `PlaylistParser(path, as_type=PlaylistType.SERATO)` skips format detection.
- Requires Python 3.14+.

## 3.0.0-beta.11 (2026-05-21)

- docs: document installing
- refactor: use uv build backend
- ci: added Renovate config
- tooling: added `ty`
- chore: bump dev deps

## 3.0.0-beta.10 (2024-11-19)

- Fix: keep quiet when `verbose=False`.
- Refactor: use `uv` for packaging.

## 3.0.0-beta.9 (2022-04-04)

- Refactor: use IntEnum instead of Enum for playlist_type.

## 3.0.0-beta.8 (2022-04-04)

- Feat: implemented playlist_type as importable Enum class. (In #10)
- Fix: added typings to PlaylistParser arguments.

## 3.0.0-beta.7 (2022-03-29)

- Feat: added default artist name. (Fixes #8, in #9)
- Feat: added ability to require title, duration, year, bpm, and file_path (In #6 and #7)

## 3.0.0-beta.6 (2022-03-25)

- Feat: added ability to parse file paths from Rekordbox and Engine playlists. (In #5)

## 3.0.0-beta.5 (2022-03-22)

- Fix: clean track title and artist. (In #4)

## 3.0.0-beta.4 (2022-03-22)

- Feat: added support for VirtualDJ.

## 3.0.0-beta.3 (2022-03-16)

- Fixed: added normalization to Track artist and title. (Fixes #2)

## 3.0.0-beta.2 (2022-03-16)

- Fixed: added missing files to the distribution.

## 3.0.0-beta.1 (2022-03-15)

- Initial version, fully rewritten for the second time since the original from 2013.
