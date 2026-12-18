/* ==========================================================================
   TEXVISION – Interactive Frontend & GSAP Motion Controller
   ========================================================================== */

document.addEventListener("DOMContentLoaded", () => {
  const prefersReducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  // 1. Collapsible Sidebar & Mobile Drawer
  const sidebar = document.getElementById("tvSidebar");
  const sidebarToggle = document.getElementById("tvSidebarToggle");
  const mobileToggle = document.getElementById("tvMobileSidebarToggle");

  if (sidebar && sidebarToggle) {
    if (localStorage.getItem("tv_sidebar_collapsed") === "1") {
      sidebar.classList.add("collapsed");
    }
    sidebarToggle.addEventListener("click", () => {
      sidebar.classList.toggle("collapsed");
      localStorage.setItem("tv_sidebar_collapsed", sidebar.classList.contains("collapsed") ? "1" : "0");
    });
  }

  if (sidebar && mobileToggle) {
    mobileToggle.addEventListener("click", () => {
      sidebar.classList.toggle("mobile-open");
    });
  }

  // 2. GSAP Animations (respecting prefers-reduced-motion)
  if (!prefersReducedMotion && typeof gsap !== "undefined") {
    if (typeof ScrollTrigger !== "undefined") {
      gsap.registerPlugin(ScrollTrigger);
    }

    // Hero entrance & subtle background zoom
    const heroBg = document.querySelector(".tv-hero-bg");
    if (heroBg) {
      gsap.fromTo(
        heroBg,
        { scale: 1.09 },
        { scale: 1.0, duration: 14, ease: "power1.out" }
      );
    }

    const heroItems = document.querySelectorAll(".tv-hero-animate");
    if (heroItems.length) {
      gsap.from(heroItems, {
        y: 26,
        opacity: 0,
        duration: 0.85,
        stagger: 0.14,
        ease: "power2.out",
      });
    }

    // Scroll-triggered reveals
    document.querySelectorAll(".tv-reveal").forEach((el) => {
      gsap.from(el, {
        y: 22,
        opacity: 0,
        duration: 0.65,
        ease: "power2.out",
        scrollTrigger: typeof ScrollTrigger !== "undefined"
          ? { trigger: el, start: "top 86%", once: true }
          : undefined,
      });
    });

    // Animated statistics counters
    document.querySelectorAll("[data-countup]").forEach((el) => {
      const target = parseFloat(el.getAttribute("data-countup") || "0");
      const suffix = el.getAttribute("data-suffix") || "";
      const decimals = (el.getAttribute("data-decimals") || "0") * 1;
      const obj = { val: 0 };
      gsap.to(obj, {
        val: target,
        duration: 1.2,
        ease: "power2.out",
        onUpdate: () => {
          el.textContent = obj.val.toFixed(decimals) + suffix;
        },
        scrollTrigger: typeof ScrollTrigger !== "undefined"
          ? { trigger: el, start: "top 90%", once: true }
          : undefined,
      });
    });

    // Classification result cards stagger
    const resCards = document.querySelectorAll(".tv-result-animate");
    if (resCards.length) {
      gsap.from(resCards, {
        y: 16,
        opacity: 0,
        duration: 0.55,
        stagger: 0.08,
        ease: "power2.out",
      });
    }
  }

  // 3. Drag-and-drop Upload Preview & Loading Overlay
  document.querySelectorAll("[data-dropzone]").forEach((zone) => {
    const inputId = zone.getAttribute("data-input-id");
    const previewId = zone.getAttribute("data-preview-id");
    const metaId = zone.getAttribute("data-meta-id");
    const input = document.getElementById(inputId);
    const preview = document.getElementById(previewId);
    const metaEl = metaId ? document.getElementById(metaId) : null;

    if (!input) return;

    const showPreview = (file) => {
      if (!file) return;
      const validTypes = ["image/jpeg", "image/png", "image/webp"];
      if (!validTypes.includes(file.type)) {
        if (metaEl) metaEl.textContent = "Unsupported format. Choose JPG, JPEG, PNG, or WEBP.";
        return;
      }
      const reader = new FileReader();
      reader.onload = (e) => {
        if (preview) {
          preview.src = e.target.result;
          preview.classList.remove("d-none");
        }
        if (metaEl) {
          const kb = (file.size / 1024).toFixed(1);
          metaEl.textContent = `${file.name} (${kb} KB)`;
        }
      };
      reader.readAsDataURL(file);
    };

    zone.addEventListener("click", () => input.click());
    zone.addEventListener("dragover", (e) => {
      e.preventDefault();
      zone.classList.add("dragover");
    });
    zone.addEventListener("dragleave", () => zone.classList.remove("dragover"));
    zone.addEventListener("drop", (e) => {
      e.preventDefault();
      zone.classList.remove("dragover");
      if (e.dataTransfer.files.length) {
        input.files = e.dataTransfer.files;
        showPreview(e.dataTransfer.files[0]);
      }
    });
    input.addEventListener("change", () => {
      if (input.files.length) showPreview(input.files[0]);
    });
  });

  // Loading indicator on ML form submission
  const overlay = document.getElementById("tvLoadingOverlay");
  document.querySelectorAll("form[data-show-loading]").forEach((form) => {
    form.addEventListener("submit", () => {
      if (overlay) overlay.classList.add("active");
    });
  });
});
