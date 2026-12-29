
(function () {
  "use strict";
  const all = (root, selector) => Array.from(root.querySelectorAll(selector));
  all(document, '.predict').forEach(box => {
    const choices = all(box, '.pick');
    const result = box.querySelector('.pick-result');
    let errors = 0;
    choices.forEach(button => button.addEventListener('click', () => {
      choices.forEach(el => el.setAttribute('aria-pressed', String(el === button)));
      const correct = button.dataset.right === '1';
      result.className = 'pick-result ' + (correct ? 'right' : 'retry');
      if(!correct) errors++;
      result.textContent = (correct ? '对了。' : '再想一步。') + button.dataset.note +
        (correct ? ' 用自己的话说说，改变哪个条件会让答案不同？' :
          errors>1 ? ' 换一种表示，画出前后两种状态，再试一次。' : '');
    }));
  });
  all(document, '.walk').forEach(box => {
    const panels = all(box, '.walk-panel');
    const back = box.querySelector('.walk-back');
    const more = box.querySelector('.walk-more');
    const pos = box.querySelector('.walk-position');
    let at = 0;
    function display(n) {
      at = n;
      panels.forEach((p, i) => p.hidden = i !== at);
      back.disabled = at === 0;
      more.textContent = at === panels.length - 1 ? '从头推演' : '继续推演 →';
      pos.textContent = (at+1) + ' / ' + panels.length;
    }
    display(0);
    more.addEventListener('click', () => display((at+1) % panels.length));
    back.addEventListener('click', () => display(Math.max(0, at-1)));
  });
  all(document, '.quiz-question').forEach(q => {
    const prompt = q.querySelector('.quiz-prompt').textContent;
    q.setAttribute('role', 'group');
    q.setAttribute('aria-label', prompt);
    const field = q.querySelector('textarea');
    if (field) field.setAttribute('aria-label', prompt);
  });
  const toolMenu = document.querySelector('.tools');
  document.addEventListener('click', e => {
    if (toolMenu && !toolMenu.contains(e.target)) toolMenu.open = false;
  });
  const box = document.querySelector('#ask-box');
  const field = box.querySelector('textarea');
  const status = box.querySelector('[role=status]');
  const drafts = new Map();
  let key = '';
  document.getElementById('ask').addEventListener('click', () => {
    const scope = document.querySelector('.deck-step.active') || document.querySelector('.content');
    const heading = scope.querySelector('h2');
    const question = scope.querySelector('.pick[aria-pressed="true"]');
    const panel = scope.querySelector('.walk-panel:not([hidden]) .calc');
    key = scope.id + (question ? question.innerText : '') + (panel ? panel.textContent : '');
    let lines = ['我在学《' + document.querySelector('h1').textContent + '》' +
      (heading ? '，看到“' + heading.textContent + '”' : '') + '。'];
    if (question) {
      lines.push(question.closest('.predict').querySelector('.challenge').textContent +
        ' 我选了“' + question.querySelector('span').textContent + '”。');
    }
    if (panel) lines.push('推到这一步：' + panel.textContent);
    lines.push('我卡在：');
    field.value = drafts.get(key) || lines.join('\n');
    status.textContent = '';
    box.showModal();
    field.focus();
    field.setSelectionRange(field.value.length, field.value.length);
  });
  field.addEventListener('input', () => {drafts.set(key, field.value); status.textContent = '';});
  document.querySelector('#ask-copy').addEventListener('click', async () => {
    let ok = false;
    try {await navigator.clipboard.writeText(field.value); ok = true;}
    catch (_) {
      field.focus(); field.select();
      try {ok = document.execCommand('copy');} catch (_) {}
    }
    status.textContent = ok ? '已复制，粘贴到对话即可。' : '请手动复制选中的文字。';
  });
  const prior = [];
  window.addEventListener('beforeprint', () => {
    all(document,'details.hint,.lesson-info').forEach(el => {
      if(el.closest('.quiz-question')?.querySelector('.quiz-answer[hidden]')) return;
      prior.push([el,el.open]);el.open=true;
    });
    toolMenu.open = false;
  });
  window.addEventListener('afterprint', () => {
    prior.splice(0).forEach(([el,open]) => el.open = open);
  });
})();
