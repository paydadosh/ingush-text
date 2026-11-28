"""Version and release date agree across pyproject.toml, __version__, CITATION.cff, CHANGELOG.

With ``INGUSH_TEXT_RELEASE=1`` (set by CI on ``v*`` tags and by publish.yml) the
CHANGELOG heading of the current version must carry a real date, equal to
``date-released`` in CITATION.cff: both files go into the sdist and the Zenodo
record and cannot be changed after the release.

On a tag (GitHub Actions: ``GITHUB_REF_TYPE=tag``, or ``INGUSH_TEXT_TAG`` set by
hand) the tag must be ``v`` + the version in pyproject.toml. CI runs this on the
push of the tag, before the GitHub Release exists: Zenodo mints the DOI from the
tag name as soon as the Release is published, so a wrong tag must fail here.
"""
import os
import re
import tomllib
from pathlib import Path

import pytest

import ingush_text

ROOT = Path(__file__).resolve().parents[1]
STRICT = os.environ.get("INGUSH_TEXT_RELEASE") == "1"


def _needs(*names):
    missing = [n for n in names if not (ROOT / n).exists()]
    if missing:
        pytest.skip(f"not in this tree: {missing}")


def _cff_field(name):
    text = (ROOT / "CITATION.cff").read_text(encoding="utf-8")
    m = re.search(rf'^{name}:\s*"?([^"\n]+?)"?\s*$', text, re.M)
    return m.group(1) if m else None


def _changelog_heading(version):
    text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    m = re.search(rf"^## \[{re.escape(version)}\] - (.+?)\s*$", text, re.M)
    return m.group(1) if m else None


def test_versions_agree():
    _needs("pyproject.toml", "CITATION.cff")
    with (ROOT / "pyproject.toml").open("rb") as fh:
        version = tomllib.load(fh)["project"]["version"]
    assert ingush_text.__version__ == version
    assert _cff_field("version") == version


def _release_tag():
    tag = os.environ.get("INGUSH_TEXT_TAG", "").strip()
    if tag:
        return tag
    ref = os.environ.get("GITHUB_REF", "")
    if os.environ.get("GITHUB_REF_TYPE") == "tag" or ref.startswith("refs/tags/"):
        return os.environ.get("GITHUB_REF_NAME") or ref.removeprefix("refs/tags/")
    return None


def _project_version():
    if (ROOT / "pyproject.toml").exists():
        with (ROOT / "pyproject.toml").open("rb") as fh:
            return tomllib.load(fh)["project"]["version"]
    return ingush_text.__version__


def test_tag_matches_version():
    tag = _release_tag()
    if tag is None:
        assert os.environ.get("GITHUB_EVENT_NAME") != "release", "release event without a tag"
        pytest.skip("not a tag build")
    version = _project_version()
    assert tag == f"v{version}", f"tag {tag!r} does not match the package version {version!r}"
    assert ingush_text.__version__ == version


def test_tag_check_reads_github_env(monkeypatch):
    for name in ("INGUSH_TEXT_TAG", "GITHUB_REF", "GITHUB_REF_TYPE", "GITHUB_REF_NAME"):
        monkeypatch.delenv(name, raising=False)
    assert _release_tag() is None
    monkeypatch.setenv("GITHUB_REF", "refs/heads/main")
    monkeypatch.setenv("GITHUB_REF_TYPE", "branch")
    monkeypatch.setenv("GITHUB_REF_NAME", "main")
    assert _release_tag() is None
    monkeypatch.setenv("GITHUB_REF", "refs/tags/v9.9.9")
    monkeypatch.setenv("GITHUB_REF_TYPE", "tag")
    monkeypatch.setenv("GITHUB_REF_NAME", "v9.9.9")
    assert _release_tag() == "v9.9.9"
    monkeypatch.delenv("GITHUB_REF_TYPE")
    monkeypatch.delenv("GITHUB_REF_NAME")
    assert _release_tag() == "v9.9.9"
    monkeypatch.setenv("INGUSH_TEXT_TAG", "v1.2.3")
    assert _release_tag() == "v1.2.3"


def test_release_date_agrees():
    _needs("CITATION.cff", "CHANGELOG.md")
    version = ingush_text.__version__
    heading = _changelog_heading(version)
    assert heading is not None, f"CHANGELOG.md has no '## [{version}] - ...' heading"
    cff_date = _cff_field("date-released")
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", heading):
        assert cff_date == heading, "CITATION.cff date-released must equal the CHANGELOG date"
    else:
        assert heading == "unreleased", heading
        assert cff_date is None, "CITATION.cff has date-released while CHANGELOG says unreleased"
        assert not STRICT, "release build: put the real release date in CHANGELOG.md and CITATION.cff"
