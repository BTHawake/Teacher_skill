// Run: node tests/classroom_interactions.cjs examples/deep-lesson.html
// Exercise the lesson's real scripts with minimal DOM fixtures, no browser or server.
const fs = require('node:fs');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const page = fs.readFileSync(process.argv[2], 'utf8');
const script = page.match(/<script>([\s\S]+?)<\/script>/)[1];

function element(one = {}, many = {}, dataset = {}) {
  const handlers = {}, attributes = {}, classes = new Set();
  return {one, many, dataset, attributes, style: {}, value: '', textContent: '',
    classList: { toggle(name, value) {if (value) classes.add(name); else classes.delete(name);},
                 contains(name){return classes.has(name);} },
    querySelector(selector) {return one[selector] || null;},
    querySelectorAll(selector) {return many[selector] || [];},
    getAttribute(key) {return attributes[key];},
    setAttribute(key, value) {attributes[key] = String(value);},
    removeAttribute(key) {delete attributes[key];},
    addEventListener(key, fn) {(handlers[key] ||= []).push(fn);},
    dispatch(key, ev={}) {(handlers[key] || []).forEach(fn => fn(ev));},
    click() {this.dispatch('click', {preventDefault(){}});},
    focus() {}, select() {}, setSelectionRange() {}, showModal() {this.open = true;}
  };
}
const result = element();
const choices = Array.from(page.matchAll(/class="pick" aria-pressed="false" data-right="(\d)" data-note="([^"]+)"/g))
  .slice(0, 3).map(m => element({}, {}, {right:m[1], note:m[2]}));
const predict = element({'.pick-result':result},{'.pick':choices});
const back = element(), more = element(), pos = element();
const panels = Array.from(page.matchAll(/class="walk-panel"/g)).map(() => element());
const walk = element({'.walk-back':back, '.walk-more':more, '.walk-position':pos},{'.walk-panel':panels});
const links = [], steps = [];
for (const m of page.matchAll(/<li><a href="#step-\d+" data-step="\d+">([^<]*)<\/a>/g)) {
  const link = element();
  link.textContent = m[1]; link.parentElement = element(); links.push(link);
  steps.push(element({h2:link}));
}
assert.equal(steps.length, 7);
steps[0].one['.intro-skip'] = element();
const next = element(), prev = element(), menu = element(), counter = element();
menu.add = () => {};
const deck = element({'.deck-next':next, '.deck-prev':prev, '.deck-counter':counter}, {'.deck-step':steps});
deck.setAttribute('data-total', '6');
const status = element(), count = element(), copy = element(), submission = element();
const fields = [element(),element(),element()];
const questions = fields.map((field,i)=>{
  const q = element({textarea:field,'.quiz-prompt':element()}, {}, {qid:'Q'+(i+1)});
  q.setAttribute('data-qid',q.dataset.qid);
  return q;
});
const card = element({'.quiz-count':count,'.quiz-status':status,'.quiz-copy':copy,'.quiz-submission':submission},
    {'.quiz-question':questions}, {course:'计算机组成原理',unit:'4',sheet:'a'});
const ask = element(), prompt = element(), box = element({textarea:prompt,'[role=status]':element()});
const doc = element({'.deck':deck, '.quiz-card':card, '#ask-box':box, '#ask-copy':element(), '.tools':element(),
  '.deck-step.active':steps[3], h1:{textContent:'为什么余数要倒着读？'}},
  {'.deck-toc a[data-step]':links, '.walk':[walk], '.predict':[predict], '.quiz-question':questions});
doc.getElementById = key => ({ask, 'step-menu':menu})[key];
doc.body=element(); doc.documentElement=element();
const store = new Map();
const window = element(); window.scrollTo = () => {};
const ctx = {document:doc,window,location:{hash:'',pathname:'/test/unit-04.html'},
  history:{replaceState(){}},Option:function(){}, navigator:{},
  localStorage:{getItem:k=>store.get(k), setItem:(k,v)=>store.set(k,v)}};
vm.runInNewContext(script,ctx);
assert.equal(counter.textContent,'1 / 6');
assert.ok(prev.disabled && links[0].parentElement.hidden);
choices[0].click(); assert.match(result.textContent,/再想一步/);
choices[1].click(); assert.match(result.textContent,/对了/);
assert.equal(choices[0].attributes['aria-pressed'],'false');
assert.equal(count.textContent,'已答 0/3');
links[3].click();
assert.equal(menu.value,'3');
assert.ok(back.disabled && !panels[0].hidden && panels[1].hidden);
for (let i=1;i<4;i++) {
  more.click();
  assert.deepEqual(panels.map(e=>e.hidden),panels.map((_,j)=>j!==i));
}
assert.equal(pos.textContent,'4 / 4');
more.click(); assert.equal(pos.textContent,'1 / 4');
more.click(); back.click(); assert.ok(back.disabled);
steps[3].one['.walk-panel:not([hidden]) .calc']={textContent:'13 = 2 × 6 + 1'};
ask.click();assert.ok(box.open);assert.match(prompt.value,/13 = 2 × 6/);
menu.value='6';menu.dispatch('change');assert.equal(counter.textContent,'6 / 6');
fields[1].value='用 "10110" 验算\n16+4+2'; card.dispatch('input');
assert.equal(count.textContent,'已答 1/3');
copy.click(); assert.match(submission.value,/Q2: 用 "10110" 验算/);
assert.match(status.textContent,/手动复制/);
next.click();assert.equal(counter.textContent,'1 / 6');
doc.dispatch('keydown',{key:'ArrowRight',target:{tagName:'TEXTAREA'}});
assert.equal(counter.textContent,'1 / 6');
console.log('PASS  navigation, retry, walkthrough, context, draft, copy fallback');
