const motionPreference = window.matchMedia("(prefers-reduced-motion: reduce)");
const copy = (window.__JF_I18N || {}).js || {};
const fill = (template, values) => String(template || "").replace(/\{(\w+)\}/g, (match, key) => (values && key in values ? values[key] : match));

document.addEventListener("DOMContentLoaded", () => {
  document.body.classList.add("is-ready");
  initNavigation();
  initVideoMarquee();
  initNoteFilters();
  initReveal();
});

function initNoteFilters() {
  const filters = document.querySelector("[data-note-filters]");
  const grid = document.querySelector(".writing__grid");
  const status = document.querySelector("[data-note-status]");
  const empty = document.querySelector("[data-note-empty]");
  const search = document.getElementById("note-search");
  if (!filters || !grid || !status || !empty) return;
  const cards = [...grid.querySelectorAll("[data-note-category]")];
  if (!cards.length) return;
  const feature = grid.querySelector(".feat");
  const list = grid.querySelector(".writing__list");
  const originalStatus = status.textContent;
  const topics = {
    all: null, research: ["Research"], making: ["AI", "Product"], life: ["Learning", "Life"],
  };
  const buttons = [...filters.querySelectorAll("[data-note-filter]")];
  buttons.forEach((button) => {
    const categories = topics[button.dataset.noteFilter];
    button.hidden = Boolean(categories && !cards.some((card) => categories.includes(card.dataset.noteCategory)));
  });
  let topic = "all";
  const apply = () => {
    const query = (search?.value || "").trim().toLocaleLowerCase();
    buttons.forEach((item) => item.setAttribute("aria-pressed", String(item.dataset.noteFilter === topic)));
    cards.forEach((card) => {
      const categoryMatches = !topics[topic] || topics[topic].includes(card.dataset.noteCategory);
      card.hidden = !categoryMatches || !card.textContent.toLocaleLowerCase().includes(query);
    });
    const visible = cards.filter((card) => !card.hidden);
    const readable = visible.filter((card) => card.matches("a[href]"));
    if (list) list.hidden = ![...list.children].some((card) => !card.hidden);
    grid.dataset.featureHidden = String(!feature || feature.hidden);
    grid.dataset.listHidden = String(!list || list.hidden);
    empty.hidden = visible.length > 0;
    const label = buttons.find((button) => button.dataset.noteFilter === topic)?.textContent.trim() || copy.note_all || "";
    status.textContent = query
      ? fill(copy.search_found, { n: readable.length })
      : topic === "all"
        ? originalStatus
        : fill(copy.note_readable, { label, n: readable.length });
    window.ScrollTrigger?.refresh();
  };
  filters.hidden = cards.length < 2 || buttons.filter((button) => !button.hidden).length < 3;
  buttons.forEach((button) => button.addEventListener("click", () => {
    topic = button.dataset.noteFilter;
    apply();
  }));
  search?.addEventListener("input", apply);
  apply();
}

function initReveal() {
  if (motionPreference.matches || !window.gsap || !window.ScrollTrigger) return;
  gsap.registerPlugin(ScrollTrigger);
  const heroItems = gsap.utils.toArray("#hero [data-reveal]");
  gsap.fromTo(heroItems, { opacity: 0, y: 20 }, {
    opacity: 1, y: 0, duration: 1, ease: "power3.out", stagger: 0.14, delay: 0.25,
  });
  ["about", "writing", "shoot", "build", "contact"].forEach((id) => {
    const section = document.getElementById(id);
    const items = section?.querySelectorAll("[data-reveal]");
    if (!items?.length) return;
    gsap.fromTo(items, { opacity: 0, y: 30 }, {
      opacity: 1, y: 0, duration: 1.4, ease: "power3.out", stagger: 0.2,
      scrollTrigger: { trigger: section, start: "top 76%" },
    });
  });
}

function initNavigation() {
  const links = [...document.querySelectorAll('.nav a[href^="#"]')];
  const sections = [...document.querySelectorAll("main > section[id]")];
  const shoot = document.getElementById("shoot");
  const nav = document.getElementById("nav");
  let scheduled = false;
  const sync = () => {
    scheduled = false;
    const line = window.innerHeight * 0.5;
    const current = sections.find((section) => {
      const rect = section.getBoundingClientRect();
      return rect.top <= line && rect.bottom > line;
    });
    links.forEach((link) => {
      const active = Boolean(current && link.hash === "#" + current.id);
      link.classList.toggle("is-active", active);
      if (active) link.setAttribute("aria-current", "location");
      else link.removeAttribute("aria-current");
    });
    if (shoot && nav) {
      const rect = shoot.getBoundingClientRect();
      const navLine = nav.getBoundingClientRect().height / 2;
      document.body.classList.toggle("theme-shoot", rect.top <= navLine && rect.bottom >= navLine);
    }
  };
  const schedule = () => {
    if (!scheduled) {
      scheduled = true;
      requestAnimationFrame(sync);
    }
  };
  window.addEventListener("scroll", schedule, { passive: true });
  window.addEventListener("resize", schedule, { passive: true });
  window.addEventListener("hashchange", schedule);
  // Native anchors retain URL fragments, focus, history and browser Back.
  sync();
}

