/* Photo/view controls for the upstream XYF particle portrait. */
(() => {
  const figure = document.querySelector('.portrait[data-kind="cutout"]');
  if (!figure) return;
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
    toggle.textContent = paused ? '开启动效' : '暂停动效';
    toggle.setAttribute('aria-pressed', String(paused));
    toggle.setAttribute('aria-label', paused ? '开启人像粒子动效' : '暂停人像粒子动效');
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
    if (status) status.textContent = view === 'photo' ? '当前展示完整照片。' : engine ? '当前展示粒子人像。' : '当前展示静态人像。';
    showFeedback(view === 'cutout' && !engine ? '粒子效果暂时不可用，先展示静态人像。' : '');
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
    showFeedback('人像加载中，先展示完整照片。');
    if (loadState === 'loading') return;
    loadState = 'loading';
    cutoutButton?.setAttribute('aria-busy', 'true');
    if (cutoutButton) cutoutButton.textContent = '加载中…';

    const cleanup = () => {
      clearTimeout(timeout);
      image.removeEventListener('load', loaded);
      image.removeEventListener('error', failed);
      cutoutButton?.removeAttribute('aria-busy');
      if (cutoutButton) cutoutButton.textContent = '粒子人像';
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
      if (wantedView === 'cutout') showFeedback('人像暂时未能加载，可以查看完整照片或重试。', true);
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
  if (figure.dataset.defaultView === 'cutout') loadCutout();
})();
