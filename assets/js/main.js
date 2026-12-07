document.addEventListener("DOMContentLoaded", function () {
  // Mark current page link as active
  const currentPage = window.location.pathname.split("/").pop() || "index.html";
  // Pages that belong under a top-level section
  const sectionOf = { "orbil-ai.html": "research.html" };
  const activePage = sectionOf[currentPage] || currentPage;
  const navLinks = document.querySelectorAll("nav ul a");
  navLinks.forEach(function (link) {
    var href = link.getAttribute("href");
    if (href === activePage || (activePage === "" && href === "index.html")) {
      link.classList.add("active");
      link.setAttribute("aria-current", "page");
    } else {
      link.classList.remove("active");
      link.removeAttribute("aria-current");
    }
  });

  // Mobile menu toggle
  var menuToggle = document.querySelector(".menu-toggle");
  var navMenu = document.querySelector("nav ul");
  if (menuToggle && navMenu) {
    menuToggle.addEventListener("click", function () {
      menuToggle.classList.toggle("active");
      var isOpen = navMenu.classList.toggle("open");
      menuToggle.setAttribute("aria-expanded", isOpen ? "true" : "false");
    });
    // Close menu when a link is clicked
    navMenu.querySelectorAll("a").forEach(function (link) {
      link.addEventListener("click", function () {
        menuToggle.classList.remove("active");
        navMenu.classList.remove("open");
        menuToggle.setAttribute("aria-expanded", "false");
      });
    });
  }

  // Smooth scroll for in-page links; also moves keyboard focus to the target
  document.querySelectorAll('a[href^="#"]').forEach(function (anchor) {
    anchor.addEventListener("click", function (e) {
      var href = this.getAttribute("href");
      if (href === "#" || this.hasAttribute("data-toggle")) return;
      var target = document.querySelector(href);
      if (!target) return;
      e.preventDefault();
      var reduce = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
      target.scrollIntoView({ behavior: reduce ? "auto" : "smooth" });
      if (!target.hasAttribute("tabindex")) target.setAttribute("tabindex", "-1");
      target.focus({ preventScroll: true });
      if (history.replaceState) history.replaceState(null, "", href);
    });
  });

  // Fade-in animation on scroll
  var observerOptions = {
    threshold: 0.1,
    rootMargin: "0px 0px -40px 0px",
  };

  var observer = new IntersectionObserver(function (entries) {
    entries.forEach(function (entry) {
      if (entry.isIntersecting) {
        entry.target.classList.add("visible");
        observer.unobserve(entry.target);
      }
    });
  }, observerOptions);

  document
    .querySelectorAll(".card, .publication-item, .stat, .student-card, .info-box, .grant-item, .fade-in")
    .forEach(function (el) {
      el.classList.add("fade-in");
      observer.observe(el);
    });
});


/* Justified text only reads well in wide columns: left-align narrow paragraphs */
(function () {
  var MIN = 440;
  function mark() {
    var ps = document.querySelectorAll('main p');
    for (var i = 0; i < ps.length; i++) {
      var p = ps[i];
      p.classList.remove('nj');
      var w = p.getBoundingClientRect().width;
      if (w > 0 && w < MIN && getComputedStyle(p).textAlign === 'justify') p.classList.add('nj');
    }
  }
  var t;
  function later() { clearTimeout(t); t = setTimeout(mark, 150); }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', mark); else mark();
  window.addEventListener('load', mark);
  window.addEventListener('resize', later);
  document.addEventListener('toggle', later, true);
})();
