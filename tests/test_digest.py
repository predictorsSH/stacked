import json
from datetime import date, datetime
from types import SimpleNamespace

import anthropic
import httpx
import pydantic
import pytest

from stacked.core.config import DIGEST_MODEL
from stacked.core.dates import TZ
from stacked.digest import (
    ArticleDigest,
    DigestGenerationError,
    SentencePair,
    build_digest_record,
    generate_digest,
    load_digests,
    save_digests,
)
from stacked.pipeline.source.hackernews import HNArticleWithContent
from stacked.storage import LocalStorage

EN = "The team added rate limiting to keep the API from being overwhelmed by bots."
KO = "팀은 API가 봇에 의해 과부하되지 않도록 요청 속도 제한을 추가했다."

EXPRESSION_IN_SENTENCE = {
    "surface": "rate limiting",
    "base_form": "rate limiting",
    "meaning_ko": "요청 속도 제한",
    "kind": "technical",
}

EXPRESSION_NOT_IN_SENTENCE = {
    "surface": "load balancing",
    "base_form": "load balancing",
    "meaning_ko": "부하 분산",
    "kind": "technical",
}

EXPRESSION_WITH_FORM_CHANGE = {
    "surface": "being overwhelmed by",
    "base_form": "be overwhelmed by",
    "meaning_ko": "~에 압도되다, 감당 못 하게 되다",
    "kind": "general",
}

EXPRESSION_EMPTY_SURFACE = {
    "surface": "",
    "base_form": "rate limiting",
    "meaning_ko": "요청 속도 제한",
    "kind": "technical",
}

EXPRESSION_DIFFERENT_CASE = {
    "surface": "Rate Limiting",
    "base_form": "rate limiting",
    "meaning_ko": "요청 속도 제한",
    "kind": "technical",
}


def make_sentence(expressions: list[dict]) -> dict:
    return {"en": EN, "ko": KO, "expressions": expressions}


def test_sentence_pair_keeps_only_expressions_in_sentence():

    data = make_sentence(expressions=[EXPRESSION_IN_SENTENCE, EXPRESSION_NOT_IN_SENTENCE])

    sentence_pair = SentencePair.model_validate(data)

    assert [e.surface for e in sentence_pair.expressions] == ["rate limiting"]


# generate_digest


class FakeMessages:
    def __init__(self, error=None, response=None):
        self.error = error
        self.response = response

    def parse(self, **kwargs):
        if self.error == "validation_error":
            ArticleDigest(sentences=[])

        elif self.error:
            raise self.error

        return self.response


class FakeClient:
    def __init__(self, messages: FakeMessages):
        self.messages = messages


def make_test_article():
    return HNArticleWithContent(
        object_id="abc",
        title="OpenAI's board has fired Sam Altman",
        url="https://openai.com/blog/openai-announces-leadership-transition",
        created_at="2026-12-14",
        points=160,
        num_comments=1000,
        content=(
            "The board of directors of OpenAI, Inc., the 501(c)(3) that acts as the overall governing body "
            "for all OpenAI activities, today announced that Sam Altman will depart as CEO and leave the "
            "board of directors. Mira Murati, the company’s chief technology officer, will serve as "
            "interim CEO, effective immediately."
        ),
    )


def test_anthropic_api_timeout():
    messages = FakeMessages(anthropic.APITimeoutError(request="..."))
    client = FakeClient(messages)
    with pytest.raises(DigestGenerationError, match="시간이 초과") as e:
        generate_digest(client, make_test_article())

    assert isinstance(e.value.__cause__, anthropic.APITimeoutError)


def test_anthropic_api_connection_error():
    messages = FakeMessages(anthropic.APIConnectionError(request="..."))
    client = FakeClient(messages)
    with pytest.raises(DigestGenerationError, match="연결하지 못했습니다") as e:
        generate_digest(client, make_test_article())

    assert isinstance(e.value.__cause__, anthropic.APIConnectionError)


