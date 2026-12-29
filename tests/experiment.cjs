const assert = require('node:assert/strict');
const fs = require('node:fs'), vm = require('node:vm'), path = require('node:path');
const program = fs.readFileSync(path.join(__dirname,'../scripts/ui/experiment.js'),'utf8');
function lab(n) {
  const panels = Array.from({length:n}, (_,i) => ({dataset:{label:'情境'+i}}));
  const map = Object.fromEntries(['input','.case-prev','.case-next','.case-tools'].map(name =>
    [name,{hidden:true,addEventListener(key,fn){this[key]=fn;},setAttribute(key,v){this[key]=v;}}]));
  return {map,panels,querySelector:k=>map[k],querySelectorAll:k=>k==='.case-panel'?panels:[]};
}
const a=lab(6), b=lab(2);
vm.runInNewContext(program,{document:{querySelectorAll:s=>s==='.experiment'?[a,b]:[]}});
assert.equal(a.map['.case-tools'].hidden,false);
assert.equal(a.map['.case-prev'].disabled,true);
a.map['.case-next'].click();
assert.equal(a.map.input['aria-valuetext'],'情境1');
assert.equal(b.panels[0].hidden,false);
a.map.input.value='5'; a.map.input.input();
assert.equal(a.panels.filter(p=>!p.hidden).length,1);
assert.equal(a.panels[5].hidden,false); assert(a.map['.case-next'].disabled);
a.map['.case-prev'].click(); assert.equal(a.map.input.value,'4');
console.log('PASS  slider, keyboard input event, navigation, aria labels and isolated experiments');
