const STORAGE_KEY = "introSeen";

/**
 * 사용법 창을 이 브라우저에서 처음 방문했을 때 한 번 열고, helpButton을 누르면 첫 단계부터 다시 연다.
 *
 * 한 번에 .intro-step 하나만 보여준다. 예시 화면의 움직임은 style.css의 @keyframes가 맡는다.
 * 창을 닫으면 localStorage에 introSeen을 저장한다. 값이 있으면 다음 방문부터 자동으로 열지 않는다.
 *
 * @param {{dialog: HTMLDialogElement, helpButton: HTMLButtonElement}} elements
 */
export function setupIntro({ dialog, helpButton }) {
    const steps = [...dialog.querySelectorAll(".intro-step")];
    const progress = dialog.querySelector("#intro-progress");
    const backButton = dialog.querySelector("#intro-back");
    const nextButton = dialog.querySelector("#intro-next");
    let current = 0;

    function showStep(index) {
        current = index;
        const isLast = index === steps.length - 1;
        steps.forEach((step, i) => step.classList.toggle("is-active", i === index));
        progress.textContent = `${index + 1} / ${steps.length}`;
        nextButton.textContent = isLast ? "시작하기" : "다음";
        backButton.classList.toggle("is-hidden", index === 0);
    }

    function open() {
        showStep(0);
        dialog.showModal();
        // showModal()은 창 안의 첫 버튼에 포커스를 줘서 테두리가 보인다. 창으로 포커스를 옮긴다.
        dialog.focus();
    }

    function moveTo(index, event) {
        showStep(index);
        // 마우스나 손가락으로 누르면(detail > 0) 버튼에 포커스를 남기지 않는다.
        // 남겨 두면 그다음 아무 키나 눌렀을 때 버튼에 테두리가 생긴다.
        if (event.detail > 0) {
            dialog.focus();
        }
    }

    nextButton.addEventListener("click", (event) => {
        if (current === steps.length - 1) {
            dialog.close();
        } else {
            moveTo(current + 1, event);
        }
    });
    backButton.addEventListener("click", (event) => moveTo(current - 1, event));
    // 창 바깥의 어두운 배경을 눌러도 event.target은 dialog다. 창 안쪽 여백과 구분하려고 누른 위치를 비교한다.
    dialog.addEventListener("click", (event) => {
        const { left, right, top, bottom } = dialog.getBoundingClientRect();
        const isInside =
            event.clientX >= left && event.clientX <= right && event.clientY >= top && event.clientY <= bottom;
        if (event.target === dialog && !isInside) {
            dialog.close();
        }
    });
    helpButton.addEventListener("click", open);
    dialog.addEventListener("close", () => localStorage.setItem(STORAGE_KEY, "true"));

    if (!localStorage.getItem(STORAGE_KEY)) {
        open();
    }
}
