import httpx
import pytest

from stacked.core.config import CONTENT_MIN_LENGTH
from stacked.pipeline import content
from stacked.pipeline.content import ContentFetchError, fetch_content


def test_fetch_content_return_text(monkeypatch):
    test_text = "가" * CONTENT_MIN_LENGTH

    def fake_get(url, **kwargs):
        return httpx.Response(
            200,
            html=f"<html><body><article><p>{test_text}</p></article></body></html>",
            request=httpx.Request("GET", url),
        )

    monkeypatch.setattr(content.httpx, "get", fake_get)
    response_text = fetch_content("http://test.com")

    assert test_text == response_text


def test_fetch_content_timeout_exception(monkeypatch):
    def fake_get(url, **kwargs):
        raise httpx.ReadTimeout("...")

    monkeypatch.setattr(content.httpx, "get", fake_get)

    with pytest.raises(ContentFetchError) as e:
        fetch_content("http://test.com")

    assert isinstance(e.value.__cause__, httpx.TimeoutException)


def test_fetch_content_http_status_error(monkeypatch):
    def fake_get(url, **kwargs):
        return httpx.Response(500, request=httpx.Request("GET", url))

    monkeypatch.setattr(content.httpx, "get", fake_get)
    with pytest.raises(ContentFetchError) as e:
        fetch_content("http://test.com")

    assert isinstance(e.value.__cause__, httpx.HTTPStatusError)


def test_fetch_content_request_error(monkeypatch):
    def fake_get(url, **kwargs):
        raise httpx.ConnectError("...")

    monkeypatch.setattr(content.httpx, "get", fake_get)
    with pytest.raises(ContentFetchError) as e:
        fetch_content("http://test.com")

    assert isinstance(e.value.__cause__, httpx.ConnectError)


def test_fetch_content_response_is_not_html(monkeypatch):
    def fake_get(url, **kwargs):
        return httpx.Response(200, json={}, request=httpx.Request("GET", url))

    monkeypatch.setattr(content.httpx, "get", fake_get)
    with pytest.raises(ContentFetchError, match="HTML이 아닌"):
        fetch_content("http://test.com")


def test_fetch_content_no_main_text(monkeypatch):
    def fake_get(url, **kwargs):
        return httpx.Response(
            200,
            html="<html><body><article><p></p></article></body></html>",
            request=httpx.Request("GET", url),
        )

    monkeypatch.setattr(content.httpx, "get", fake_get)
    with pytest.raises(ContentFetchError, match="본문을 찾지"):
        fetch_content("http://test.com")


def test_fetch_content_too_short(monkeypatch):
    short_text = "가" * (CONTENT_MIN_LENGTH - 1)

    def fake_get(url, **kwargs):
        return httpx.Response(
            200,
            html=f"<html><body><article><p>{short_text}</p></article></body></html>",
            request=httpx.Request("GET", url),
        )

    monkeypatch.setattr(content.httpx, "get", fake_get)
    with pytest.raises(ContentFetchError, match="본문이 너무 짧습니다"):
        fetch_content("http://test.com")
