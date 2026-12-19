/**
 * 영어 문장을 핵심 표현 구간과 일반 구간으로 나눈다.
 *
 * 각 표현은 en에서 surface가 처음 나오는 위치를 강조한다.
 * 서버의 `surface in en` 검증과 같이 대소문자를 구분한다.
 * 앞 표현과 위치가 겹치는 표현은 강조하지 않는다.
 *
 * @param {string} en 영어 문장
 * @param {{surface: string}[]} expressions 핵심 표현 목록
 * @returns {{text: string, expression: object | null}[]} 순서대로 이어 붙이면 en이 되는 구간 목록
 */
export function splitByExpressions(en, expressions) {
    const ranges = expressions
        .filter((expression) => expression.surface.length > 0)
        .map((expression) => {
            const start = en.indexOf(expression.surface);
            return { start, end: start + expression.surface.length, expression };
        })
        .filter((range) => range.start !== -1)
        .sort((a, b) => a.start - b.start);

    const segments = [];
    let cursor = 0;

    for (const range of ranges) {
        if (range.start < cursor) {
            continue;
        }
        if (range.start > cursor) {
            segments.push({ text: en.slice(cursor, range.start), expression: null });
        }
        segments.push({ text: en.slice(range.start, range.end), expression: range.expression });
        cursor = range.end;
    }

    if (cursor < en.length) {
        segments.push({ text: en.slice(cursor), expression: null });
    }
    return segments;
}
