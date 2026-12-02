# py_http_header_fold

Normalize HTTP headers that use obs-fold continuation lines into single-line
header key-value pairs.

```python
from py_http_header_fold import fold_headers

raw = [
    "Content-Type: text/plain",
    "X-Long: first part",
    "\tsecond part",
    "Set-Cookie: a=1",
    "Set-Cookie: b=2",
]

for header in fold_headers(raw):
    print(header.name, "=", header.value)
```

Output:

```
Content-Type = text/plain
X-Long = first part second part
Set-Cookie = a=1
Set-Cookie = b=2
```

## Why this exists

HTTP/1.1 still allows a header field to be split across physical lines with
obs-fold: a CRLF immediately followed by one or more spaces or tabs. Proxies,
log scrapers, and test fixtures run into these lines and need them flattened
before the header can be compared, stored, or re-emitted. The standard library
has parsers for whole messages, but nothing small that takes a list of already
split lines and returns normalized pairs.

The trade-off: continuation lines are joined with exactly one space and any
leading whitespace on the continuation is discarded. That is the canonical
form recommended by RFC 7230 and it is what almost every server does. The
library does not try to preserve the original folding, because the caller
asked for a normalized pair. It also does not combine repeated field names;
that is application-specific and would silently change semantics.

## API

The package exports three names.

### `fold_headers(lines)`

Takes an iterable of strings, one physical header line per item, without the
trailing CRLF or LF. Returns a `list` of `FoldedHeader`. A blank line ends the
header block; anything after it is ignored. Repeated field names are returned
as separate entries.

Raises `HeaderFoldError` (a subclass of `ValueError`) when a non-continuation
line has no colon, when the name before the colon is empty, or when the input
starts with a continuation line that has no header to continue.

### `FoldedHeader`

A frozen dataclass with `name` and `value` attributes and an `as_tuple()`
method returning `(name, value)`.

### `HeaderFoldError`

Raised for malformed input. Subclasses `ValueError` so callers that catch
`ValueError` still work.

## The awkward edge

A continuation line at the very start of the input has nothing to continue.
We raise `HeaderFoldError` instead of silently dropping it, because a leading
continuation almost always means the caller split the message incorrectly and
dropping the line would hide the bug.