function initVideoMarquee() {
  const root = document.querySelector("[data-vmarquee]");
  const controls = document.querySelector("[data-video-controls]");
  const track = root?.querySelector(".vmarquee__track");
  const set = root?.querySelector("[data-vmarquee-set]");
  if (!root || !track || !set || !controls) return;
  const toggle = controls.querySelector("[data-video-toggle]");
  const previous = controls.querySelector("[data-video-prev]");
  const next = controls.querySelector("[data-video-next]");
  const originals = [...set.children];
  if (!originals.length) return;
  if (originals.length === 1) {
    root.removeAttribute("tabindex");
    return;
  }
  let manual;
  let resizeTimer;

  const markClone = (element) => {
    element.dataset.vmarqueeClone = "";
    element.setAttribute("aria-hidden", "true");
    element.setAttribute("tabindex", "-1");
    element.querySelectorAll("a, button, input, select, textarea, [tabindex]").forEach((item) => {
      item.setAttribute("tabindex", "-1");
    });
    return element;
  };
  const makeLoop = () => {
    root.querySelectorAll("[data-vmarquee-clone]").forEach((item) => item.remove());
    const minWidth = Math.max(window.innerWidth * 1.25, 1200);
    let copies = 0;
    while (set.scrollWidth < minWidth && copies < 32) {
      // Repeat complete groups so the last card is always followed by the first.
      originals.forEach((item) => set.appendChild(markClone(item.cloneNode(true))));
      copies += 1;
    }
    const twin = markClone(set.cloneNode(true));
    twin.removeAttribute("data-vmarquee-set");
    track.appendChild(twin);
  };
  const updateControls = () => {
    toggle.disabled = motionPreference.matches;
    toggle.textContent = motionPreference.matches ? copy.motion_reduced : manual ? copy.motion_play : copy.motion_pause;
    previous.disabled = manual && root.scrollLeft <= 1;
    next.disabled = manual && root.scrollLeft >= root.scrollWidth - root.clientWidth - 1;
  };
  const setManual = (value) => {
    if (manual === value) return;
    const gap = parseFloat(getComputedStyle(set).columnGap) || 20;
    const cycleWidth = originals.reduce((width, item) => width + item.getBoundingClientRect().width + gap, 0);
    const offset = Math.max(0, root.getBoundingClientRect().left - set.getBoundingClientRect().left);
    const position = cycleWidth ? offset % cycleWidth : 0;
    manual = value;
    root.dataset.animated = String(!manual);
    root.scrollLeft = manual ? position : 0;
    if (!manual) makeLoop();
    updateControls();
  };
  const browse = (direction) => {
    setManual(true);
    const distance = originals[0].getBoundingClientRect().width + 20;
    root.scrollBy({ left: distance * direction, behavior: motionPreference.matches ? "auto" : "smooth" });
  };

  controls.hidden = false;
  toggle.addEventListener("click", () => setManual(!manual));
  previous.addEventListener("click", () => browse(-1));
  next.addEventListener("click", () => browse(1));
  root.addEventListener("scroll", updateControls, { passive: true });
  root.addEventListener("pointerdown", (event) => {
    if (event.pointerType === "touch") setManual(true);
  }, { passive: true });
  root.addEventListener("focusin", (event) => {
    setManual(true);
    if (event.target !== root) event.target.scrollIntoView({ block: "nearest", inline: "nearest" });
  });
  root.addEventListener("keydown", (event) => {
    if (!["ArrowLeft", "ArrowRight", "Home", "End"].includes(event.key)) return;
    event.preventDefault();
    if (event.key.startsWith("Arrow")) browse(event.key === "ArrowRight" ? 1 : -1);
    else {
      setManual(true);
      root.scrollTo({ left: event.key === "Home" ? 0 : root.scrollWidth, behavior: "auto" });
    }
  });
  motionPreference.addEventListener("change", () => {
    if (motionPreference.matches) setManual(true);
    updateControls();
  });
  window.addEventListener("resize", () => {
    clearTimeout(resizeTimer);
    resizeTimer = setTimeout(() => {
      if (!manual) makeLoop();
      updateControls();
    }, 180);
  }, { passive: true });
  setManual(motionPreference.matches || window.matchMedia("(pointer: coarse)").matches);
}

