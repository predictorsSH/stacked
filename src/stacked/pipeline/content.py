import httpx
import trafilatura

from stacked.core.config import CONTENT_MIN_LENGTH, CONTENT_TIMEOUT, CONTENT_USER_AGENT


class ContentFetchError(Exception):
    """원문 수집(요청 또는 본문 추출)이 실패했을 때 나는 예외."""


def fetch_content(url: str, *, timeout: float = CONTENT_TIMEOUT) -> str:
    """url의 HTML을 가져와 본문 텍스트만 추출한다."""

    try:
        response = httpx.get(url, timeout=timeout, follow_redirects=True, headers={"User-Agent": CONTENT_USER_AGENT})
        response.raise_for_status()
    except httpx.TimeoutException as e:
        raise ContentFetchError(f"응답 시간이 초과되었습니다 (timeout={timeout}s): {url}") from e
    except httpx.HTTPStatusError as e:
        raise ContentFetchError(f"HTTP 에러 응답을 받았습니다 (status={e.response.status_code}): {url}") from e
    except httpx.RequestError as e:
        raise ContentFetchError(f"요청에 실패했습니다: {url}") from e

    content_type = response.headers.get("content-type", "")
    if "html" not in content_type:
        raise ContentFetchError(f"HTML이 아닌 응답입니다 (content-type={content_type}): {url}")

    text = trafilatura.extract(response.text)
    if text is None:
        raise ContentFetchError(f"본문을 찾지 못했습니다: {url}")
    if len(text) < CONTENT_MIN_LENGTH:
        raise ContentFetchError(f"본문이 너무 짧습니다 (length={len(text)}, min={CONTENT_MIN_LENGTH}): {url}")

    return text
