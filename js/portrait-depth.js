/* Photo/view controls for the upstream XYF particle portrait. */
(() => {
  const figure = document.querySelector('.portrait[data-kind="cutout"]');
  if (!figure) return;
  const copy = (window.__JF_I18N || {}).js || {};
  const fill = (template, values) => String(template || '').replace(/\{(\w+)\}/g, (match, key) => (values && key in values ? values[key] : match));
  const image = figure.querySelector('.portrait__img');
  const original = figure.querySelector('.portrait__original');
  const views = figure.querySelector('[data-portrait-views]');
  const viewButtons = [...figure.querySelectorAll('[data-portrait-view]')];
  const status = figure.querySelector('[data-portrait-status]');
  const toggle = figure.querySelector('[data-portrait-motion]');
  const cutoutButton = figure.querySelector('[data-portrait-view="cutout"]');
  const feedback = figure.querySelector('[data-portrait-feedback]');
  const message = figure.querySelector('[data-portrait-message]');
  const retry = figure.querySelector('[data-portrait-retry]');
  const sources = [...figure.querySelectorAll('source[data-srcset]')];
  if (!image || !toggle) return;

  const reduced = window.matchMedia('(prefers-reduced-motion: reduce)');
  let engine = null;
  let paused = false;
  let loadState = 'idle';
  let wantedView = 'photo';
  try { paused = sessionStorage.getItem('jf-portrait-paused') === 'true'; } catch (_) { /* Optional preference. */ }

  function sync() {
    const active = figure.dataset.view === 'cutout';
    engine?.setState({ active, paused });
    toggle.hidden = !engine || reduced.matches || !active;
    toggle.textContent = paused ? copy.portrait_on : copy.portrait_off;
    toggle.setAttribute('aria-pressed', String(paused));
    toggle.setAttribute('aria-label', paused ? copy.portrait_on_aria : copy.portrait_off_aria);
  }

  function showFeedback(text = '', canRetry = false) {
    if (message) message.textContent = text;
    if (feedback) feedback.hidden = !text;
    if (retry) retry.hidden = !canRetry;
  }

  function setView(view) {
    figure.dataset.view = view;
    viewButtons.forEach(button => button.setAttribute('aria-pressed', String(button.dataset.portraitView === view)));
    image.setAttribute('aria-hidden', String(view !== 'cutout'));
    original?.setAttribute('aria-hidden', String(view !== 'photo'));
    if (status) status.textContent = view === 'photo' ? copy.status_photo : engine ? copy.status_cutout : copy.status_static;
    showFeedback(view === 'cutout' && !engine ? copy.cutout_unavailable : '');
    sync();
  }

  function preparePortrait() {
    if (!engine && typeof window.createXYFPortrait === 'function') {
      engine = window.createXYFPortrait(figure, { fit: 'contain', active: false, paused });
    }
  }

  function loadCutout() {
    wantedView = 'cutout';
    if (loadState === 'ready') {
      preparePortrait();
      setView('cutout');
      return;
    }
    showFeedback(copy.loading_photo);
    if (loadState === 'loading') return;
    loadState = 'loading';
    cutoutButton?.setAttribute('aria-busy', 'true');
    if (cutoutButton) cutoutButton.textContent = copy.loading;

    const cleanup = () => {
      clearTimeout(timeout);
      image.removeEventListener('load', loaded);
      image.removeEventListener('error', failed);
      cutoutButton?.removeAttribute('aria-busy');
      if (cutoutButton) cutoutButton.textContent = copy.cutout_label;
    };
    const loaded = () => {
      if (!image.naturalWidth) { failed(); return; }
      cleanup();
      loadState = 'ready';
      preparePortrait();
      showFeedback();
      if (wantedView === 'cutout') setView('cutout');
    };
    const failed = () => {
      cleanup();
      loadState = 'error';
      sources.forEach(source => source.removeAttribute('srcset'));
      image.removeAttribute('src');
      if (wantedView === 'cutout') showFeedback(copy.cutout_failed, true);
    };
    const timeout = setTimeout(failed, 20000);
    image.addEventListener('load', loaded);
    image.addEventListener('error', failed);
    sources.forEach(source => { source.srcset = source.dataset.srcset; });
    image.src = image.dataset.src;
  }

  toggle.addEventListener('click', () => {
    paused = !paused;
    try { sessionStorage.setItem('jf-portrait-paused', String(paused)); } catch (_) { /* Preference stays in this page. */ }
    sync();
  });
  viewButtons.forEach(button => button.addEventListener('click', () => {
    if (button.dataset.portraitView === 'cutout') { loadCutout(); return; }
    wantedView = 'photo';
    setView('photo');
  }));
  retry?.addEventListener('click', () => { cutoutButton?.focus(); loadCutout(); });
  reduced.addEventListener('change', sync);
  image.setAttribute('aria-hidden', 'true');
  if (views) views.hidden = false;
  sync();
  if (figure.dataset.defaultView === 'cutout') {
    let saveData = false;
    try { saveData = !!(navigator.connection && navigator.connection.saveData); } catch (_) { /* Best effort. */ }
    if (saveData) {
      // Data Saver: keep the static photo instead of downloading the particle source.
    } else if ('requestIdleCallback' in window) {
      window.requestIdleCallback(() => loadCutout(), { timeout: 3000 });
    } else {
      window.addEventListener('load', () => loadCutout(), { once: true });
    }
  }
})();
