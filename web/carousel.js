/**
 * 가로로 나란히 놓인 글을 한 화면에 하나씩 넘겨 보게 한다.
 *
 * 넘기는 동작 자체는 CSS scroll-snap이 맡는다 (모바일 스와이프).
 * 이 모듈은 이전/다음 버튼, 좌우 화살표 키, "1 / 3" 표시를 현재 위치와 맞춘다.
 *
 * @param {{track: HTMLElement, counter: HTMLElement, prevButton: HTMLButtonElement, nextButton: HTMLButtonElement}}
 * @returns {{reset: () => void}} 글 목록을 새로 그린 뒤 호출해서 첫 글로 돌아간다.
 */
export function createCarousel({ track, counter, prevButton, nextButton }) {
    let shownIndex = 0;

    function count() {
        return track.children.length;
    }

    function currentIndex() {
        return Math.round(track.scrollLeft / track.clientWidth);
    }

    function go(index) {
        track.scrollTo({ left: index * track.clientWidth, behavior: "smooth" });
    }

    function update() {
        const index = currentIndex();
        counter.textContent = count() > 0 ? `${index + 1} / ${count()}` : "";
        prevButton.disabled = index <= 0;
        nextButton.disabled = index >= count() - 1;

        // 다음 글로 넘어가면 그 글의 처음부터 보이게 한다.
        if (index !== shownIndex) {
            shownIndex = index;
            window.scrollTo({ top: 0 });
        }
    }

    prevButton.addEventListener("click", () => go(currentIndex() - 1));
    nextButton.addEventListener("click", () => go(currentIndex() + 1));
    track.addEventListener("scrollend", update);
    document.addEventListener("keydown", (event) => {
        // 날짜를 고르는 중이거나 사용법 창이 열려 있으면 글을 넘기지 않는다.
        if (event.target instanceof HTMLSelectElement || document.querySelector("dialog[open]")) {
            return;
        }
        if (event.key === "ArrowLeft") {
            go(currentIndex() - 1);
        } else if (event.key === "ArrowRight") {
            go(currentIndex() + 1);
        }
    });

    return {
        reset() {
            track.scrollLeft = 0;
            shownIndex = 0;
            update();
        },
    };
}
