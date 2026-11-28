# Releasing

A PyPI file and a Zenodo record cannot be changed after upload. Zenodo mints the DOI as soon as
a GitHub Release is published, before `publish.yml` has built anything, and takes the record
version from the tag name, so everything is checked first.

One-time setup:

1. GitHub: create the repository `paydadosh/ingush-text` with the default branch `main` (the
   Changelog, LICENSE and CITATION links point to `blob/main`). Make the first push while it is
   still private, and check that `.gitignore` is committed and `git ls-files tests/data` prints
   nothing (the parity pairs are private) before making it public.
2. Repository settings: create the environments `pypi` and `testpypi`; on `pypi` add a required
   reviewer, so that a Release published by mistake waits for a confirmation before the upload.
   Make the repository public; check that every `project.urls` link in `pyproject.toml` opens.
3. PyPI and TestPyPI: add a pending trusted publisher (project `ingush-text`, repository
   `paydadosh/ingush-text`, workflow `publish.yml`, environment `pypi` / `testpypi`). The
   TestPyPI dry run checks only the TestPyPI publisher: compare the PyPI one with it by hand.
4. Zenodo: the Zenodo OAuth app needs access to the `paydadosh` organization, otherwise the
   repository is not listed in Zenodo. In GitHub -> Settings -> Applications -> Authorized OAuth
   Apps -> Zenodo, grant (or request) access for `paydadosh`; if the organization restricts
   OAuth apps, an owner approves it in the organization's Settings -> Third-party access. Then
   switch the repository on in Zenodo's GitHub page before the first Release.

Each release:

1. In one commit, set the same real date in `CHANGELOG.md` (`## [X.Y.Z] - YYYY-MM-DD`) and
   `CITATION.cff` (`date-released: "YYYY-MM-DD"`), with the version equal in `pyproject.toml`,
   `src/ingush_text/__init__.py` and `CITATION.cff`. `tests/test_release_metadata.py` checks
   this; with `INGUSH_TEXT_RELEASE=1` (tags, `publish.yml`) it refuses `unreleased`.
2. Run the private parity check locally (`tests/data/` is not in the repository).
3. Run `publish.yml` by hand (workflow_dispatch -> TestPyPI) and install from TestPyPI.
   TestPyPI also refuses a file name it already has: a second dry run of the same version
   fails at the upload with "File already exists" after the tests and the build have passed.
   Check such a rebuild from the `dist` artifact of the run, not from TestPyPI.
4. Push the tag `vX.Y.Z` and wait for CI on the tag to pass. On a tag CI checks that the tag is
   `v` + the version in `pyproject.toml` and that the release metadata are strict (the step
   "Release metadata and tag == version"); `INGUSH_TEXT_TAG=vX.Y.Z INGUSH_TEXT_RELEASE=1 pytest
   tests/test_release_metadata.py` runs the same check locally. If it fails, delete the tag and
   do not publish a Release from it.
5. Publish the GitHub Release from that tag (this mints the DOI), then approve the `pypi`
   environment in the `publish.yml` run.

If `publish.yml` fails after the Release is published (the DOI already exists): fix the cause
(for example the PyPI trusted publisher settings) and use "Re-run failed jobs" on the same run.
Do not delete the Release, publish a new one or move the tag: each new Release mints another
DOI. If the code itself has to change, that is a new version (`X.Y.Z+1`) with its own tag.
Zenodo record metadata can be edited after publication; its files cannot.

Build artifacts made outside `publish.yml` are never uploaded by hand.
