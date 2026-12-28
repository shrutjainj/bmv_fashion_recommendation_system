document.addEventListener("DOMContentLoaded", () => {
    const search = document.getElementById("productSearch");
    const cards = [...document.querySelectorAll(".product-card")];

    search?.addEventListener("input", () => {
        const query = search.value.toLowerCase().trim();
        cards.forEach(card => {
            const text = `${card.dataset.name || ""} ${card.dataset.category || ""} ${card.dataset.style || ""}`;
            card.style.display = text.includes(query) ? "" : "none";
        });
    });

    document.querySelectorAll(".heart").forEach(button => {
        button.addEventListener("click", () => {
            button.classList.toggle("liked");
            button.textContent = button.classList.contains("liked") ? "♥" : "♡";
        });
    });

    const tryOnButton = document.getElementById("tryOnButton");
    const tryOnInput = document.getElementById("tryOnInput");

    tryOnButton?.addEventListener("click", () => tryOnInput?.click());

    tryOnInput?.addEventListener("change", () => {
        const file = tryOnInput.files?.[0];
        if (!file) return;
        const frame = document.querySelector(".photo-frame");
        if (frame) {
            frame.textContent = "";
            frame.style.backgroundImage = `url("${URL.createObjectURL(file)}")`;
            frame.style.backgroundSize = "cover";
            frame.style.backgroundPosition = "center";
        }
        tryOnButton.textContent = "Photo Selected ✓";
    });
});
