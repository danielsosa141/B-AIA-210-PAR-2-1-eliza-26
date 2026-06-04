const navLinks = document.querySelectoAll('.nav-link a');
const section = document.querySelectorAll('.section');

function updateActivateNav(){
    let current = '';
    section.forEach(section =>{
        const sectionTop = section.offsetTop;
        const sectionHeight = section.clientHeight;
        if (window.scrollY >= (sectionTop -200)) {
            current = section.getAttribute('id');
        }
    });

    navLinks.forEach(link => {
        link.classList.remove('activate');
        if (link.getAttribute('href') === `#${current}`){
            link.classList.add('active');
        }
    });
}

window.addEventListener('scroll', updateActivateNav);

const menuToggle = document.getElementById('menuToggle');
const navLinksContainer = document.getElementById('navLinks');

menuToggle.addEventListener('click', () => {
    navLinksContainer.classList.toggle('active');
});

navLinks.forEach(link => {
    link.addEventListener('click', () =>{
        navLinksContainer.classList.remove('active');
    });
});

document.addEventListener('click', (e) => {
    if (!menuToggle.contains(e.target)&& !navLinksContainer.contains(e.target)) {
        navLinksContainer.classList.remove('active');
    }
});

