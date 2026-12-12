from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, model_validator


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
