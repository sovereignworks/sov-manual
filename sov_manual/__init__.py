"""sov-manual: Galaxy-style user's guides from a pinned repository."""

try:
    from importlib.metadata import PackageNotFoundError, version as _pkg_version

    __version__ = _pkg_version("sov-manual")
except Exception:
    __version__ = "0+unknown"
