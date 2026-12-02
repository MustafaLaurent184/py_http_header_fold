"""py_http_header_fold: normalize HTTP headers with obs-fold continuation lines."""

from .core import fold_headers, FoldedHeader, HeaderFoldError

__all__ = ["fold_headers", "FoldedHeader", "HeaderFoldError"]
