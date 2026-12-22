const all = selector => [...document.querySelectorAll(selector)];
function theme(mode) {
  document.documentElement.dataset.theme = localStorage.fitTheme = mode;
  el('theme').textContent = mode === 'dark' ? 'Light mode' : 'Dark mode';
}
theme(localStorage.fitTheme || 'light');
el('theme').onclick = () => theme(localStorage.fitTheme === 'dark' ? 'light' : 'dark');
all('.metric').forEach(button => button.onclick = () => {
  all('.metric').forEach(b=>b.setAttribute('aria-pressed',b===button));
  el('explain').textContent=button.dataset.info;
});
all('.metric')[0]?.click();
all('[data-tab]').forEach(button=>button.onclick=()=>{
  all('[data-tab]').forEach(b=>b.classList.toggle('active',b===button));
  all('.panel').forEach(p=>p.hidden=p.id!==button.dataset.tab);
});
function progress(){
  const n=all('.task input:checked').length;
  el('done').value=n;
  el('completion').textContent=n+' of '+el('done').max+' complete';
}
all('.task input').forEach(box=>box.checked=localStorage.getItem('fit.task.'+box.value)==='1'); if(el('done')) progress();
all('.task input').forEach(box=>box.onchange=()=>{localStorage.setItem('fit.task.'+box.value,box.checked?'1':'0');progress()});
async function post(path,data){
  const result=await fetch(path,{method:'POST',headers:{'Content-Type':'application/json','X-FitLens':'local'},body:JSON.stringify(data)});
  if(!result.ok) throw Error('Refresh the page and analyze again.');
  return result.json();
}
async function historyList(data={}){
  const runs=el('runs');
  if(!el('drawer').open)el('drawer').showModal();
  try{
    const rows=await post('/history',data);
    runs.textContent=rows.length?'':'No saved analyses yet.';
    rows.forEach(r=>{
      const entry=document.createElement('details');
      const heading=document.createElement('summary');
      heading.textContent=r.at+'  ·  '+(r.coverage===null?'N/A':r.coverage+'%')+' skill match';
      const info=document.createElement('p');
      info.textContent='Similarity '+r.similarity+'% · Checklist '+r.readiness+'%\nMatched: '+(r.matched.join(', ')||'None')+'\nMissing: '+(r.missing.join(', ')||'None');
      const del=document.createElement('button');
      del.textContent='Delete entry';
      del.onclick=()=>historyList({delete:r.id});
      entry.append(heading,info,del);runs.append(entry);
    });
  }catch(e){runs.textContent=e.message}
}
el('history').onclick=()=>historyList();
if(el('save')){
 el('save').onclick=async()=>{
   el('save').disabled=true;
   try{await post('/history',{save:token});el('save').textContent='Saved ✓'}
   catch(e){el('status').textContent=e.message;el('save').disabled=false}
 };
 el('coach').onclick=async()=>{
   el('coach').disabled=true;el('advice').textContent='Generating locally…';
   try{el('advice').textContent=(await post('/coach',{token,model:el('model').value,task:el('mode').value})).text}
   catch(e){el('advice').textContent=e.message}
   finally{el('coach').disabled=false}
 };
}
async function refreshModels(){
  const status=el('modelStatus');
  status.textContent='Checking Ollama…';
  try{
    const data=await post('/models',{});
    status.textContent=data.models.length?'Ready · '+data.models.join(', '):
      data.online?'Ollama is running. Download a supported model below.':'Ollama is not responding. Open it and check again.';
    if(el('model')){
      el('model').replaceChildren(...data.models.map(name=>new Option(name,name)));
      if(!data.models.length)el('model').add(new Option('No compatible model',''));
      el('coach').disabled=!data.models.length;
      el('connected').textContent=status.textContent;
    }
  }catch(e){status.textContent=e.message}
}
el('setup').onclick=()=>{el('settings').showModal();refreshModels()};
el('refresh').onclick=refreshModels;
if(el('connect')){
 el('connect').onclick=el('setup').onclick;
 el('coach').disabled=true;
 refreshModels();
}
