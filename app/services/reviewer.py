import json
import re

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI

from app.config import LLM_API_KEY, LLM_BASE_URL, LLM_MODEL
from app.schemas import ReviewResultSchema
from app.services.rag import retrieve_review_guidance

SYSTEM_PROMPT = """You are a senior software engineer performing a pull request code review.

Review the diff carefully. Identify real issues with clear, actionable feedback.
Use the provided review checklist guidance to stay consistent.

Respond with ONLY valid JSON matching this schema:
{
  "summary": "string — 2-4 sentence overview of the change and overall quality",
  "issues": [
    {
      "file_path": "string",
      "line_number": number or null,
      "severity": "low | medium | high",
      "category": "bug | security | performance | style | maintainability | other",
      "issue": "string — what is wrong",
      "suggestion": "string — how to fix it"
    }
  ]
}

Rules:
- Focus on meaningful issues, not nitpicks.
- Group feedback by file_path.
- line_number should reflect the new-file line when possible, or null if unclear.
- If the diff looks good, return an empty issues array with a positive summary.
- Do not wrap JSON in markdown fences."""


def _truncate_diff(diff_text: str, max_chars: int = 12000) -> str:
    if len(diff_text) <= max_chars:
        return diff_text
    return diff_text[:max_chars] + "\n\n... [diff truncated for review] ..."


def _extract_json(text: str) -> str:
    text = text.strip()
    fence_match = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
    if fence_match:
        return fence_match.group(1).strip()
    return text


def _parse_review_json(raw: str) -> ReviewResultSchema:
    cleaned = _extract_json(raw)
    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError:
        cleaned = re.sub(r",\s*}", "}", cleaned)
        cleaned = re.sub(r",\s*]", "]", cleaned)
        try:
            data = json.loads(cleaned)
        except json.JSONDecodeError as exc:
            raise ValueError(
                "The AI model returned invalid JSON. Try again or use a shorter diff."
            ) from exc

    return ReviewResultSchema.model_validate(data)


def _build_llm() -> ChatOpenAI:
    if not LLM_API_KEY:
        raise ValueError(
            "LLM_API_KEY is not set. Add it to your .env file to generate reviews."
        )
    return ChatOpenAI(
        api_key=LLM_API_KEY,
        base_url=LLM_BASE_URL,
        model=LLM_MODEL,
        temperature=0.2,
    )


async def generate_review(diff_text: str) -> ReviewResultSchema:
    """Generate a structured code review for a git diff."""
    truncated = _truncate_diff(diff_text)
    guidance = retrieve_review_guidance(truncated)

    user_prompt = f"""Review checklist guidance (from RAG knowledge base):
{guidance}

Git diff to review:
{truncated}
"""

    llm = _build_llm()
    response = await llm.ainvoke(
        [
            SystemMessage(content=SYSTEM_PROMPT),
            HumanMessage(content=user_prompt),
        ]
    )

    content = response.content
    if isinstance(content, list):
        content = "".join(
            block.get("text", "") if isinstance(block, dict) else str(block)
            for block in content
        )

    return _parse_review_json(str(content))
