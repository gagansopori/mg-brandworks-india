const burger = document.getElementById('burger-menu');
const menu = document.getElementById('site-menu');

function setMenu(open) {
    menu.classList.toggle('active', open);
    burger.classList.toggle('active', open);
    burger.setAttribute('aria-expanded', open);
    burger.setAttribute('aria-label', open ? 'Close menu' : 'Open menu');
}

burger.addEventListener('click', () => setMenu(!menu.classList.contains('active')));
document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && menu.classList.contains('active')) {
        setMenu(false);
        burger.focus();
    }
});
