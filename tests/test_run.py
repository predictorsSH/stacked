from datetime import date

import pytest

from stacked import run
from stacked.digest import ArticleDigest, DigestGenerationError, SentencePair, load_digests
from stacked.pipeline.source.hackernews import HNArticleWithContent
from stacked.run import NoDigestError
from stacked.storage import LocalStorage


def make_test_digest() -> ArticleDigest:
    return ArticleDigest(sentences=[SentencePair(en="Hello.", ko="안녕.", expressions=[])])


def test_run_daily_skips_article_with_digest_generation_error(monkeypatch, tmp_path):

    def fake_generate_digest(client, article):
        if article.object_id == "b":
            raise DigestGenerationError("가짜 실패")
        return make_test_digest()

    articles_with_content = [
        HNArticleWithContent(
            object_id=i,
            title=f"title {i}",
            url=f"https://ex.com/{i}",
            created_at="2026-12-14",
            points=100,
            num_comments=10,
            content="본문",
        )
        for i in ["a", "b", "c"]
    ]

    monkeypatch.setattr(run, "collect_hackernews", lambda target: [])
    monkeypatch.setattr(run, "fetch_hn_contents", lambda articles: articles_with_content)
    monkeypatch.setattr(run, "generate_digest", fake_generate_digest)

    _ = run.run_daily(date(2026, 12, 14), client=None, storage=LocalStorage(tmp_path))
    loaded = load_digests(date(2026, 12, 14), LocalStorage(tmp_path))

    assert [record.source_id for record in loaded] == ["a", "c"]


def test_run_daily_no_digest_error(monkeypatch, tmp_path):

    def fake_generate_digest(client, article):
        raise DigestGenerationError("가짜 실패")

    articles_with_content = [
        HNArticleWithContent(
            object_id=i,
            title=f"title {i}",
            url=f"https://ex.com/{i}",
            created_at="2026-12-14",
            points=100,
            num_comments=10,
            content="본문",
        )
        for i in ["a", "b", "c"]
    ]

    monkeypatch.setattr(run, "collect_hackernews", lambda target: [])
    monkeypatch.setattr(run, "fetch_hn_contents", lambda articles: articles_with_content)
    monkeypatch.setattr(run, "generate_digest", fake_generate_digest)

    with pytest.raises(NoDigestError):
        _ = run.run_daily(date(2026, 12, 14), client=None, storage=LocalStorage(tmp_path))

    assert not (tmp_path / "2026-12-14.json").exists()
    assert not (tmp_path / "index.json").exists()
