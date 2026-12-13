from datetime import datetime
from typing import Literal

import anthropic
from pydantic import BaseModel, Field, model_validator

from stacked.core.config import DIGEST_EFFORT, DIGEST_MAX_TOKENS, DIGEST_MODEL
from stacked.pipeline.source.hackernews import HNArticleWithContent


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
    source: str = Field(description="글 출처. 예: hackernews")
    source_id: str = Field(description="출처에서의 글 ID. HN이면 HNArticle.object_id")
    title: str
    url: str | None
    model: str = Field(description="생성에 쓴 LLM 모델 ID")
    generated_at: datetime
    digest: ArticleDigest


class DigestGenerationError(Exception):
    """LLM으로 요약본 생성이 실패했을 때 나는 예외"""


def generate_digest(client: anthropic.Anthropic, article: HNArticleWithContent) -> ArticleDigest:

    response = client.messages.parse(
        model=DIGEST_MODEL,
        max_tokens=DIGEST_MAX_TOKENS,
        output_format=ArticleDigest,
        messages=[{"role": "user", "content": f"title: {article.title}\n\ncontent: {article.content}"}],
        system="Summarize the article in English and translate each sentence into Korean.",
        output_config={"effort": DIGEST_EFFORT},
    )
    return response.parsed_output
