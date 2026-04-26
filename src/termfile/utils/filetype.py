"""File type and MIME detection for display and preview decisions."""
from __future__ import annotations

from pathlib import Path

#: extension (lower, no dot) -> (category, mime, label)
_TABLE: dict[str, tuple[str, str, str]] = {
    "py": ("code", "text/x-python", "Python"),
    "pyc": ("binary", "application/x-python-bytecode", "Python bytecode"),
    "js": ("code", "text/javascript", "JavaScript"),
    "ts": ("code", "text/typescript", "TypeScript"),
    "json": ("data", "application/json", "JSON"),
    "yaml": ("data", "application/x-yaml", "YAML"),
    "yml": ("data", "application/x-yaml", "YAML"),
    "toml": ("data", "application/toml", "TOML"),
    "ini": ("config", "text/plain", "INI"),
    "conf": ("config", "text/plain", "Config"),
    "cfg": ("config", "text/plain", "Config"),
    "md": ("doc", "text/markdown", "Markdown"),
    "txt": ("doc", "text/plain", "Text"),
    "log": ("doc", "text/plain", "Log"),
    "csv": ("data", "text/csv", "CSV"),
    "html": ("doc", "text/html", "HTML"),
    "htm": ("doc", "text/html", "HTML"),
    "css": ("code", "text/css", "CSS"),
    "sh": ("code", "application/x-sh", "Shell script"),
    "bash": ("code", "application/x-sh", "Bash"),
    "zsh": ("code", "application/x-sh", "Zsh"),
    "go": ("code", "text/x-go", "Go"),
    "rs": ("code", "text/x-rust", "Rust"),
    "c": ("code", "text/x-c", "C"),
    "h": ("code", "text/x-c", "C header"),
    "cpp": ("code", "text/x-c++", "C++"),
    "java": ("code", "text/x-java", "Java"),
    "rb": ("code", "text/x-ruby", "Ruby"),
    "php": ("code", "text/x-php", "PHP"),
    "sql": ("code", "text/x-sql", "SQL"),
    "png": ("image", "image/png", "PNG image"),
    "jpg": ("image", "image/jpeg", "JPEG image"),
    "jpeg": ("image", "image/jpeg", "JPEG image"),
    "gif": ("image", "image/gif", "GIF image"),
    "svg": ("image", "image/svg+xml", "SVG image"),
    "webp": ("image", "image/webp", "WebP image"),
    "ico": ("image", "image/x-icon", "Icon"),
    "pdf": ("doc", "application/pdf", "PDF"),
    "zip": ("archive", "application/zip", "ZIP archive"),
    "gz": ("archive", "application/gzip", "Gzip archive"),
    "tar": ("archive", "application/x-tar", "TAR archive"),
    "bz2": ("archive", "application/x-bzip2", "Bzip2 archive"),
    "xz": ("archive", "application/x-xz", "XZ archive"),
    "7z": ("archive", "application/x-7z-compressed", "7z archive"),
    "deb": ("archive", "application/vnd.debian.binary-package", "Debian package"),
    "rpm": ("archive", "application/x-rpm", "RPM package"),
    "mp3": ("audio", "audio/mpeg", "MP3 audio"),
    "wav": ("audio", "audio/wav", "WAV audio"),
    "ogg": ("audio", "audio/ogg", "Ogg audio"),
    "flac": ("audio", "audio/flac", "FLAC audio"),
    "mp4": ("video", "video/mp4", "MP4 video"),
    "mkv": ("video", "video/x-matroska", "Matroska video"),
    "mov": ("video", "video/quicktime", "QuickTime video"),
    "webm": ("video", "video/webm", "WebM video"),
    "exe": ("binary", "application/x-executable", "Executable"),
    "so": ("binary", "application/x-sharedlib", "Shared library"),
    "bin": ("binary", "application/octet-stream", "Binary"),
    "iso": ("disk", "application/x-iso9660-image", "ISO image"),
    "pem": ("key", "application/x-pem-file", "PEM key"),
    "key": ("key", "application/x-pem-file", "Key"),
    "crt": ("key", "application/x-x509-ca-cert", "Certificate"),
    "pub": ("key", "application/octet-stream", "Public key"),
    "service": ("systemd", "text/plain", "Systemd unit"),
    "timer": ("systemd", "text/plain", "Systemd timer"),
    "socket": ("systemd", "text/plain", "Systemd socket"),
    "dockerfile": ("container", "text/plain", "Dockerfile"),
}

_IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "svg", "webp", "ico"}
_TEXT_EXTENSIONS = {
    "py", "js", "ts", "json", "yaml", "yml", "toml", "ini", "conf", "cfg",
    "md", "txt", "log", "csv", "html", "htm", "css", "sh", "bash", "zsh",
    "go", "rs", "c", "h", "cpp", "java", "rb", "php", "sql", "service",
    "timer", "socket", "conf", "env", "gitignore", "dockerfile",
}
_ARCHIVE_EXTENSIONS = {"zip", "gz", "tar", "bz2", "xz", "7z"}


def detect(entry_name: str) -> tuple[str, str, str]:
    """Return (category, mime, label) for a filename."""
    name = Path(entry_name).name
    lower = name.lower()
    if lower == "dockerfile":
        return ("container", "text/plain", "Dockerfile")
    if lower in ("makefile", "gnumakefile"):
        return ("code", "text/x-makefile", "Makefile")
    if "." not in lower:
        return ("text", "application/octet-stream", "Plain")
    ext = lower.rsplit(".", 1)[1]
    return _TABLE.get(ext, ("unknown", "application/octet-stream", ext.upper() + " file"))


def is_text(name: str) -> bool:
    _, mime, _ = detect(name)
    return mime.startswith("text/") or mime in ("application/json", "application/x-yaml")


def is_image(name: str) -> bool:
    ext = Path(name).suffix.lstrip(".").lower()
    return ext in _IMAGE_EXTENSIONS


def is_archive(name: str) -> bool:
    ext = Path(name).suffix.lstrip(".").lower()
    return ext in _ARCHIVE_EXTENSIONS


def previewable(name: str) -> bool:
    """True when the preview panel should attempt to render this file."""
    return is_text(name) or detect(name)[0] in ("code", "config", "doc", "data")
