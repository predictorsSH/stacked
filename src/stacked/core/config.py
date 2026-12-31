ARTICLES_PER_DAY = 3
MATURITY_DAYS = 5
RAW_DATA_PATH = "data/raw/hn/"
DIGEST_DATA_PATH = "data/digests/"
TIMEZONE = "Asia/Seoul"

# Hacker News
HN_API = "https://hn.algolia.com/api/v1/search"
HN_POINTS = 100
HN_NUM_COMMENTS = 50
HN_HIT_PER_PAGE = 500
HN_TIMEOUT = 10
HN_CANDIDATES_PER_DAY = 10

# 원문 수집
CONTENT_TIMEOUT = 10
CONTENT_MIN_LENGTH = 500
CONTENT_USER_AGENT = "Mozilla/5.0 (compatible; stacked/0.1)"

# LLM
DIGEST_MODEL = "claude-haiku-5-5"
DIGEST_MAX_TOKENS = 16000
DIGEST_EFFORT = "low"
