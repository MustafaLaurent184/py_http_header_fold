"""Core logic for unfolding HTTP headers.

RFC 7230 section 3.2.4 permits a header field to be split across multiple
lines using obs-fold: a CRLF followed by one or more SP or HTAB characters.
This module exposes a single function, :func:`fold_headers`, that turns a
list of raw header lines into a list of :class:`FoldedHeader` objects with
all obs-fold continuations joined into single-line values.

The decision we made: continuation lines are joined with a single space
character, and any leading whitespace on the continuation line is removed.
This matches the canonicalization described in RFC 7230 and is what most
HTTP servers do when they accept obs-fold. We do not attempt to preserve the
original folding because the point of the library is to produce normalized
key-value pairs.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, List, Tuple


class HeaderFoldError(ValueError):
    """Raised when the input cannot be interpreted as HTTP header lines."""


@dataclass(frozen=True)
class FoldedHeader:
    """A single HTTP header after obs-fold continuation lines have been joined.

    Attributes:
        name: The header field name, case preserved as given.
        value: The unfolded header value. Leading and trailing whitespace
            around the value is stripped, and internal obs-fold runs are
            replaced by a single space.
    """

    name: str
    value: str

    def as_tuple(self) -> Tuple[str, str]:
        """Return ``(name, value)`` for callers that prefer plain tuples."""
        return (self.name, self.value)


def _is_continuation(line: str) -> bool:
    """Return True if *line* starts with SP or HTAB (obs-fold continuation)."""
    return bool(line) and line[0] in " \t"


def _split_name_value(line: str) -> Tuple[str, str]:
    """Split a non-continuation header line at the first colon.

    The colon is required. The value is stripped of surrounding whitespace,
    but the name is returned exactly as it appeared before the colon. An
    empty name is rejected because a header without a name is malformed.
    """
    if ":" not in line:
        raise HeaderFoldError(f"header line missing colon: {line!r}")
    name, _, value = line.partition(":")
    if not name:
        raise HeaderFoldError(f"header line has empty name: {line!r}")
    return name, value.strip()


def fold_headers(lines: Iterable[str]) -> List[FoldedHeader]:
    """Normalize HTTP header lines with obs-fold continuations.

    Args:
        lines: An iterable of strings. Each string is one physical line as it
            appeared in the message, without the trailing CRLF or LF. Blank
            lines are treated as the end of the header block and are dropped;
            anything after a blank line is ignored, matching the way HTTP
            parsers separate headers from a body.

    Returns:
        A list of :class:`FoldedHeader` in the order the fields first appeared.
        Repeated field names are kept as separate entries, because HTTP allows
        a field to appear multiple times and combining them is application
        logic, not unfolding.

    Raises:
        HeaderFoldError: If a non-continuation line lacks a colon, has an empty
            name, or if the input begins with a continuation line (there is no
            field to continue).
    """
    result: List[FoldedHeader] = []
    current_name: str | None = None
    current_parts: List[str] = []

    def flush() -> None:
        nonlocal current_name, current_parts
        if current_name is None:
            return
        value = " ".join(part for part in current_parts if part != "")
        result.append(FoldedHeader(current_name, value.strip()))
        current_name = None
        current_parts = []

    for raw in lines:
        line = raw.rstrip("\r\n")
        if line == "":
            flush()
            break
        if _is_continuation(line):
            if current_name is None:
                raise HeaderFoldError(
                    f"continuation line without a preceding header: {line!r}"
                )
            current_parts.append(line.strip(" \t"))
            continue
        flush()
        name, value = _split_name_value(line)
        current_name = name
        current_parts = [value]

    flush()
    return result
