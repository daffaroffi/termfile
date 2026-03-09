"""termfile - a terminal-based file manager for servers.

Zero-dependency Python (stdlib only). Split into:

- ``termfile.core``  - pure filesystem logic (testable without a TTY)
- ``termfile.ops``   - file operations (copy, move, delete, archive, ...)
- ``termfile.utils`` - helpers (search, disk usage, checksums, ...)
- ``termfile.config``- configuration, bookmarks, history
- ``termfile.ui``    - curses interface
"""
from .version import __version__

__all__ = ["__version__"]
