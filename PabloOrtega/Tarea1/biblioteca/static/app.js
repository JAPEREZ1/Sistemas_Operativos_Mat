const menu = document.querySelector('#menu-toggle');
menu?.addEventListener('click', () => {
  const expanded = menu.getAttribute('aria-expanded') !== 'true';
  menu.setAttribute('aria-expanded', String(expanded));
  document.body.classList.toggle('menu-open', expanded);
});

const dialog = document.querySelector('#confirm-dialog');
let pendingForm = null;
document.querySelectorAll('form[data-confirm]').forEach((form) => {
  form.addEventListener('submit', (event) => {
    if (form.dataset.confirmed === 'yes') return;
    event.preventDefault();
    pendingForm = form;
    document.querySelector('#confirm-message').textContent = form.dataset.confirm;
    dialog.showModal();
  });
});
document.querySelector('#cancel-delete')?.addEventListener('click', () => dialog.close());
document.querySelector('#confirm-delete')?.addEventListener('click', () => {
  if (!pendingForm) return;
  pendingForm.dataset.confirmed = 'yes';
  dialog.close();
  pendingForm.requestSubmit();
});
