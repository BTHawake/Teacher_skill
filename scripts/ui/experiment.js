
(function () {
  "use strict";
  document.querySelectorAll('.experiment').forEach(box => {
    const panels = [...box.querySelectorAll('.case-panel')];
    const control = box.querySelector('input');
    const prev = box.querySelector('.case-prev');
    const next = box.querySelector('.case-next');
    function select(n) {
      n = Math.min(panels.length - 1, Math.max(0, n));
      control.value = String(n);
      panels.forEach((panel, i) => { panel.hidden = i !== n; });
      control.setAttribute('aria-valuetext', panels[n].dataset.label);
      prev.disabled = n === 0;
      next.disabled = n === panels.length - 1;
    }
    control.addEventListener('input', () => select(Number(control.value)));
    prev.addEventListener('click', () => select(Number(control.value) - 1));
    next.addEventListener('click', () => select(Number(control.value) + 1));
    select(0);
    box.querySelector('.case-tools').hidden = false;
  });
})();
