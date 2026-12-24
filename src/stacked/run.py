import argparse
import logging
from datetime import date, datetime
from pathlib import Path

import anthropic

from stacked.core.config import DIGEST_DATA_PATH
from stacked.core.dates import TZ, resolve_target_date
from stacked.digest import DigestGenerationError, build_digest_record, generate_digest, save_digests
from stacked.pipeline.source.hackernews import collect_hackernews, fetch_hn_contents, select_top_articles
from stacked.storage import LocalStorage, S3Storage

logger = logging.getLogger(__name__)


class NoDigestError(Exception):
    """저장할 digest가 없음"""


def run_daily(target_date: date | None, *, client: anthropic.Anthropic, storage: LocalStorage | S3Storage) -> str:
    target_date = resolve_target_date(target_date)
    hn_articles = collect_hackernews(target_date)
    sorted_hn_articles = select_top_articles(hn_articles)
    hn_articles_with_content = fetch_hn_contents(sorted_hn_articles)

    digest_records = []
    for article in hn_articles_with_content:
        try:
            digest = generate_digest(client, article=article)
        except DigestGenerationError as e:
            logger.warning("digest 생성에 실패해 건너뜁니다 (object_id=%s): %s", article.object_id, e)
            continue
        generated_at = datetime.now(TZ)
        digest_records.append(build_digest_record(article, digest, generated_at=generated_at))
    if not digest_records:
        raise NoDigestError(f"저장할 digest가 없습니다 (target_date={target_date})")

    return save_digests(target_date, digest_records, storage)


def main() -> None:
    parser = argparse.ArgumentParser(description="하루치 HN digest를 생성해 저장한다.")
    parser.add_argument(
        "--date",
        type=date.fromisoformat,
        default=None,
        help="HN 글 날짜 (YYYY-MM-DD). 생략하면 오늘에서 MATURITY_DAYS를 뺀 날",
    )
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

    client = anthropic.Anthropic()
    storage = LocalStorage(Path(DIGEST_DATA_PATH))
    key = run_daily(args.date, client=client, storage=storage)
    logger.info("저장 완료: %s", key)


if __name__ == "__main__":
    main()
