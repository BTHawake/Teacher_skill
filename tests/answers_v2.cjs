// Node-only behavioral tests. Layout belongs to browser_matrix.html.
const fs=require('node:fs'), vm=require('node:vm'), assert=require('node:assert/strict');
const js=fs.readFileSync(__dirname+'/../scripts/ui/answers.js','utf8');
function el(one={},many={}){
  const events={};
  return {dataset:{},value:'',hidden:false,textContent:'',querySelector:k=>one[k]||null,
    querySelectorAll:k=>many[k]||[],classList:{contains:()=>false},focus(){},select(){},append(){},
    addEventListener(k,fn){(events[k]??=[]).push(fn);},emit(k){(events[k]||[]).forEach(f=>f());}};
}
function setup({disabled=false,protocol='http:',store=new Map(),transport}={}){
  const ui={};
  for(const k of ['quiz-status','quiz-submission','quiz-submit','quiz-count','quiz-copy','retry','storage-note',
    'result','clear','download'])ui['.'+k]=el();
  const qs=[], parts=[];
  for(const name of ['Q1/a','Q1/b']){
    const field=el(),s=el(),h=el(),summary=el();
    const hint=el({summary}),solution=el({summary:s});
    hint.classList.contains=x=>x==='scaffold';
    const q=el({textarea:field,'.quiz-answer':solution,'.aid-status':h},
               {'textarea,input':[field],details:[hint,solution]});
    q.dataset.qid=name; qs.push(q);parts.push({field,solution,summary,s,h});
  }
  const card=el(ui,{'.quiz-question':qs});
  card.dataset={binding:JSON.stringify({mode:'assessment',sheet_revision:1,sheet_id:'x',results:true})};
  const document=el({'.quiz-card':card});
  const localStorage={getItem:k=>store.get(k),setItem:(k,v)=>{if(disabled)throw Error('blocked');store.set(k,v);}};
  vm.runInNewContext(js,{document,localStorage,location:{protocol,pathname:'/example.html'},navigator:{},
                         fetch:transport,AbortSignal,crypto:require('node:crypto').webcrypto});
  return {ui,parts,card};
}
(async()=>{
  const store=new Map(),sent=[];
  let {ui,parts,card}=setup({store});
  assert.equal(parts[0].solution.hidden,true);
  parts[0].field.value='我画了时间线';parts[1].summary.emit('click');card.emit('input');
  assert.equal(parts[1].h.textContent,'已使用帮助');
  const transport=async(url,req)=>{
    sent.push(JSON.parse(req.body));
    if(sent.length===1)throw Error('timeout');
    return {ok:true,json:async()=>({ok:true,submission_id:sent[0].submission_id})};
  };
  ({ui,parts,card}=setup({store,transport}));
  assert.equal(parts[0].field.value,'我画了时间线');
  await ui['.quiz-submit'].onclick();
  assert.match(ui['.quiz-status'].textContent,/尚未确认/);
  assert.equal(parts[0].solution.hidden,false);
  parts[0].s.emit('click');
  await ui['.quiz-submit'].onclick();
  assert.deepEqual(sent[0],sent[1]);assert.equal(sent[0].answers[0].solution_seen_before_submit,false);
  assert.equal(sent[0].answers[1].hint_used_before_submit,true);
  assert.match(ui['.quiz-status'].textContent,/已交卷/);
  assert(!ui['.quiz-status'].textContent.includes(sent[0].submission_id));
  ui['.retry'].onclick();parts[1].field.value='修改';
  await ui['.quiz-copy'].onclick();
  const modified=JSON.parse(ui['.quiz-submission'].value);
  assert.notEqual(modified.submission_id,sent[0].submission_id);
  assert.equal(modified.answers[0].attempt,2);
  assert.equal(modified.answers[0].solution_seen_before_submit,true);
  ({ui,parts}=setup({disabled:true,protocol:'file:'}));
  assert.equal(ui['.quiz-submit'].hidden,true);
  assert.match(ui['.storage-note'].textContent,/无法保存/);
  parts[0].field.value='手动复制';await ui['.quiz-copy'].onclick();
  assert.match(ui['.quiz-status'].textContent,/手动复制/);
  assert.equal(ui['.quiz-submission'].hidden,false);
  console.log('PASS  v2 hints, restore, timeout, stable retry, reveal, new attempt, offline, storage & clipboard');
})().catch(e=>{console.error(e);process.exitCode=1;});
