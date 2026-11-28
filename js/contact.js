/* The mail link is always usable; copying is an optional, local browser action. */
(() => {
  const contact = document.querySelector('[data-email-contact]');
  const address = contact?.querySelector('[data-email-address]');
  const button = contact?.querySelector('[data-copy-email]');
  const feedback = contact?.querySelector('[data-email-feedback]');
  if (!address || !button || !feedback) return;
  let busy = false;

  function selectAddress() {
    try {
      const selection = window.getSelection();
      if (!selection) throw new Error('Selection unavailable');
      const range = document.createRange();
      range.selectNodeContents(address);
      selection.removeAllRanges();
      selection.addRange(range);
      feedback.textContent = '自动复制不可用，已选中邮箱，请手动复制。';
    } catch (_) {
      feedback.textContent = '自动复制不可用，请长按或选中邮箱手动复制。';
    }
  }

  button.hidden = false;
  button.addEventListener('click', async () => {
    if (busy) return;
    busy = true;
    button.setAttribute('aria-busy', 'true');
    feedback.textContent = '正在复制邮箱…';
    try {
      if (!navigator.clipboard?.writeText) { selectAddress(); return; }
      await navigator.clipboard.writeText(address.textContent.trim());
      feedback.textContent = '邮箱已复制，可以粘贴到你的邮件应用。';
    } catch (_) {
      selectAddress();
    } finally {
      busy = false;
      button.removeAttribute('aria-busy');
    }
  });
})();
