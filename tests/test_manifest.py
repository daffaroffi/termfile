"""Tests for checksum manifest creation and verification."""
from termfile.utils.manifest import (
    create_manifest,
    verify_file,
    verify_manifest,
)


def test_create_and_verify_roundtrip(tmp_path):
    (tmp_path / "a.txt").write_text("alpha")
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "b.txt").write_text("beta")
    manifest = create_manifest(tmp_path)
    assert manifest.name == "MANIFEST.sha256"
    lines = manifest.read_text().strip().splitlines()
    assert len(lines) == 2
    assert "  a.txt" in lines[0]
    assert "  sub/b.txt" in lines[1]
    result = verify_manifest(tmp_path)
    assert result.valid
    assert result.checked == 2
    assert result.ok == 2


def test_verify_detects_tampering(tmp_path):
    (tmp_path / "a.txt").write_text("original")
    create_manifest(tmp_path)
    (tmp_path / "a.txt").write_text("tampered!")
    result = verify_manifest(tmp_path)
    assert not result.valid
    assert result.mismatched == ["a.txt"]


def test_verify_detects_missing_file(tmp_path):
    (tmp_path / "a.txt").write_text("x")
    create_manifest(tmp_path)
    (tmp_path / "a.txt").unlink()
    result = verify_manifest(tmp_path)
    assert not result.valid
    assert result.missing == ["a.txt"]


def test_verify_skips_hidden_files_by_default(tmp_path):
    (tmp_path / "a.txt").write_text("x")
    (tmp_path / ".secret").write_text("y")
    manifest = create_manifest(tmp_path)
    assert ".secret" not in manifest.read_text()


def test_verify_missing_manifest_raises(tmp_path):
    from termfile.core.errors import TermfileError

    try:
        verify_manifest(tmp_path)
        raise AssertionError("expected TermfileError")
    except TermfileError:
        pass


def test_verify_file_against_digest(tmp_path):
    target = tmp_path / "f.txt"
    target.write_text("hello")
    import hashlib

    digest = hashlib.sha256(b"hello").hexdigest()
    assert verify_file(digest, target)
    assert not verify_file("0" * 64, target)
