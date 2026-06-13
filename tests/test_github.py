import pytest

from app.services.github import parse_pr_url


def test_parse_valid_github_pr_url():
    parsed = parse_pr_url("https://github.com/python/cpython/pull/12345")
    assert parsed.owner == "python"
    assert parsed.repo == "cpython"
    assert parsed.number == 12345
    assert parsed.diff_url == "https://github.com/python/cpython/pull/12345.diff"


def test_parse_valid_pr_url_with_trailing_slash():
    parsed = parse_pr_url("https://github.com/owner/repo-name/pull/1/")
    assert parsed.owner == "owner"
    assert parsed.repo == "repo-name"
    assert parsed.number == 1


def test_reject_invalid_github_pr_url():
    with pytest.raises(ValueError, match="Invalid GitHub PR URL"):
        parse_pr_url("https://github.com/owner/repo/issues/1")

    with pytest.raises(ValueError, match="Invalid GitHub PR URL"):
        parse_pr_url("not-a-url")

    with pytest.raises(ValueError, match="Invalid GitHub PR URL"):
        parse_pr_url("https://gitlab.com/owner/repo/pull/1")
