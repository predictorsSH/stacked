import { splitByExpressions } from "./highlight.js";
import { onLongPress } from "./press.js";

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
 * 영어 문장과 한국어 번역을 겹쳐 둔 요소를 만든다. 길게 누르는 동안만 번역이 보인다.
 */
function renderSentence(sentence, className) {
    const element = createElement("div", { className: `sentence ${className}` }, [
        renderEnglish(sentence),
        createElement("p", { className: "sentence-ko", text: sentence.ko, attributes: { lang: "ko" } }),
    ]);
    onLongPress(element, {
        onStart: () => element.classList.add("is-translated"),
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

function renderCurator(record) {
    const source = SOURCES[record.source];
    if (!source) {
        return createElement("p", { className: "meta-curator", text: `${record.source}에서 선별` });
    }
    const link = createElement("a", {
        text: `${source.label}에서 선별 ↗`,
        attributes: { href: source.discussionUrl(record.source_id), target: "_blank", rel: "noopener noreferrer" },
    });
    return createElement("p", { className: "meta-curator" }, [link]);
}

/**
 * 원문을 쓴 곳(도메인)과 글을 골라 온 곳(HN 토론 링크)을 두 줄로 나눠 보여준다.
 */
function renderMeta(record) {
    const meta = createElement("div", { className: "meta" });
    if (record.url) {
        meta.append(renderOrigin(record.url));
    }
    meta.append(renderCurator(record));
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
 */
export function renderArticle(record) {
    const [lede, ...points] = record.digest.sentences;
    const expressions = collectExpressions(record.digest.sentences);

    const body = createElement("div", { className: "article-body" }, [
        renderMeta(record),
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
