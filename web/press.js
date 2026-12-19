export const LONG_PRESS_MS = 300;

/**
 * element를 LONG_PRESS_MS 이상 누르고 있는 동안만 onStart와 onEnd 사이 상태가 된다.
 *
 * 누르기 시작하면 타이머를 걸고, 시간이 지나면 onStart를 호출한다.
 * 손을 떼거나, 요소 밖으로 나가거나, 스크롤로 터치가 취소되면 onEnd를 호출한다.
 * 짧게 누르고 떼면 아무것도 호출하지 않는다.
 *
 * @param {HTMLElement} element
 * @param {{onStart: () => void, onEnd: () => void}} handlers
 */
export function onLongPress(element, { onStart, onEnd }) {
    let timer = null;
    let pressed = false;

    function start(event) {
        if (event.button !== 0) {
            return;
        }
        timer = setTimeout(() => {
            pressed = true;
            onStart();
        }, LONG_PRESS_MS);
    }

    function end() {
        clearTimeout(timer);
        timer = null;
        if (pressed) {
            pressed = false;
            onEnd();
        }
    }

    element.addEventListener("pointerdown", start);
    for (const type of ["pointerup", "pointerleave", "pointercancel"]) {
        element.addEventListener(type, end);
    }
    // 모바일에서 길게 누르면 뜨는 복사 메뉴를 막는다.
    element.addEventListener("contextmenu", (event) => event.preventDefault());
}
