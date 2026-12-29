import assert from "node:assert/strict";
import { test } from "node:test";

import { formatKoreanDate, toPublishDate } from "./dates.js";

test("글이 올라온 날짜에 5일을 더한다", () => {
    assert.equal(toPublishDate("2026-12-21"), "2026-12-26");
});

test("5일을 더해 달과 해가 바뀌는 날짜를 계산한다", () => {
    assert.equal(toPublishDate("2026-12-29"), "2027-01-03");
});

test("월과 일 앞의 0을 빼고 한국어 날짜로 쓴다", () => {
    assert.equal(formatKoreanDate("2026-12-05"), "2026년 12월 5일");
    assert.equal(formatKoreanDate("2027-01-03"), "2027년 1월 3일");
});
