/* The answer snapshot is frozen before any transport, including offline copies. */
(function () {
  "use strict";
  const card = document.querySelector('.quiz-card');
  if (!card || !card.dataset.binding) return;
  const info = JSON.parse(card.dataset.binding);
  const qs = [...card.querySelectorAll('.quiz-question')];
  const $ = sel => card.querySelector(sel);
  const status = $('.quiz-status'), box = $('.quiz-submission'), submit = $('.quiz-submit');
  const draftKey = 'teacher-v2:' + JSON.stringify(info);
  const testing = info.mode === 'assessment';
  const warn = msg => { $('.storage-note').textContent = msg; };
  let state = {flags:{}, attempt:1}, busy = false;
  function fields(q) {return q.querySelectorAll('textarea,input');}
  function flags(q) {
    return state.flags[q.dataset.qid] ||= {hint_used_before_submit:false, solution_seen_before_submit:false};
  }
  function collect(){
    return qs.map(q => {
      const [question_id,part_id] = q.dataset.qid.split('/');
      const value = (q.querySelector('textarea') || q.querySelector('input:checked'))?.value || '';
      return {question_id,part_id,value,attempt:state.attempt,...flags(q)};
    });
  }
  function store(){
    state.rows = collect();
    const n = state.rows.filter(a => a.value.trim()).length;
    $('.quiz-count').textContent='已答 '+n+'/'+qs.length+' 问';
    try {localStorage.setItem(draftKey,JSON.stringify(state));}
    catch (_) {warn('浏览器无法保存草稿，关闭前请复制或导出。');}
  }
  function draw(){
    const locked = !!state.frozen;
    for (const q of qs){
      fields(q).forEach(el => el.disabled = locked);
      const solution = q.querySelector('.quiz-answer');
      if (solution) solution.hidden = testing && !locked;
      const assisted = Object.values(flags(q)).some(Boolean);
      q.querySelector('.aid-status').textContent = assisted ? '已使用帮助' : '';
    }
    $('.retry').hidden = !locked;
    if (submit) {
      submit.disabled = busy || !!state.receipt;
      submit.textContent = state.receipt ? '已交卷' : locked ? '提交已保存的答案' : '提交答案';
    }
    $('.result').hidden = !state.receipt || !info.results;
    if (state.receipt) status.textContent = '已交卷 · 回执 '+state.receipt+'。'+
      (info.events && state.notified ? '已通知老师。' : '请回到对话告诉老师“答好了”。');
    else if (locked) status.textContent = '首份答案已在本页锁定，尚未确认送达。';
    store();
  }
  try {
    const saved = JSON.parse(localStorage.getItem(draftKey));
    if (saved && saved.rows.length === qs.length) {
      state = saved;
      qs.forEach((q,i) => fields(q).forEach(el => {
        if (el.type==='radio') el.checked=el.value===saved.rows[i].value;
        else el.value=saved.rows[i].value;
      }));
    }
  } catch (_) {warn('无法恢复本地草稿，请在离开前复制或导出。');}
  qs.forEach(q => {
    function note(d) {
      if (state.frozen) {
        if (!d.classList.contains('scaffold')) flags(q).solution_seen_before_submit=true;
        else flags(q).hint_used_before_submit=true;
        store(); return;
      }
      flags(q)[d.classList.contains('scaffold')?'hint_used_before_submit':'solution_seen_before_submit']=true;
      draw();
    }
    q.querySelectorAll('details').forEach(d => {
      d.querySelector('summary').addEventListener('click',()=>{if(!d.open)note(d);});
      d.addEventListener('toggle',()=>{if(d.open)note(d);});
    });
    if (!testing) q.addEventListener('change',()=>{
      const opt = q.querySelector('input:checked');
      if (!opt) return;
      const config=JSON.parse(q.dataset.feedback);
      const index = [...q.querySelectorAll('input')].indexOf(opt);
      q.querySelector('.quick').textContent=(config.answer===opt.value?'判断正确，请说出依据。':'再想一步。')+
        (config.feedback?.[index] || config.explanation);
    });
  });
  card.addEventListener('input',()=>{store();box.hidden=true;});
  card.addEventListener('change',store);
  function freeze(){
    if (!state.frozen) {
      const answers = collect();
      if (!answers.some(a=>a.value.trim())) {status.textContent='请至少试答一问。';return;}
      const submission_id = globalThis.crypto?.randomUUID?.() ||
        Date.now().toString(36)+'-'+Math.random().toString(36).slice(2);
      const {events,results,questions,...binding}=info;
      state.frozen={schema:'teacher.skill/answers/v2',...binding,submission_id,answers,
        submitted_at:new Date().toISOString(),course:card.dataset.course,workspace:card.dataset.workspace||'',
        unit:card.dataset.unit,title:card.dataset.title};
      draw();
    }
    return state.frozen;
  }
  function fallback(obj, message){
    box.hidden=false;box.value=JSON.stringify(obj,null,2);box.focus();box.select();status.textContent=message;
  }
  $('.quiz-copy').onclick=async()=>{
    const p=freeze(); if (!p) return;
    try {await navigator.clipboard.writeText(JSON.stringify(p,null,2));
         status.textContent='已复制，粘贴到对话请老师批改。';}
    catch (_) {fallback(p,'剪贴板不可用，请手动复制下方答卷。');}
  };
  $('.download').onclick=()=>{
    const p=freeze(); if (!p) return;
    const a=document.createElement('a');
    a.href=URL.createObjectURL(new Blob([JSON.stringify(p,null,2)],{type:'application/json'}));
    a.download='answers-'+p.submission_id+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);
  };
  $('.retry').onclick=()=>{
    if (busy) return;
    const old=state.flags;
    for (const q of qs) {
      if (q.querySelector('.quiz-answer')?.open) flags(q).solution_seen_before_submit=true;
      q.querySelectorAll('details').forEach(d=>d.open=false);
    }
    state={flags:old,attempt:state.attempt+1};
    box.hidden=true;status.textContent='新的尝试。已保存的首份记录保持原样。';draw();
  };
  $('.clear').onclick=()=>{
    if (busy || !confirm('清空本页草稿？已交卷的记录将保留。')) return;
    try {localStorage.removeItem(draftKey);} catch(_){}
    state={flags:state.flags,attempt:state.attempt+1};
    card.querySelector('form').reset();box.hidden=true;box.value='';status.textContent='已清空作答内容。';
    qs.forEach(q=>q.querySelectorAll('details').forEach(d=>d.open=false));
    draw();
  };
  const marker=location.pathname.indexOf('/teacher/');
  const api=marker>=0?location.pathname.slice(0,marker)+'/teacher/api/':'/api/';
  async function request(path, body) {
    if(location.protocol==='file:') throw Error('离线');
    const r=await fetch(api+path,{method:'POST',headers:{'Content-Type':'application/json'},
      credentials:'same-origin',body:JSON.stringify(body),signal:AbortSignal.timeout(9000)});
    if(!r.ok) throw Error('HTTP '+r.status);
    const response=await r.json();
    if(response.ok!==true) throw Error('未取得有效回执');
    return response;
  }
  if(submit) submit.onclick=async()=>{
    const p=freeze(); if (!p || busy) return;
    busy=true;draw();status.textContent='正在交卷…';
    try {
      const legacy = marker>=0 && card.dataset.transport==='v1';
      const body=legacy?{...p,schema:'teacher.skill/answers/v1',answers:p.answers.map(a=>({
        id:a.question_id+'/'+a.part_id,value:a.value}))}:p;
      const r=await request('answers',body);
      if(!legacy && !r.submission_id) throw Error('缺少回执编号');
      state.receipt=r.submission_id||'旧版插件，帮助情况未知';
      state.notified=r.notified===true;
      busy=false;draw();
    } catch(e) {
      busy=false;draw();fallback(p,'尚未确认交卷（'+e.message+'）。可重试同一份，或手动复制。');
    }
  };
  $('.result').onclick=async()=>{
    try {
      const r=await request('results',{submission_id:state.receipt,course_id:info.course_id,
        workspace_id:info.workspace_id});
      status.textContent=r.feedback||'等待批改。';
      if(r.next){
        status.textContent+='\n下一步 · '+r.next.reason;
        if(r.next.href && /^[\w\u4e00-\u9fff.-]+\.html$/.test(r.next.href)){
          const link=document.createElement('a');link.href=r.next.href;link.textContent=' 打开下一步 →';status.append(link);
        }
      }
    }catch(_){status.textContent='暂时无法获取批改，请带回执回到对话。';}
  };
  if(info.questions && marker>=0){
    const dialog=document.querySelector('#ask-box'), output=dialog.querySelector('[role=status]');
    const send=document.createElement('button');
    send.type='button';send.className='btn';send.textContent='发给当前会话';
    dialog.querySelector('#ask-copy').after(send);
    send.onclick=async()=>{
      send.disabled=true;output.textContent='正在发送…';
      try {
        const r=await request('questions',{...info,step:location.hash,text:dialog.querySelector('textarea').value});
        output.textContent=r.answer || '已发送，回到会话查看回复。';
      }catch(_){output.textContent='未确认送达，请复制问题回到对话。';}
      finally{send.disabled=false;}
    };
  }
  if(location.protocol==='file:' && submit) {submit.hidden=true;warn('当前文件离线打开，请复制答卷或导出。');}
  draw();
})();
