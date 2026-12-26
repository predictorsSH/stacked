import json
from datetime import date, datetime
from typing import Literal

import anthropic
from pydantic import BaseModel, Field, TypeAdapter, ValidationError, model_validator

from stacked.core.config import DIGEST_EFFORT, DIGEST_MAX_TOKENS, DIGEST_MODEL
from stacked.pipeline.source.hackernews import HNArticleWithContent
from stacked.storage import LocalStorage, S3Storage

DIGEST_SYSTEM_PROMPT = """\
영어 기술 글을 한국 개발자를 위한 학습 자료로 바꾼다. 독자는 영어 기술 문서를 읽을 수 있는 개발자다.
목표는 글의 내용을 이해하면서, 실제 기술 글에 쓰인 자연스러운 영어 표현과 문맥에 따른 의미를 익히는 것이다.

요약
- 원문에서 실제로 쓰인 어휘와 표현을 최대한 살려서 쓴다. 학습 대상은 원문의 영어다.
- 글의 핵심을 영어 3~5문장으로 요약한다. 한 문장은 25단어 이내로 쓴다.
- 원문의 핵심 주장과 논리 흐름을 유지하고, 원문에 없는 정보나 해석을 더하지 않는다.
- 직역보다 의미 전달을 우선하되 원문의 뉘앙스를 유지한다.

키 표현
- 요약 문장(en)을 먼저 완성한다. 그다음 원문은 보지 말고 완성한 en만 다시 읽으며 그 안에서 표현을 고른다. 원문에 있어도 en에 없는 표현은 절대 고르지 않는다. surface는 en에서 글자 그대로 복사한다. 문장마다 최대 2개이고, 개수보다 학습 가치를 우선한다.
- 단어 뜻을 각각 알아도 전체 의미를 짐작하기 어려운 표현을 고른다: 구동사, 관용구, 문맥에서 특수한 뜻으로 쓰인 동사와 기술 용어.
- 일상에서의 뜻과 기술 문맥에서의 뜻이 다른 표현도 고를 수 있다.
- 단어 뜻을 합치면 바로 이해되는 명사구(예: signing key, database schema, API endpoint), 기초 단어, 기초 기술 용어는 고르지 않는다. 전문적으로 보인다는 이유만으로 고르지 않는다.
- 표현이 없는 문장은 빈 리스트로 둔다. 단, 아티클 하나당 최소 1개는 반드시 고른다.
- 위 기준에 맞는 표현이 글 전체에 하나도 없으면, 요약 문장에 있는 표현 중 개발자가 영어로 글을 쓸 때 다시 쓸 만한 것을 1개 고른다.

예시
- 원문: We held off on the migration because the old system kept falling over.
- 잘못된 예: en이 "The team delayed the migration because the old system was unstable."인데 surface가 "held off on". en에 없는 표현이라 틀렸다.
- 올바른 예: en이 "The team held off on the migration because the old system kept falling over."이고 surface가 "held off on". en에 그대로 있다.
"""


class KeyExpression(BaseModel):
    surface: str = Field(min_length=1, description="en 문장에서 그대로 복사한 연속된 부분 문자열. 형태를 바꾸지 않는다")
    base_form: str = Field(
        min_length=1, description="surface의 사전형. 예: picked the project up이면 pick up을 넣습니다."
    )
    meaning_ko: str = Field(description="base_form의 뜻, 짧게 작성한다")
    kind: Literal["technical", "general"] = Field(description="기술 용어면 technical, 일반 영어 표현이면 general")


class SentencePair(BaseModel):
    en: str = Field(description="영어 요약 문장")
    ko: str = Field(description="en을 한국어로 번역한 문장")
    expressions: list[KeyExpression]

    @model_validator(mode="after")
    def check_expression_in_en(self):
        self.expressions = [expression for expression in self.expressions if expression.surface in self.en]
        return self


class ArticleDigest(BaseModel):
    sentences: list[SentencePair] = Field(min_length=1, max_length=5, description="영어 요약 문장들")


class DigestRecord(BaseModel):
    source: str = Field(description="글 출처. 예: hackernews", default="hackernews")
    source_id: str = Field(description="출처에서의 글 ID. HN이면 HNArticle.object_id")
    title: str
    url: str | None
    model: str = Field(description="생성에 쓴 LLM 모델 ID")
    generated_at: datetime
    digest: ArticleDigest


class DigestGenerationError(Exception):
    """LLM으로 요약본 생성이 실패했을 때 나는 예외"""


def generate_digest(client: anthropic.Anthropic, article: HNArticleWithContent) -> ArticleDigest:

    try:
        response = client.messages.parse(
            model=DIGEST_MODEL,
            max_tokens=DIGEST_MAX_TOKENS,
            output_format=ArticleDigest,
            messages=[{"role": "user", "content": f"title: {article.title}\n\ncontent: {article.content}"}],
            system=DIGEST_SYSTEM_PROMPT,
            output_config={"effort": DIGEST_EFFORT},
        )
    except anthropic.APITimeoutError as e:
        raise DigestGenerationError(f"LLM 응답 시간이 초과되었습니다 (object_id={article.object_id})") from e
    except anthropic.APIConnectionError as e:
        raise DigestGenerationError(f"LLM API에 연결하지 못했습니다 (object_id={article.object_id})") from e
    except anthropic.APIStatusError as e:
        raise DigestGenerationError(
            f"LLM API가 에러 응답을 보냈습니다 (object_id={article.object_id}, status={e.status_code})"
        ) from e
    except ValidationError as e:
        raise DigestGenerationError(
            f"LLM 응답이 스키마 검증을 통과하지 못했습니다 (object_id={article.object_id}): {e}"
        ) from e

    if response.stop_reason == "refusal":
        category = response.stop_details.category if response.stop_details else None
        raise DigestGenerationError(
            f"안전 정책에 따라 요약이 거절되었습니다 (object_id={article.object_id}, category={category})"
        )
    if response.parsed_output is None:
        raise DigestGenerationError(
            f"LLM 응답에 요약 결과가 없습니다 (object_id={article.object_id}, stop_reason={response.stop_reason})"
        )
    return response.parsed_output


def build_digest_record(article: HNArticleWithContent, digest: ArticleDigest, *, generated_at: datetime):
    return DigestRecord(
        source_id=article.object_id,
        title=article.title,
        url=article.url,
        model=DIGEST_MODEL,
        generated_at=generated_at,
        digest=digest,
    )


_RECORDS = TypeAdapter(list[DigestRecord])


def save_digests(target_date: date, records: list[DigestRecord], storage: LocalStorage | S3Storage) -> str:
    key = f"{target_date.isoformat()}.json"
    storage.write(key=key, data=_RECORDS.dump_json(records, indent=2))
    _update_index(target_date, storage)
    return key


def load_digests(target_date: date, storage: LocalStorage | S3Storage) -> list[DigestRecord]:
    key = f"{target_date.isoformat()}.json"
    data = storage.read(key=key)
    if data is None:
        raise FileNotFoundError(key)
    return _RECORDS.validate_json(data)


def _update_index(target_date: date, storage: LocalStorage | S3Storage) -> None:
    key = "index.json"
    data = storage.read(key)
    dates = json.loads(data) if data is not None else []
    dates = sorted(set(dates) | {target_date.isoformat()})
    storage.write(key=key, data=json.dumps(dates, indent=2).encode("utf-8"))
