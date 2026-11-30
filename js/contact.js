/* The mail link is always usable; copying is an optional, local browser action. */
(() => {
  const contact = document.querySelector('[data-email-contact]');
  const address = contact?.querySelector('[data-email-address]');
  const button = contact?.querySelector('[data-copy-email]');
  const feedback = contact?.querySelector('[data-email-feedback]');
  if (!address || !button || !feedback) return;
  const copy = (window.__JF_I18N || {}).js || {};
  let busy = false;

  function selectAddress() {
    try {
      const selection = window.getSelection();
      if (!selection) throw new Error('Selection unavailable');
      const range = document.createRange();
      range.selectNodeContents(address);
      selection.removeAllRanges();
      selection.addRange(range);
      feedback.textContent = copy.copy_fallback_selected;
    } catch (_) {
      feedback.textContent = copy.copy_fallback_manual;
    }
  }

  button.hidden = false;
  button.addEventListener('click', async () => {
    if (busy) return;
    busy = true;
    button.setAttribute('aria-busy', 'true');
    feedback.textContent = copy.copying;
    try {
      if (!navigator.clipboard?.writeText) { selectAddress(); return; }
      await navigator.clipboard.writeText(address.textContent.trim());
      feedback.textContent = copy.copied;
    } catch (_) {
      selectAddress();
    } finally {
      busy = false;
      button.removeAttribute('aria-busy');
    }
  });
})();
