import assert from "node:assert/strict";
import { test } from "node:test";

import { splitByExpressions } from "./highlight.js";

const EN = "The team added rate limiting to keep the API from being overwhelmed by bots.";

function expression(surface) {
    return { surface, base_form: surface, meaning_ko: "뜻", kind: "general" };
}

function texts(segments) {
    return segments.map((segment) => [segment.text, segment.expression?.surface ?? null]);
}

test("표현이 없으면 문장 전체가 일반 구간 하나다", () => {
    assert.deepEqual(texts(splitByExpressions(EN, [])), [[EN, null]]);
});

test("표현 위치를 강조 구간으로 나눈다", () => {
    const segments = splitByExpressions(EN, [expression("rate limiting")]);

    assert.deepEqual(texts(segments), [
        ["The team added ", null],
        ["rate limiting", "rate limiting"],
        [" to keep the API from being overwhelmed by bots.", null],
    ]);
});

test("입력 순서와 상관없이 문장에 나오는 순서대로 나눈다", () => {
    const segments = splitByExpressions(EN, [expression("being overwhelmed by"), expression("rate limiting")]);

    assert.deepEqual(
        segments.filter((segment) => segment.expression).map((segment) => segment.text),
        ["rate limiting", "being overwhelmed by"],
    );
});

test("구간을 이어 붙이면 원래 문장이 된다", () => {
    const segments = splitByExpressions(EN, [expression("The team"), expression("bots.")]);

    assert.equal(segments.map((segment) => segment.text).join(""), EN);
});

test("앞 표현과 겹치는 표현은 강조하지 않는다", () => {
    const segments = splitByExpressions(EN, [expression("rate limiting"), expression("limiting to")]);

    assert.deepEqual(
        segments.filter((segment) => segment.expression).map((segment) => segment.text),
        ["rate limiting"],
    );
});

test("문장에 없거나 빈 surface는 무시한다", () => {
    const segments = splitByExpressions(EN, [expression("load balancing"), expression("")]);

    assert.deepEqual(texts(segments), [[EN, null]]);
});

test("대소문자가 다르면 찾지 않는다", () => {
    const segments = splitByExpressions(EN, [expression("Rate Limiting")]);

    assert.deepEqual(texts(segments), [[EN, null]]);
});
