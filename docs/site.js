document.querySelectorAll('.tab').forEach(t => t.onclick = () => {
  document.querySelectorAll('.tab,.pane').forEach(e => e.classList.remove('on'));
  t.classList.add('on'); document.getElementById(t.dataset.t).classList.add('on');
});
document.querySelectorAll('.copy').forEach(b => b.onclick = async () => {
  const txt = b.previousElementSibling.innerText;
  try { await navigator.clipboard.writeText(txt); } catch (e) {
    const r = document.createRange(); r.selectNodeContents(b.previousElementSibling);
    getSelection().removeAllRanges(); getSelection().addRange(r); document.execCommand('copy');
  }
  b.textContent = 'Copied!'; b.classList.add('done');
  setTimeout(() => { b.textContent = 'Copy'; b.classList.remove('done'); }, 1600);
});
