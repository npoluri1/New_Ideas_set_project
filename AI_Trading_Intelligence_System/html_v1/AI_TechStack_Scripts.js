// AUTO-DOCUMENTATION: logical comments: html_v1/AI_TechStack_Scripts.js
// Purpose: Explain the module's responsibility without changing runtime behavior.
// Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
// ===== AI TechStack Interactive Scripts =====

// 3D Card Tilt Effect
document.addEventListener('DOMContentLoaded', () => {
  // Mouse tilt for 3D cards
  document.querySelectorAll('.card-3d').forEach(card => {
    card.addEventListener('mousemove', e => {
      const rect = card.getBoundingClientRect();
      const x = e.clientX - rect.left;
      const y = e.clientY - rect.top;
      const centerX = rect.width / 2;
      const centerY = rect.height / 2;
      const rotateX = (y - centerY) / 20;
      const rotateY = (centerX - x) / 20;
      card.style.transform = `perspective(1000px) rotateX(${rotateX}deg) rotateY(${rotateY}deg) translateY(-5px)`;
    });
    card.addEventListener('mouseleave', () => {
      card.style.transform = 'perspective(1000px) rotateX(0) rotateY(0) translateY(0)';
    });
  });

  // Animate counters
  document.querySelectorAll('[data-count]').forEach(el => {
    const target = parseInt(el.dataset.count);
    const duration = 2000;
    const start = performance.now();
    const animate = now => {
      const progress = Math.min((now - start) / duration, 1);
      const eased = 1 - Math.pow(1 - progress, 3);
      el.textContent = Math.floor(target * eased);
      if (progress < 1) requestAnimationFrame(animate);
    };
    requestAnimationFrame(animate);
  });

  // Intersection observer for scroll animations
  const observer = new IntersectionObserver(entries => {
    entries.forEach(entry => {
      if (entry.isIntersecting) {
        entry.target.classList.add('animate-in');
        observer.unobserve(entry.target);
      }
    });
  }, { threshold: 0.1 });

  document.querySelectorAll('.card-3d, .arch-diagram, .metric-card, table').forEach(el => {
    observer.observe(el);
  });

  // Table row hover glow
  document.querySelectorAll('tr').forEach(row => {
    row.addEventListener('mouseenter', () => {
      row.style.background = 'rgba(79,195,247,0.04)';
    });
    row.addEventListener('mouseleave', () => {
      row.style.background = '';
    });
  });

  // Flow arrow animation on hover
  document.querySelectorAll('.flow-node').forEach(node => {
    node.addEventListener('mouseenter', () => {
      const arrow = node.nextElementSibling;
      if (arrow && arrow.classList.contains('flow-arrow')) {
        arrow.style.color = '#00e5ff';
        arrow.style.textShadow = '0 0 10px rgba(0,229,255,0.5)';
      }
    });
  });

  // Smooth scroll for anchor links
  document.querySelectorAll('a[href^="#"]').forEach(anchor => {
    anchor.addEventListener('click', function(e) {
      e.preventDefault();
      document.querySelector(this.getAttribute('href'))?.scrollIntoView({ behavior: 'smooth' });
    });
  });

  console.log('AI TechStack rich visuals loaded');
});
