# web

같은 주소 아래 `digests/`의 `index.json`과 날짜별 JSON을 읽어서 영어 요약을 보여주는 정적 페이지.
빌드 단계와 외부 라이브러리가 없다.

## 로컬에서 보기

브라우저는 `file://`로 연 페이지에서 `fetch`를 막는다.
그래서 `web/`을 HTTP 서버로 띄운다.

처음 한 번만 `web/digests`가 `data/digests`를 가리키게 심볼릭 링크를 만든다. Git에는 올리지 않는다.

```bash
ln -s ../data/digests web/digests
```

```bash
uv run python -m http.server 8000 -d web
```

http://localhost:8000/ 을 연다. `#2026-12-14`처럼 주소 끝에 날짜를 붙이면 그 날짜에 올라온 글이 열린다. 날짜 선택 상자에는 5일을 더한 `2026-12-19`로 보인다.

## 배포하기

`web/`을 고쳤을 때만 한다. 매일 추가되는 글은 Lambda가 S3에 저장하므로 다시 올릴 필요가 없다.
프로젝트 루트에서 실행한다.

```bash
BUCKET=$(aws cloudformation describe-stacks --stack-name stacked \
  --query "Stacks[0].Parameters[?ParameterKey=='DigestBucketName'].ParameterValue" --output text)
DISTRIBUTION=$(aws cloudformation describe-stack-resource --stack-name stacked \
  --logical-resource-id WebDistribution \
  --query StackResourceDetail.PhysicalResourceId --output text)

aws s3 sync web/ "s3://$BUCKET/" \
  --exclude "digests/*" --exclude "*.test.js" --exclude "README.md" --exclude "*.DS_Store"
aws cloudfront create-invalidation --distribution-id "$DISTRIBUTION" --paths "/*"
```

- `--exclude "digests/*"`를 빼면 안 된다. 로컬의 `index.json`이 S3의 날짜 목록을 덮어써서 최근 날짜가 화면에서 사라진다.
- 마지막 명령은 CloudFront 캐시에 남은 옛 화면 파일을 지운다. 빼면 고친 내용이 최대 하루 늦게 보일 수 있다.

## 테스트

```bash
node --test 'web/**/*.test.js'
```

## 파일

| 파일 | 역할 |
|---|---|
| `index.html` | 머리말(날짜 선택, 글 넘기기), 글 목록 자리, 사용법 창(소개와 예시 화면 3개) |
| `app.js` | JSON을 받아 와서 날짜를 고르고 글 목록을 그린다 |
| `dates.js` | 글이 올라온 날짜에 5일을 더해 날짜 선택 상자에 보일 날짜를 만든다. `config.py`의 `MATURITY_DAYS`를 바꾸면 여기도 같이 바꾼다 |
| `intro.js` | 첫 방문 때 사용법 창을 열고 [이전]과 [다음]으로 단계를 바꾼다. 창 바깥을 누르거나 [시작하기]로 닫으면 `localStorage`에 `introSeen`을 저장한다 |
| `render.js` | 글 하나를 스마트 브레비티 구조(제목, 리드, 핵심 내용, 핵심 표현, 원문 링크)로 그린다. 길게 누른 문장의 번역 말풍선 위치도 정한다 |
| `carousel.js` | 한 화면에 글 하나씩 넘기는 버튼, 화살표 키, `1 / 3` 표시 |
| `highlight.js` | 영어 문장을 핵심 표현 구간과 일반 구간으로 나눈다 |
| `press.js` | 길게 누르는 동안만 번역을 보여주는 이벤트 처리 |
| `style.css` | 화면 스타일. 760px 이상에서는 핵심 표현을 본문 오른쪽에 둔다 |
