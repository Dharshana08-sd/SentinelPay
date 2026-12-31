document.addEventListener('click', e => {
  const o = e.target.closest('[data-open]');
  if (o) document.getElementById(o.dataset.open).showModal();
  if (e.target.closest('[data-close]')) e.target.closest('dialog').close();
});
// confirm deletes, block double submits, show loading
document.addEventListener('submit', e => {
  const f = e.target;
  if (f.dataset.busy || (f.dataset.confirm && !confirm(f.dataset.confirm))) return e.preventDefault();
  if (f.method !== 'post') return;
  f.dataset.busy = 1;
  document.getElementById('loading').hidden = false;
});
// show only the account fields the transaction type needs
const type = document.getElementById('type');
if (type) {
  const sync = () => [['src', 'DEPOSIT'], ['dst', 'WITHDRAWAL']].forEach(([id, hideFor]) => {
    const el = document.getElementById(id);
    el.hidden = el.disabled = type.value === hideFor;
  });
  type.addEventListener('change', sync); sync();
}
