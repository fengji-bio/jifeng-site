/* The gallery enhances real image links; the couple project remains an external link. */
(() => {
  const gallery = document.querySelector('[data-photo-gallery]');
  if (!gallery) return;
  const copy = (window.__JF_I18N || {}).gallery || {};
  const fill = (template, values) => String(template || '').replace(/\{(\w+)\}/g, (match, key) => (values && key in values ? values[key] : match));
  const filters = [...gallery.querySelectorAll('[data-photo-filter]')];
  const photos = [...gallery.querySelectorAll('.gallery-photo')];
  const grid = gallery.querySelector('.photo-grid');
  const empty = gallery.querySelector('[data-photo-empty]');
  const status = gallery.querySelector('[data-photo-status]');
  const viewer = document.querySelector('[data-photo-viewer]');
  let selected = '';
  let current = 0;
  let opener;
  const defaults = photos.some(photo => photo.dataset.photoFeatured === 'true') ? 'featured' : 'all';
  const visibleImages = () => photos.filter(photo => !photo.hidden && photo.querySelector('[data-photo-open]'));

  function select(identifier, updateAddress = false, announce = true) {
    const filter = filters.find(item => item.dataset.photoFilter === identifier)
      || filters.find(item => item.dataset.photoFilter === defaults);
    if (!filter) return;
    selected = filter.dataset.photoFilter;
    let count = 0;
    photos.forEach(photo => {
      photo.hidden = !(selected === 'all' || (selected === 'featured' ? photo.dataset.photoFeatured === 'true' : photo.dataset.photoCollection === selected));
      if (!photo.hidden) count++;
    });
    filters.forEach(item => item === filter ? item.setAttribute('aria-current', 'true') : item.removeAttribute('aria-current'));
    gallery.querySelector('[data-photo-view-title]').textContent = filter.dataset.viewTitle;
    gallery.querySelector('[data-photo-view-count]').textContent = fill(copy.count, { n: count });
    gallery.querySelector('[data-photo-view-description]').textContent = filter.dataset.viewDescription;
    grid.dataset.count = String(count);
    empty.hidden = count > 0;
    gallery.querySelector('[data-photo-empty-copy]').textContent = selected === 'featured'
      ? copy.pending_featured : copy.pending_collection;
    gallery.querySelector('[data-photo-reset]').hidden = photos.length === 0 || selected === 'all';
    if (announce) status.textContent = count
      ? fill(copy.status, { title: filter.dataset.viewTitle, n: count })
      : filter.dataset.viewTitle + ' · ' + copy.status_pending;
    if (updateAddress) {
      const url = new URL(location.href);
      url.searchParams.set('album', selected);
      url.hash = 'shoot';
      history.pushState(null, '', url);
    }
  }
  filters.forEach(filter => filter.addEventListener('click', event => {
    if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    select(filter.dataset.photoFilter, selected !== filter.dataset.photoFilter);
    if (window.matchMedia('(max-width: 860px)').matches) {
      const stage = gallery.querySelector('.photo-gallery__stage');
      stage.focus({ preventScroll: true });
      stage.scrollIntoView({ block: 'start', behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'instant' : 'smooth' });
    }
  }));
  gallery.querySelector('[data-photo-reset]').addEventListener('click', event => {
    if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    select('all', selected !== 'all');
    gallery.querySelector('.photo-gallery__stage').focus({ preventScroll: true });
  });
  window.addEventListener('popstate', () => select(new URL(location.href).searchParams.get('album') || defaults));
  select(new URL(location.href).searchParams.get('album') || defaults, false, false);

  if (!viewer || typeof viewer.showModal !== 'function') return;
  const image = viewer.querySelector('[data-viewer-image]');
  const error = viewer.querySelector('[data-viewer-error]');
  const prev = viewer.querySelector('[data-viewer-prev]');
  const next = viewer.querySelector('[data-viewer-next]');
  function show(index) {
    const items = visibleImages();
    if (!items.length) return;
    current = Math.max(0, Math.min(items.length - 1, index));
    const photo = items[current];
    const anchor = photo.querySelector('[data-photo-open]');
    const title = photo.querySelector('h4').textContent;
    error.hidden = true;
    image.alt = photo.querySelector('img').alt;
    image.src = anchor.href;
    viewer.querySelector('[data-viewer-title]').textContent = title;
    viewer.querySelector('[data-viewer-caption]').textContent = [
      [...photo.querySelectorAll('.gallery-photo__meta > *')].map(item => item.textContent).join(' · '),
      photo.querySelector('.gallery-photo__summary').textContent,
    ].filter(Boolean).join(' — ');
    viewer.querySelector('[data-viewer-original]').href = anchor.href;
    viewer.querySelector('[data-viewer-count]').textContent = `${current + 1} / ${items.length}`;
    viewer.querySelector('[data-viewer-status]').textContent = fill(copy.viewer_status, { i: current + 1, n: items.length, title });
    prev.disabled = current === 0;
    next.disabled = current === items.length - 1;
    prev.hidden = next.hidden = items.length < 2;
  }
  photos.forEach(photo => photo.querySelector('[data-photo-open]')?.addEventListener('click', event => {
    if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    opener = event.currentTarget;
    show(visibleImages().indexOf(photo));
    viewer.showModal();
    document.body.classList.add('photo-viewer-open');
    viewer.querySelector('[data-viewer-close]').focus();
  }));
  image.addEventListener('error', () => { error.hidden = false; });
  viewer.querySelector('[data-viewer-close]').addEventListener('click', () => viewer.close());
  prev.addEventListener('click', () => show(current - 1));
  next.addEventListener('click', () => show(current + 1));
  viewer.addEventListener('keydown', event => {
    if (event.key === 'ArrowLeft' || event.key === 'ArrowRight') {
      event.preventDefault();
      show(current + (event.key === 'ArrowLeft' ? -1 : 1));
    }
  });
  viewer.addEventListener('click', event => {
    const rect = viewer.getBoundingClientRect();
    if (event.target === viewer && (event.clientX < rect.left || event.clientX > rect.right || event.clientY < rect.top || event.clientY > rect.bottom)) viewer.close();
  });
  viewer.addEventListener('close', () => {
    document.body.classList.remove('photo-viewer-open');
    opener?.focus({ preventScroll: true });
  });
})();
