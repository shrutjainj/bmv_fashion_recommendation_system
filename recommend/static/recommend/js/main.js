(() => {
    const menuButton = document.querySelector('.menu-toggle');
    const nav = document.querySelector('.main-nav');

    if (menuButton && nav) {
        menuButton.addEventListener('click', () => {
            const isOpen = nav.classList.toggle('is-open');
            menuButton.setAttribute('aria-expanded', String(isOpen));
        });

        nav.querySelectorAll('a').forEach((link) => {
            link.addEventListener('click', () => {
                nav.classList.remove('is-open');
                menuButton.setAttribute('aria-expanded', 'false');
            });
        });
    }

    document.querySelectorAll('[data-occasion]').forEach((card) => {
        card.addEventListener('click', () => {
            const occasionSelect = document.querySelector('#occasion');
            const styleForm = document.querySelector('#style-form');
            if (!occasionSelect || !styleForm) return;

            const requestedOccasion = card.dataset.occasion;
            const supportedOption = Array.from(occasionSelect.options).find(
                (option) => option.value === requestedOccasion
            );
            occasionSelect.value = supportedOption ? requestedOccasion : 'casual';
            styleForm.scrollIntoView({ behavior: 'smooth', block: 'center' });
            occasionSelect.focus({ preventScroll: true });
        });
    });

    const form = document.querySelector('#style-form');
    if (form) {
        form.addEventListener('submit', (event) => {
            if (!form.reportValidity()) {
                event.preventDefault();
                return;
            }
            const submitButton = form.querySelector('button[type="submit"]');
            if (submitButton) {
                submitButton.classList.add('is-loading');
                submitButton.querySelector('span:first-child').textContent = 'Finding your look…';
            }
        });
    }
})();
