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

http://localhost:8000/ 을 연다. `#2026-12-14`처럼 주소 끝에 날짜를 붙이면 그 날짜가 열린다.

## 테스트

```bash
node --test 'web/**/*.test.js'
```

## 파일

| 파일 | 역할 |
|---|---|
| `index.html` | 머리말(날짜 선택, 글 넘기기)과 글 목록 자리 |
| `app.js` | JSON을 받아 와서 날짜를 고르고 글 목록을 그린다 |
| `render.js` | 글 하나를 스마트 브레비티 구조(제목, 리드, 핵심 내용, 핵심 표현, 원문 링크)로 그린다 |
| `carousel.js` | 한 화면에 글 하나씩 넘기는 버튼, 화살표 키, `1 / 3` 표시 |
| `highlight.js` | 영어 문장을 핵심 표현 구간과 일반 구간으로 나눈다 |
| `press.js` | 길게 누르는 동안만 번역을 보여주는 이벤트 처리 |
| `style.css` | 화면 스타일. 760px 이상에서는 핵심 표현을 본문 오른쪽에 둔다 |