def test_anthropic_api_status_error():
    response = httpx.Response(500, request=httpx.Request("POST", "https://api.anthropic.com/v1/messages"))
    messages = FakeMessages(anthropic.APIStatusError(message="...", response=response, body="..."))
    client = FakeClient(messages)
    with pytest.raises(DigestGenerationError, match="에러 응답") as e:
        generate_digest(client, make_test_article())

    assert isinstance(e.value.__cause__, anthropic.APIStatusError)


def test_validation_error():
    messages = FakeMessages("validation_error")
    client = FakeClient(messages)
    with pytest.raises(DigestGenerationError, match="스키마 검증") as e:
        generate_digest(client, make_test_article())

    assert isinstance(e.value.__cause__, pydantic.ValidationError)


def test_anthropic_refusal_stop():

    response = SimpleNamespace(
        stop_reason="refusal",
        stop_details=SimpleNamespace(category="cyber"),
        parsed_output=None,
    )

    messages = FakeMessages(response=response)
    client = FakeClient(messages)
    with pytest.raises(DigestGenerationError, match="요약이 거절") as e:
        generate_digest(client, make_test_article())

    assert "category=cyber" in str(e.value)


def test_parsed_output_is_none():

    response = SimpleNamespace(
        stop_reason="max_tokens",
        stop_details=None,
        parsed_output=None,
    )

    messages = FakeMessages(response=response)
    client = FakeClient(messages)
    with pytest.raises(DigestGenerationError, match="요약 결과가 없습니다"):
        generate_digest(client, make_test_article())


# build_digest_record, save_digests, load_digests

TARGET_DATE = date(2026, 12, 11)
GENERATED_AT = datetime(2026, 12, 16, 9, 0, tzinfo=TZ)


def make_test_digest():
    return ArticleDigest(sentences=[SentencePair.model_validate(make_sentence([EXPRESSION_IN_SENTENCE]))])


def make_test_record():
    return build_digest_record(make_test_article(), make_test_digest(), generated_at=GENERATED_AT)


def read_index(base_dir):
    return json.loads((base_dir / "index.json").read_text(encoding="utf-8"))


def test_build_digest_record_fills_fields_from_article():
    article = make_test_article()
    digest = make_test_digest()

    record = build_digest_record(article, digest, generated_at=GENERATED_AT)

    assert record.source == "hackernews"
    assert record.source_id == article.object_id
    assert record.title == article.title
    assert record.url == article.url
    assert record.model == DIGEST_MODEL
    assert record.generated_at == GENERATED_AT
    assert record.digest == digest


def test_save_then_load_returns_same_records(tmp_path):
    record = make_test_record()

    key = save_digests(TARGET_DATE, [record], LocalStorage(tmp_path))
    loaded = load_digests(TARGET_DATE, LocalStorage(tmp_path))

    assert key == "2026-12-11.json"
    assert loaded == [record]
    assert loaded[0].generated_at.utcoffset() == GENERATED_AT.utcoffset()


def test_save_creates_missing_base_dir(tmp_path):
    base_dir = tmp_path / "data" / "digests"

    save_digests(TARGET_DATE, [make_test_record()], LocalStorage(base_dir))

    assert (base_dir / "2026-12-11.json").exists()


def test_save_adds_date_to_index_in_order(tmp_path):
    save_digests(date(2026, 12, 11), [make_test_record()], LocalStorage(tmp_path))
    save_digests(date(2026, 12, 9), [make_test_record()], LocalStorage(tmp_path))

    assert read_index(tmp_path) == ["2026-12-09", "2026-12-11"]


def test_save_same_date_twice_overwrites_file_and_keeps_one_index_entry(tmp_path):
    save_digests(TARGET_DATE, [make_test_record(), make_test_record()], LocalStorage(tmp_path))
    save_digests(TARGET_DATE, [make_test_record()], LocalStorage(tmp_path))

    assert len(load_digests(TARGET_DATE, LocalStorage(tmp_path))) == 1
    assert read_index(tmp_path) == ["2026-12-11"]


def test_load_missing_date_raises_file_not_found(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_digests(TARGET_DATE, LocalStorage(tmp_path))
