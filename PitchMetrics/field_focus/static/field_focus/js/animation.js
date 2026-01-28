// Mobile menu toggle
const burger = document.querySelector('.burger');
const navLinks = document.querySelector('.nav-links');

burger.addEventListener('click', () => {
    navLinks.classList.toggle('active');
    burger.classList.toggle('toggle');
});

// Scroll animations
const animateElements = document.querySelectorAll('.animate-fade-in, .animate-pop-in, .animate-slide-in');

const observer = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
        if (entry.isIntersecting) {
            entry.target.style.opacity = 1;
            entry.target.style.transform = 'translate(0) scale(1)';
        }
    });
}, { threshold: 0.1 });

animateElements.forEach(element => {
    observer.observe(element);
});

// Smooth scrolling for anchor links
document.querySelectorAll('a[href^="#"]').forEach(anchor => {
    anchor.addEventListener('click', function(e) {
        e.preventDefault();
        document.querySelector(this.getAttribute('href')).scrollIntoView({
            behavior: 'smooth'
        });
    });
});

// Players View Filtering
document.addEventListener('DOMContentLoaded', function() {
    // Position filter
    const positionFilter = document.getElementById('position-filter');
    const sortFilter = document.getElementById('sort-filter');
    const playerCards = document.querySelectorAll('.player-card');
    
    positionFilter.addEventListener('change', filterPlayers);
    sortFilter.addEventListener('change', sortPlayers);
    
    function filterPlayers() {
        const selectedPosition = positionFilter.value;
        
        playerCards.forEach(card => {
            if (selectedPosition === 'all' || card.dataset.position === selectedPosition) {
                card.style.display = 'block';
            } else {
                card.style.display = 'none';
            }
        });
    }
    
    function sortPlayers() {
        const sortBy = sortFilter.value;
        const container = document.querySelector('.players-grid');
        const cards = Array.from(document.querySelectorAll('.player-card'));
        
        cards.sort((a, b) => {
            if (sortBy === 'name') {
                return a.querySelector('h3').textContent.localeCompare(b.querySelector('h3').textContent);
            } else {
                const aValue = parseInt(a.querySelector(`.${sortBy} .stat-value`).textContent);
                const bValue = parseInt(b.querySelector(`.${sortBy} .stat-value`).textContent);
                return bValue - aValue; // Descending order
            }
        });
        
        // Re-append sorted cards
        cards.forEach(card => container.appendChild(card));
    }
    
    // Match view filtering
    const seasonFilter = document.getElementById('season-filter');
    const competitionFilter = document.getElementById('competition-filter');
    const matchItems = document.querySelectorAll('.match-item');
    
    seasonFilter.addEventListener('change', filterMatches);
    competitionFilter.addEventListener('change', filterMatches);
    
    function filterMatches() {
        // Implement match filtering logic here
        console.log('Filtering matches...');
    }
});