import { formatKoreanDate } from "./dates.js";
import { splitByExpressions } from "./highlight.js";
import { onLongPress } from "./press.js";

// style.css에서 말풍선과 문장 사이에 두는 간격(10px)과 화면 가장자리 여유를 더한 값이다.
const BUBBLE_GAP_PX = 14;
const KIND_LABELS = { technical: "기술", general: "일반" };
// 글을 골라 온 곳. discussionUrl은 그곳의 토론 페이지 주소를 만든다.
const SOURCES = {
    hackernews: {
        label: "Hacker News",
        discussionUrl: (sourceId) => `https://news.ycombinator.com/item?id=${sourceId}`,
    },
};

/**
 * DOM 요소를 만든다.
 * 텍스트는 항상 textContent로 넣어서 데이터 안의 HTML이 실행되지 않게 한다.
 */
export function createElement(tag, { className, text, attributes = {} } = {}, children = []) {
    const element = document.createElement(tag);
    if (className) {
        element.className = className;
    }
    if (text !== undefined) {
        element.textContent = text;
    }
    for (const [name, value] of Object.entries(attributes)) {
        element.setAttribute(name, value);
    }
    element.append(...children);
    return element;
}

function renderEnglish(sentence) {
    const segments = splitByExpressions(sentence.en, sentence.expressions).map((segment) =>
        segment.expression
            ? createElement("mark", { className: `kind-${segment.expression.kind}`, text: segment.text })
            : document.createTextNode(segment.text),
    );
    return createElement("p", { className: "sentence-en", attributes: { lang: "en" } }, segments);
}

/**
 * 말풍선은 손가락에 가리지 않게 문장 위에 띄운다. 화면 위쪽에 자리가 없으면 아래에 띄운다.
 */
function placeBubble(element, bubble) {
    const spaceAbove = element.getBoundingClientRect().top;
    element.classList.toggle("is-bubble-below", spaceAbove < bubble.offsetHeight + BUBBLE_GAP_PX);
}

/**
 * 영어 문장과 한국어 번역 말풍선을 만든다. 길게 누르는 동안만 말풍선이 보인다.
 */
function renderSentence(sentence, className) {
    const bubble = createElement("p", { className: "sentence-ko", text: sentence.ko, attributes: { lang: "ko" } });
    const element = createElement("div", { className: `sentence ${className}` }, [renderEnglish(sentence), bubble]);
    onLongPress(element, {
        onStart: () => {
            placeBubble(element, bubble);
            element.classList.add("is-translated");
        },
        onEnd: () => element.classList.remove("is-translated"),
    });
    return element;
}

function renderSection(title, children) {
    return createElement("section", { className: "section" }, [
        createElement("h3", { className: "axiom", text: title }),
        ...children,
    ]);
}

function renderPoints(sentences) {
    const items = sentences.map((sentence) => createElement("li", {}, [renderSentence(sentence, "point")]));
    return renderSection("핵심 내용", [createElement("ul", { className: "point-list" }, items)]);
}

/**
 * 글 전체의 핵심 표현을 base_form 기준으로 중복 없이 모은다.
 */
function collectExpressions(sentences) {
    const byBaseForm = new Map();
    for (const expression of sentences.flatMap((sentence) => sentence.expressions)) {
        if (!byBaseForm.has(expression.base_form)) {
            byBaseForm.set(expression.base_form, expression);
        }
    }
    return [...byBaseForm.values()];
}

function renderExpressions(expressions) {
    const items = expressions.map((expression) =>
        createElement("li", { className: `expression kind-${expression.kind}` }, [
            createElement("span", { className: "expression-kind", text: KIND_LABELS[expression.kind] }),
            createElement("span", {
                className: "expression-base",
                text: expression.base_form,
                attributes: { lang: "en" },
            }),
            createElement("span", { className: "expression-meaning", text: expression.meaning_ko }),
        ]),
    );
    return renderSection("핵심 표현", [createElement("ul", { className: "expression-list" }, items)]);
}

function renderOrigin(url) {
    const hostname = new URL(url).hostname.replace(/^www\./, "");
    return createElement("p", { className: "meta-origin", text: hostname });
}

function renderCurator(record, postedDate) {
    const postedOn = formatKoreanDate(postedDate);
    const source = SOURCES[record.source];
    if (!source) {
        return createElement("p", { className: "meta-curator", text: `${postedOn} ${record.source}에 올라온 글` });
    }
    const link = createElement("a", {
        text: `${postedOn} ${source.label}에 올라온 글 ↗`,
        attributes: { href: source.discussionUrl(record.source_id), target: "_blank", rel: "noopener noreferrer" },
    });
    return createElement("p", { className: "meta-curator" }, [link]);
}

/**
 * 원문을 쓴 곳(도메인)과 글이 올라온 날짜와 곳(HN 토론 링크)을 두 줄로 나눠 보여준다.
 */
function renderMeta(record, postedDate) {
    const meta = createElement("div", { className: "meta" });
    if (record.url) {
        meta.append(renderOrigin(record.url));
    }
    meta.append(renderCurator(record, postedDate));
    return meta;
}

function renderGoDeeper(url) {
    return createElement("a", {
        className: "go-deeper",
        text: "원문 읽기 →",
        attributes: { href: url, target: "_blank", rel: "noopener noreferrer" },
    });
}

/**
 * 글 하나를 스마트 브레비티 구조로 그린다.
 * 출처, 제목, 리드(첫 문장), 핵심 내용(나머지 문장), 원문 링크 순서이고 핵심 표현은 따로 모은다.
 *
 * @param {object} record DigestRecord JSON
 * @param {string} postedDate 글이 올라온 날짜 (YYYY-MM-DD). record에는 없어서 JSON 파일 이름의 날짜를 받는다.
 */
export function renderArticle(record, postedDate) {
    const [lede, ...points] = record.digest.sentences;
    const expressions = collectExpressions(record.digest.sentences);

    const body = createElement("div", { className: "article-body" }, [
        renderMeta(record, postedDate),
        createElement("h2", { className: "headline", text: record.title, attributes: { lang: "en" } }),
        renderSentence(lede, "lede"),
    ]);
    if (points.length > 0) {
        body.append(renderPoints(points));
    }
    if (record.url) {
        body.append(renderGoDeeper(record.url));
    }

    const article = createElement("article", { className: "article" }, [body]);
    if (expressions.length > 0) {
        article.append(createElement("aside", { className: "article-side" }, [renderExpressions(expressions)]));
    }
    return article;
}
