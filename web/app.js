import { createCarousel } from "./carousel.js";
import { toPublishDate } from "./dates.js";
import { setupIntro } from "./intro.js";
import { createElement, renderArticle } from "./render.js";

// 배포한 S3 버킷과 같은 구조다. 로컬에서는 web/digests가 data/digests를 가리키는 심볼릭 링크다.
const DIGESTS_BASE_URL = new URL("digests/", location.href);

const dateSelect = document.querySelector("#date-select");
const articleTrack = document.querySelector("#article-track");
const carousel = createCarousel({
    track: articleTrack,
    counter: document.querySelector("#article-counter"),
    prevButton: document.querySelector("#prev-button"),
    nextButton: document.querySelector("#next-button"),
});

async function fetchJson(fileName) {
    const response = await fetch(new URL(fileName, DIGESTS_BASE_URL));
    if (!response.ok) {
        throw new Error(`${fileName}을 불러오지 못했습니다 (status=${response.status})`);
    }
    return response.json();
}

function renderMessage(text) {
    articleTrack.replaceChildren(createElement("p", { className: "message", text }));
    carousel.reset();
}

async function showDate(date) {
    dateSelect.value = date;
    renderMessage("불러오는 중입니다.");
    try {
        const records = await fetchJson(`${date}.json`);
        articleTrack.replaceChildren(...records.map((record) => renderArticle(record, date)));
        carousel.reset();
    } catch (error) {
        renderMessage(error.message);
    }
}

/**
 * 주소의 #YYYY-MM-DD가 index.json에 있으면 그 날짜를, 없으면 가장 최근 날짜를 고른다.
 */
function pickDate(dates) {
    const requested = location.hash.slice(1);
    return dates.includes(requested) ? requested : dates.at(-1);
}

async function main() {
    let dates;
    try {
        dates = await fetchJson("index.json");
    } catch (error) {
        renderMessage(error.message);
        return;
    }
    if (dates.length === 0) {
        renderMessage("아직 저장된 글이 없습니다.");
        return;
    }

    const newestFirst = [...dates].reverse();
    // 보이는 글자는 Stacked에 소개된 날짜고, value는 JSON 파일 이름인 글이 올라온 날짜다.
    const options = newestFirst.map((date) =>
        createElement("option", { text: toPublishDate(date), attributes: { value: date } }),
    );
    dateSelect.replaceChildren(...options);
    dateSelect.disabled = false;

    // 날짜를 주소에 남겨서 새로고침과 뒤로 가기에도 같은 날짜가 보이게 한다.
    dateSelect.addEventListener("change", () => {
        location.hash = dateSelect.value;
    });
    window.addEventListener("hashchange", () => showDate(pickDate(dates)));

    await showDate(pickDate(dates));
}

main();
setupIntro({
    dialog: document.querySelector("#intro"),
    helpButton: document.querySelector("#help-button"),
});
