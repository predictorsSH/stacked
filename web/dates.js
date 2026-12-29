// src/stacked/core/config.py의 MATURITY_DAYS와 같은 값이어야 한다.
const MATURITY_DAYS = 5;

/**
 * 글이 올라온 날짜(JSON 파일 이름)에 MATURITY_DAYS를 더해 Stacked에 소개된 날짜를 만든다.
 *
 * @param {string} postedDate YYYY-MM-DD
 * @returns {string} YYYY-MM-DD
 */
export function toPublishDate(postedDate) {
    const date = new Date(`${postedDate}T00:00:00Z`);
    date.setUTCDate(date.getUTCDate() + MATURITY_DAYS);
    return date.toISOString().slice(0, 10);
}

/**
 * @param {string} date YYYY-MM-DD
 * @returns {string} 예: 2026년 12월 5일
 */
export function formatKoreanDate(date) {
    const [year, month, day] = date.split("-").map(Number);
    return `${year}년 ${month}월 ${day}일`;
}
