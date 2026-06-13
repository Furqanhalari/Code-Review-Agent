import re
from dataclasses import dataclass

import httpx

from app.config import GITHUB_TOKEN

PR_URL_PATTERN = re.compile(
    r"^https?://github\.com/(?P<owner>[\w.-]+)/(?P<repo>[\w.-]+)/pull/(?P<number>\d+)/?$"
)


@dataclass
class ParsedPrUrl:
    owner: str
    repo: str
    number: int

    @property
    def diff_url(self) -> str:
        return f"https://github.com/{self.owner}/{self.repo}/pull/{self.number}.diff"

    @property
    def display_reference(self) -> str:
        return f"{self.owner}/{self.repo}#{self.number}"


def parse_pr_url(url: str) -> ParsedPrUrl:
    """Validate and parse a GitHub pull request URL."""
    url = url.strip()
    match = PR_URL_PATTERN.match(url)
    if not match:
        raise ValueError(
            "Invalid GitHub PR URL. Expected format: "
            "https://github.com/owner/repo/pull/123"
        )
    return ParsedPrUrl(
        owner=match.group("owner"),
        repo=match.group("repo"),
        number=int(match.group("number")),
    )


def _build_headers() -> dict[str, str]:
    headers = {
        "Accept": "application/vnd.github.v3.diff",
        "User-Agent": "ai-pr-review-coach",
    }
    if GITHUB_TOKEN:
        headers["Authorization"] = f"Bearer {GITHUB_TOKEN}"
    return headers


def _extract_pr_title(diff_text: str) -> str | None:
    for line in diff_text.splitlines()[:30]:
        if line.startswith("Subject: "):
            return line.removeprefix("Subject: ").strip()
    return None


async def fetch_pr_diff(pr_url: str) -> tuple[str, str | None]:
    """Fetch the raw diff for a public (or token-authenticated) GitHub PR."""
    parsed = parse_pr_url(pr_url)
    async with httpx.AsyncClient(timeout=30.0, follow_redirects=True) as client:
        response = await client.get(parsed.diff_url, headers=_build_headers())
        if response.status_code == 404:
            raise ValueError(
                f"PR not found or not accessible: {parsed.display_reference}"
            )
        response.raise_for_status()
        diff_text = response.text
        if not diff_text.strip():
            raise ValueError("Fetched diff is empty.")
        return diff_text, _extract_pr_title(diff_text)
