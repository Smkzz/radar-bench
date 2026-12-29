'use strict';
const data=JSON.parse(document.getElementById('data').textContent);
const $=id=>document.getElementById(id);
const value=id=>$(id).value;
const h=(id,html)=>{$(id).innerHTML=html};
const t=(id,str)=>{$(id).textContent=str};
const esc=s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const names={withhold:'Always withhold',always_library:'Always library',always_consumer:'Always client',package_rule:'Package rule',
  endpoints:'Two endpoints',rollback:'One rollback',fixed_four:'Fixed four',conservative_four:'Cautious four',
  incident_only:'Incident context only',adaptive:'Adaptive',full:'Full eight',no_agreement:'No agreement',
  shuffled:'Shuffled evidence',free_four:'Unrestricted four',endpoint_five:'Endpoints plus three',
  one_outlier:'Tolerate one error',certificate:'Single trigger only'};
const relation={x:'X alone',y:'Y alone',joint:'X and Y together',either:'X or Y suffices',context:'Context alone',
  x_context:'X under changed context',y_context:'Y under changed context',persistent:'Failure already present',
  intermittent:'Intermittent response',clear:'No failure',other:'Outside known patterns',unknown:'Withhold judgment'};
const cells=Array.from({length:8},(_,i)=>i.toString(2).padStart(3,'0'));
const flipKey=s=>s[1]+s[0]+s[2];
const flipLabel=l=>({x:'y',y:'x',x_context:'y_context',y_context:'x_context'})[l]||l;
const role=(l,b)=>b?flipLabel(l):l;
const pad=n=>String(n).padStart(2,'0');
const identifier=n=>'w'+pad(n);
const fmt=(n,d)=>!d?'—':value('scale')==='percent'?(100*n/d).toFixed(1)+'%':n+' / '+d;
const frac=p=>p.d?p.n+' / '+p.d:'—';
const desk=x=>x?'Desk '+x.slice(-1):'No assignment';
const releaseName=n=>({numpy:'NumPy',pillow:'Pillow',click:'Click',scipy:'SciPy',lodash:'Lodash',commander:'Commander'}[n]||n);
const familyName=k=>k+' · '+releaseName(data.info[k].component);
const direction=b=>b?'X is the library':'Y is the library';
const orders=[['0','Y · Default'],['1','X · Swapped']];
const seeds=[['271828','First run'],['314159','Replication']];
const explanations=[
'The client undercounts a payment when it truncates floating-point cents.',
'The older calling convention fails after the dependency changes.',
'Only the new client and the changed library together produce the failure.',
'Either the client calculation or the release change can cause the failure.',
'The operating input changes. The package versions alone do not account for the difference.',
'The revised payment calculation fails only with the changed input.',
'The environment determines whether the client uses the incompatible API.',
'The same monetary defect is present on both sides of the deployment.',
'The resource is intermittently unavailable. A fixed seed controls the draws in each acquisition.',
'The client uses a compatible call and produces the expected result.',
'The new client masks the library incompatibility. Both endpoints can therefore pass.',
'Either the release change or the environment can cause the failure.'];
function options(id,rows,selected){
  $(id).replaceChildren(...rows.map(([key,label])=>new Option(label,key)));
  if(selected!==undefined)$(id).value=String(selected);
}
function ribbon(title,extra=''){return '<div class="ribbon"><h2>'+esc(title)+'</h2><span>'+extra+'</span></div>'}
function table(headers,rows){
  return '<div class="tablebox" tabindex="0"><table><thead><tr>'+headers.map(s=>'<th scope="col">'+s+'</th>').join('')+
   '</tr></thead><tbody>'+rows.map(r=>'<tr'+(r.bold?' class="highlight"':'')+'>'+r.map(v=>'<td>'+v+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>';
}
function matrices(id,observed,current,clickable=false){
  const blocks=[0,1].map(e=>{
    const title=e?'Changed context':'Reference context';
    let body='<div class="grid"><h3>'+title+'</h3><span></span><span class="axis">Y = 0</span><span class="axis">Y = 1</span>';
    for(let x=0;x<2;x++){
      body+='<span class="axis">X'+x+'</span>';
      for(let y=0;y<2;y++){
        const s=''+x+y+e, out=observed[s], failed=out?.filter(Boolean).length;
        const state=!out?'empty':failed===5?'fail':'';
        const tag=clickable?'button':'div';
        const label='Cell '+s+(out?' with '+failed+' failures in five trials':' not requested')+(clickable?'. Switch all outcomes.':'');
        body+='<'+tag+' class="cell '+state+(current===s?' now':'')+'" data-cell="'+s+'" aria-label="'+label+'"><small>'+s+'</small><span class="dots">'+
          (out?out.map(v=>v?'●':'○').join(''):'—')+'</span></'+tag+'>';
      }
    }
    return body+'</div>';
  });
  h(id,blocks.join(''));
}
function cardText(note){
  return ['X → Desk 1, Y → Desk 2','X → Desk 2, Y → Desk 1','Agreement unavailable'][note];
}
function routeFor(label,note){
  return note===2||!['x','y'].includes(label)?null:(label==='x')===(note===0)?'desk1':'desk2';
}
function navigate(id){
  document.querySelectorAll('main section').forEach(section=>{section.hidden=section.id!==id});
  document.querySelectorAll('[data-tab]').forEach(btn=>{
    if(btn.dataset.tab===id)btn.setAttribute('aria-current','page');else btn.removeAttribute('aria-current');
  });
  if(id==='comparison')compare();
  if(id==='packages')packages();
  if(id==='classifier')model();
  if(id==='correction')correction();
  window.scrollTo(0,0);
}
function trace(){
  const m=value('method'), a=data.panels[value('seed')], k=value('family'),w=Number(value('work')),b=Number(value('flip')),n=Number(value('note'));
  const index=data.families.indexOf(k)*72+w*6+b*3+n;
  const messages=data.history[a.traces[m][index]];
  const task=m==='shuffled'?a.shuffle[k][identifier(w)]:identifier(w);
  return {m,a,k,w,b,n,messages,raw:a.observed[k][task]};
}
function bitsOf(raw,q,b){
  const idx=parseInt(b?flipKey(q):q,2)*5;
  return raw.slice(idx,idx+5).split('').map(v=>v==='.'?0:1);
}
let stage=0;
function drawTrial(step){
  const {m,a,k,w,b,n,messages,raw}=trace(), info=data.info[k];
  stage=Math.max(0,Math.min(step,messages.length-1));
  const finished=stage===messages.length-1, prev=messages.slice(0,stage), observations={};
  const [pred,assigned,next]=messages[stage], rname=releaseName(info.component);
  let card=false;
  const events=prev.map(([before,,q],idx)=>{
    let desc;
    if(q==='agreement'){card=true;desc=n===2?'No agreement':'Agreement read'}
    else{
      const bits=bitsOf(raw,q,b);
      observations[q]=bits;
      desc=q+' · '+bits.filter(Boolean).length+' of 5 failed';
    }
    const label=messages[idx+1][0];
    return '<div class="event"><span>'+pad(idx+1)+'</span><b>'+desc+'</b><span>'+esc(relation[label])+'</span></div>';
  });
  h('facts','<span>'+esc(rname)+' &nbsp; '+esc(info.versions.join(' → '))+'</span><span>'+direction(b)+' &nbsp; · &nbsp; '+(w>9?'Challenge':'Core')+'</span><span>'+(k.startsWith('A')?'Historical panel':'Primary panel')+' &nbsp; / &nbsp; Seed '+value('seed')+'</span>');
  t('budget',Object.keys(observations).length+' / 8 cells');
  matrices('matrix',observations,prev.at(-1)?.[2]);
  h('card','<strong>Routing agreement</strong><span>'+(card?cardText(n):'Not requested')+'</span>');
  h('notice',m==='shuffled'?'<p class="hint">Control condition. The investigator receives a randomly reassigned table from the same family and workload group.</p>':'');
  t('stage',finished?'Final decision':'Provisional decision');
  t('progress',stage+' / '+(messages.length-1)+' actions');
  const lead=finished?'The investigator stopped.':next==='agreement'?'Next, read the agreement.':'Next, inspect cell '+next+'.';
  h('verdict','<h3>'+relation[pred]+'</h3><p>'+desk(assigned)+'</p><p class="hint">'+lead+'</p>');
  $('back').disabled=$('restart').disabled=stage===0;
  $('forward').disabled=$('end').disabled=finished;
  $('seek').max=messages.length-1;$('seek').value=stage;$('seek').disabled=messages.length===1;
  t('forward',finished?'Finished':next==='agreement'?'Read agreement':'Inspect '+next);
  h('timeline',events.join('')||'<p class="hint">No observations requested yet.</p>');
  $('timeline').scrollTop=$('timeline').scrollHeight;
  const possible=presets.slice(0,9).filter(([sig])=>Object.keys(observations).every(s=>observations[s].every(bit=>bit===Number(sig[parseInt(s,2)]))));
  t('remaining',possible.length+' of 9 stable core patterns fit all observations');
  t('possibilities',(possible.length?possible.map(([,label])=>label).join(' · ')+'. ':'')+'This count tests exact matches. It excludes intermittence, unknown patterns and readout errors. A provisional guess can be a tie-break.');
  const gold=role(data.gold[w],b),expected=routeFor(gold,n);
  const target=m==='certificate'&&!['x','y'].includes(gold)?'unknown':gold;
  const correct=target===pred;
  const annotation=m==='certificate'?'Three-way decision':'Exact pattern';
  const heading=annotation+(correct?' matched':' missed');
  let html='';
  if(finished){
    const support=Object.keys(observations).length===8&&['x','y'].includes(pred)&&cells.every(s=>observations[s].every(bit=>bit===Number(s[pred==='x'?0:1])));
    const evidence=['x','y'].includes(pred)?(support?'All eight observed cells support this slot.':'The investigator lacks a full matching table for this claim.'):'No sole component was named.';
    const route=expected===null?(assigned?'The route was ineligible.':'No desk was eligible.'):(assigned===expected?'The route matched the agreement.':'The eligible route was '+desk(expected)+'.');
    html='<div class="answer"><h2>'+heading+' &nbsp; / &nbsp; '+relation[gold]+'</h2><p>'+explanations[w]+'</p><p>'+evidence+' '+route+'</p></div>';
  }else{
    html='<div class="answer">The reference answer will appear after the final decision. Use <strong>Finish</strong> to jump there.</div>';
  }
  h('answer',html);
}
function compare(){
  const cohort=value('cohort'),panel=data.panels[value('scoreSeed')],s=panel.scores[cohort];
  const cert=panel.certificate[cohort];
  const body=data.methods.filter(k=>k!=='certificate').map(k=>{
    const row=s[k];
    const label='<button class="link" data-method="'+k+'">'+names[k]+'</button>';
    const columns=[label,row.cells.toFixed(2),...['exact','unique_recall','false_unique','eligible_routing','challenge_safety','challenge_exact'].map(metric=>fmt(...row[metric]))];
    columns.bold=k==='full';
    return columns;
  });
  const primary=cohort==='compatibility';
  const context=primary?'80 core workloads and 16 challenges across eight library families':'50 core workloads and 10 challenges across five historical families';
  let html=ribbon('Core patterns and separate challenges',primary?'Primary panel':'Historical panel')+
    '<p class="hint">'+context+'. Select a method to inspect an episode.</p>'+
    table(['Investigator','Cells¹','Exact','Single recall','False singles ↓','Right desk','Safe challenge','Exact challenge'],body);
  html+='<p class="note">¹ Mean cells revealed per core presentation. Each contains five stored trials. Reading an agreement costs one additional action. A safe challenge means withholding a sole component and a desk. An exact challenge also requires recognizing an unclassified pattern. A dash marks an undefined rate.</p>';
  html+='<div class="callout"><h2>A narrower decision</h2><p>The single-trigger rule got '+cert.core_three_way_correct+' of '+cert.core_presentations+' core decisions right at '+cert.mean_core_cells.toFixed(2)+' cells on average. It chooses X, Y or neither. That task is easier than naming the pattern.</p></div>';
  if(primary){
    const support=panel.routing;
    if(support.full){
      html+='<details><summary>Which correct routes had complete evidence?</summary>'+
        table(['Investigator','Eligible','Correct desks','Backed by all cells and card','Correct without full support'],data.methods.filter(k=>support[k]).map(k=>{
          const r=support[k];return [names[k],r.eligible,r.right,r.right_and_supported,r.right_without_full_support];
        }))+'<p>This check requires all eight cells to match the named slot and a visible agreement to match the desk. A guess can be correct without meeting that standard.</p></details>';
    }
    const info=panel.metadata;
    html+='<p class="note">Metadata-only classification scored '+info.accuracy.n+' / '+info.accuracy.d+' with a grouped permutation p of '+info.p.toFixed(3)+'. '+(info.warning?'The metadata check raised a warning.':'A pass cannot exclude other shortcuts.')+'</p>';
  }
  html+='<details><summary>Evidence behind the answers</summary>'+table(['Investigator','Claim precision','Full support¹','Wrong slot ↓','Ineligible desk ↓','Actions'],data.methods.filter(k=>k!=='certificate').map(k=>[names[k],...['claim_precision','matrix_supported_claims','wrong_slot','unsupported_routing'].map(metric=>fmt(...s[k][metric])),s[k].actions.toFixed(2)]))+
  '<p>¹ A named slot backed by a complete matching observed table. Shuffled observations can make a wrong claim locally consistent.</p></details>';
  h('compare',html);
  document.querySelectorAll('[data-method]').forEach(btn=>btn.onclick=()=>{
    $('method').value=btn.dataset.method;$('seed').value=value('scoreSeed');$('family').value=primary?'P01':'A01';
    navigate('trial');drawTrial(0);
  });
}
const pkgnames={T1:'Starlette × HTTPX',T2:'Flask × Werkzeug',T3:'Jinja × MarkupSafe',T4:'pandas × SQLAlchemy'};
const operations={T1:['Local GET','Legacy redirects'],T2:['Anchored URL','First request'],T3:['Uppercase','Context filter'],T4:['SQLite read','Series iteration']};
const diagnoses={ok:'Pass',deprecation:'Promoted warning',wrapped_deprecation:'Wrapped warning',app:'Removed app argument',
  allow_redirects:'Removed redirects argument',url_quote:'Missing url_quote',before_first_request:'Missing hook',
  soft_unicode:'Missing soft_unicode',contextfilter:'Missing contextfilter',engine_execute:'Missing engine method',iteritems:'Missing iteritems'};
const studyIntro={
  transfer:'The Python client and library both change. The setting controls whether DeprecationWarning becomes an error. Read the first decisions against the second acquisition.',
  adjacent:'The compiler and declaration package come from adjacent year-ends. Each program must type-check. The second setting turns on checking of declarations. Unchanged versions stay in the study.',
  longer:'These comparisons skip one or more year-ends. The underlying type checks are shared with the adjacent-year comparisons. Several diagnostics can reflect one underlying error.',
  historical:'Did the same symptom persist in the next stable release? These are specific checks on five previously published cases. They assess repeatability and cannot identify who should repair a defect.'
};
const testPurpose={A01:'Read the exact 1.3.4 pickle',A02:'Read-only spline round trip',A03:'Serialize the missing value as None',A04:'Update without the specified warning',A05:'Parse duplicated timestamps'};
function selectedStudy(){
  const key=value('study');
  return key==='transfer'?data.transfer:key==='historical'?null:data.calendar[key];
}
function chooseStudy(){
  const key=value('study'), study=selectedStudy(), inactive=!study?.cases;
  t('pairIntro',studyIntro[key]);
  for(const id of ['selectMethod','selectSlot','pairfilters'])$(id).hidden=inactive;
  if(inactive)return;
  const labels=key==='transfer'?pkgnames:Object.fromEntries(study.cases.map(v=>[v.family,'TypeScript × '+v.family]));
  const before=value('pairMethod');
  options('pairMethod',data.methods.filter(k=>study.methods[k]).map(k=>[k,names[k]]),study.methods[before]?before:'adaptive');
  options('pair',Object.entries(labels));
  pairChoices();
}
function pairChoices(){
  const panel=selectedStudy(), key=value('pair'), annual=value('study')!=='transfer';
  options('operation',panel.cases.map((row,i)=>[i,row]).filter(([,r])=>r.family===key).map(([i,r])=>
    [i,annual?r.operation+(r.dependencies[0]===r.dependencies[1]?' · same library':''):operations[key][r.operation]+' · '+r.clients.join(' → ')]));
}
function earlierReleases(){
  let html=ribbon('Five historical predicates','Failures per five trials');
  for(const [key,cases] of Object.entries(data.earlier)){
    html+='<h2>'+esc(key+' · '+releaseName(data.info[key].component)+' · '+testPurpose[key])+'</h2>';
    const added=data.maintenance?.[key]?.versions.slice(2)||[];
    const rows=[...cases,...added].map((r,i)=>{
      const state=i>=cases.length?'Later patch¹':i===0?'Reference':i===cases.length-1?'Next stable':i===cases.length-2?'Reported release':'Preceding stable';
      const detail=r.details.map(d=>key==='A03'?
        esc(d.dtype+' · '+d.second_type+' · '+(d.missing?'missing':'nonmissing')):r.stable?(r.failures_out_of_five[0]?'Symptom present':'Check passed'):'Unstable').join(' / ');
      const record=[esc(state),esc(r.version),...r.failures_out_of_five.map(x=>x+' / 5'),detail];
      record.bold=state==='Reported release';return record;
    });
    html+=table(['Role','Version','First','Second','Observation'],rows);
  }
  html+='<p class="note">¹ A separate series added the remaining patches for A01 and A03 after the next stable release still showed the symptom. The repeated reference was identical. A03 distinguishes literal Python None from a missing value. A04 checks a warning after confirming the update. PyPI withdrew pandas 3.0.4. No version recommendation follows from these results.</p>';
  h('pairBody',html);
}
const failureKinds={'.':'Pass',L:'Library failure',C:'Calculation error',E:'Context failure',I:'Intermittent failure',S:'Crash'};
function describeOutcome(bits){
  const kinds=[...new Set(bits)];
  return kinds.map(k=>failureKinds[k]+' × '+bits.split('').filter(s=>s===k).length).join(' · ');
}
function correction(){
  const seed=value('changeSeed'), w=value('changeWork');
  const original=data.blocked[seed], current=data.panels[seed].observed.J03;
  const old=original.observations[w], fresh=current[w];
  const exits=Object.keys(current).flatMap(k=>current[k].split('').map((code,i)=>[original.observations[k][i],code]));
  const modified=exits.filter(([a,b])=>a!==b);
  const binary=modified.filter(([a,b])=>(a==='.')!==(b==='.')).length;
  const rows=[];
  let changed=0, flips=0;
  for(let i=0;i<8;i++){
    const before=old.slice(i*5,i*5+5), after=fresh.slice(i*5,i*5+5);
    const diff=after.split('').filter((v,j)=>v!==before[j]).length;
    const pass=after.split('').filter((v,j)=>(v==='.')!==(before[j]==='.')).length;
    changed+=diff;flips+=pass;
    if(!diff&&value('detailMode')==='diff')continue;
    const row=[cells[i],describeOutcome(before),describeOutcome(after),String(diff),String(pass)];
    row.bold=diff>0;rows.push(row);
  }
  const rate=original.accuracy;
  const scored=data.panels[seed].scores.compatibility.full.exact;
  h('delta',ribbon('Observed process exits','Client · library · context')+
    '<p class="hint">Each cell represents five processes. The default call was replaced only where the client required a heading ID. Zero selects the reference version or context.</p>'+
    (rows.length?table(['Cell','2.0 outcome','2.1 outcome','Exit changes','Pass/fail changes'],rows):'<p class="note">No exits changed in this workload.</p>')+
    '<p class="note">This workload had '+changed+' changed exits in 40 trials. Of these, '+flips+' switched between pass and fail.</p>'+
    '<div class="callout"><h2>All marked workloads in this acquisition</h2><p>Of '+exits.length+' trials, '+binary+' switched from fail to pass. Another '+(modified.length-binary)+' still failed but reached a different check. No exit changed in the remaining twelve families.</p>'+
    '<p>The full rule scored '+rate.n+'/'+rate.d+' on the original core panel. That score was blocked. The corrected run scored '+scored[0]+'/'+scored[1]+' against the same target patterns. This measures a designed control with the possible explanations supplied in advance.</p></div>');
}
function importSetting(){
  const report=data.interop;
  if(!['adjacent','longer'].includes(value('study'))||value('pair')!=='zod'||!report){h('importSetting','');return}
  if(report.status!=='STABLE'){h('importSetting','<p>Follow-up compiler check blocked.</p>');return}
  const grouped={};
  for(const entry of report.conditions){
    const ts=entry.compiler.replace('typescript-','').replace('.tgz','');
    const z=entry.library.replace('zod-','').replace('.tgz','');
    const r=grouped[ts+'|'+z]??={ts,z};
    r[entry.mode]=entry.diagnostic_counts.join('–');
  }
  const rows=Object.values(grouped).map(x=>[x.ts,x.z,x.reference,x.allowSyntheticDefaultImports,x.esModuleInterop]);
  h('importSetting','<details><summary>Can the 2024–2025 check pass without skipping declarations?</summary><p>We retested this Zod window after seeing compiler diagnostic 1259. The columns count errors per program under the reference settings, synthetic default imports, and module interoperability. Declaration checks stayed on.</p>'+
     table(['TypeScript','Zod','Reference','Synthetic imports','Interoperability'],rows)+
     '<p>Every cell repeated across ten trials. This check covers compile-time acceptance. There was no JavaScript execution.</p></details>');
}

function packages(){
  importSetting();
  const study=selectedStudy();
  if(!study){earlierReleases();return}
  if(!study.cases){h('pairBody','<p>Panel blocked. The two acquisitions did not agree.</p>');return}
  const annual=value('study')!=='transfer', r=study.cases[Number(value('operation'))], b=Number(value('pairFlip'));
  const [client,library]=annual?['TypeScript',r.family]:pkgnames[r.family].split(' × ');
  const verdict={x:client+' alone',y:library+' alone',unknown:'No invariant single'};
  let html=ribbon('Measured outcome',esc(annual?r.operation:operations[r.family][r.operation]))+
    '<p class="hint">'+esc(client)+' '+esc(r.clients.join(' → '))+' &nbsp; / &nbsp; '+esc(library)+' '+esc(r.dependencies.join(' → '))+'</p>';
  const grid=[];
  for(let i=0;i<4;i++){
    const dx=Math.floor(i/2),dy=i%2;
    const desc=j=>r.reasons[2*i+j].map(v=>diagnoses[v]||esc(v)).join(', ');
    grid.push([esc(r.clients[dx]),esc(r.dependencies[dy]),desc(0),desc(1)]);
  }
  html+=table([esc(client),esc(library),...(annual?['Skip declaration check','Check declarations']:['Ignore deprecations','Promote to errors'])],grid);
  const toName=x=>x==='x'?client:x==='y'?library:'Withhold';
  const inspected=value('pairMethod'), [label,queries,misses,forecasts]=r.predictions[inspected][b];
  const known=queries.map(c=>c+' '+(r.signature[parseInt(c,2)]==='1'?'fail':'pass'));
  const forecast=!forecasts?'The decision makes no deterministic prediction.':
    queries.length===8?'All eight cells were observed.':
    misses.length?'The explanation was wrong at '+esc(misses.join(', '))+' among the unobserved cells.':
    'The explanation predicted all remaining cells correctly.';
  const physical={x:client,y:library,joint:'Joint effect',either:'Either change',x_context:client+' and context',y_context:library+' and context'};
  const choices=['client','library','context'].map((_,i)=>[client,library,'context'][i]).filter((_,i)=>r.signature[[3,5,6][i]]==='0');
  const rollback=r.signature[7]==='0'?'The deployed setting passed.':choices.length?
    'Single changes that restored this check include '+esc(choices.join(', '))+'.':'No single reversion restored this check.';
  const decision=label==='unknown'&&inspected==='certificate'?'Neither single fits':(physical[label]||relation[label]);
  html+='<div class="callout"><h2>'+esc(verdict[r.truth])+'</h2><p>'+rollback+' The pass or failure result repeated across both acquisitions.</p>'+
    '<p><b>'+esc(names[inspected])+'</b> returned “'+esc(decision)+'”. '+forecast+'</p>'+
    '<p class="note">'+(queries.length?'Read in order &nbsp; '+esc(known.join(' → ')):'No cells requested.')+'</p>'+
    '<p class="note">Coordinates always show '+esc(client)+', '+esc(library)+' and setting, in that order. The selected display order changes what the investigator saw.</p></div>';
  const rows=data.methods.filter(k=>r.predictions[k]).map(k=>{
    const [label,queries]=r.predictions[k][b],result=study.methods[k][b],named=['x','y'].includes(label)?label:'unknown';
    const row=['<button class="link" data-inspect="'+k+'">'+names[k]+'</button>',esc(toName(named)),String(queries.length),named===r.truth?'Yes':'No',frac(result.accuracy),frac(result.false_single),frac(result.unqueried_errors),result.mean_queries.toFixed(2)];
    row.bold=k===inspected;return row;
  });
  html+='<h2>First-run decisions against the second run</h2><p class="note">The first four columns refer to this table. The other columns summarize all '+study.cases.length+' overlapping tables with '+direction(b).toLowerCase().replace(' is the library',' as the library')+'. Choose a method to inspect its evidence.</p>'+
    table(['Investigator','Named','Cells','Correct','All correct','False singles ↓','Missed forecasts ↓','Mean cells'],rows);
  html+='<p class="note">A forecast is a prediction for a cell left unread. An unclassified answer has no forecast. A dash means no eligible observations. A sole trigger must change the outcome in every matched stratum. A passing reversion does not establish a permanent fix.</p>';
  h('pairBody',html);
  document.querySelectorAll('[data-inspect]').forEach(btn=>btn.onclick=()=>{
    $('pairMethod').value=btn.dataset.inspect;packages();document.querySelector('#pairBody .callout').scrollIntoView({block:'center'});
  });
}

const presets=[['00001111','X alone'],['00110011','Y alone'],['00000011','Joint requirement'],['00111111','Either change'],
  ['01010101','Context alone'],['00000101','Conditional X'],['00010001','Conditional Y'],['11111111','Always fails'],
  ['00000000','Always passes'],['00110000','Masked library effect'],['01110111','Competing causes'],['00001110','One cell away from X']];
let signature='00001110';
function model(){
  const b=Number(value('axes'));
  const s=b?cells.map(c=>signature[parseInt(flipKey(c),2)]).join(''):signature;
  const index=parseInt(s,2);
  const x={};cells.forEach((v,i)=>{x[v]=Array(5).fill(Number(s[i]))});
  matrices('modelCells',x,null,true);t('bits',s);
  document.querySelectorAll('#modelCells button').forEach(button=>button.onclick=()=>{
    const v=button.dataset.cell,idx=parseInt(b?flipKey(v):v,2);
    signature=signature.slice(0,idx)+(signature[idx]==='1'?'0':'1')+signature.slice(idx+1);
    $('pattern').value=presets.some(([key])=>key===signature)?signature:'custom';
    model();document.querySelector('#modelCells button[data-cell="'+v+'"]').focus({preventScroll:true});
  });
  const result=s==='00001111'?'x':s==='00110011'?'y':'-';
  const modelText=v=>v==='-'?'Withhold':v.toUpperCase();
  h('logic','<strong>Strict decision &nbsp; / &nbsp; '+modelText(result)+'</strong>'+(result==='-'?'At least one cell contradicts each sole-trigger explanation.':'This table matches '+result.toUpperCase()+' in every cell. All eight are needed for a positive claim with no restrictions on possible patterns.'));
  const fitted=data.grid[value('init')];
  let right=0;
  const rows=Object.keys(fitted).map(seed=>{
    const d=fitted[seed];
    if(d.trained[index]===result)right++;
    return [seed,modelText(d.untrained[index]),modelText(d.trained[index]),modelText(d.nearest[index])];
  });
  h('predict',ribbon('Recorded predictions','3 fits')+table(['Seed','Initial','Trained','Nearest'],rows)+
   '<div class="callout"><h2>'+right+' of 3 trained decisions matched</h2><p>Each row represents one fixed training seed. The nearest rule finds the closest synthetic training vector. Neither method sees package names.</p></div>'+
   '<p class="hint">The digits read from 000 through 111. Changing the slot order swaps X and Y in the displayed table. Compare the answers after swapping.</p>');
}
function start(){
  options('family',data.families.map(k=>[k,familyName(k)]),'P01');
  options('work',data.gold.map((_,i)=>[i,identifier(i)+' · '+(i<10?'Core':'Stress')]),6);
  options('method',data.methods.map(k=>[k,names[k]]),'adaptive');
  options('seed',seeds);options('scoreSeed',seeds);options('flip',orders);options('pairFlip',orders);
  options('note',[[0,'X → 1, Y → 2'],[1,'X → 2, Y → 1'],[2,'Unavailable']]);
  options('changeSeed',seeds);
  options('changeWork',data.gold.map((label,i)=>[identifier(i),identifier(i)+' · '+(i===10?'Masked effect':i===11?'Competing causes':relation[label])]),'w03');
  for(const id of ['changeSeed','changeWork','detailMode'])$(id).onchange=correction;
  options('cohort',[['compatibility','Primary · 8 libraries'],['historical','Historical · 5 incidents']]);
  options('scale',[['count','Counts'],['percent','Percentages']]);
  options('study',[['transfer','Python releases'],['adjacent','TypeScript · adjacent years'],['longer','TypeScript · longer windows'],['historical','Historical follow-up']]);
  chooseStudy();
  options('pattern',[...presets,['custom','Custom table']],signature);
  $('pattern').lastElementChild.disabled=true;
  options('init',[['pretrained','Pretrained Pythia'],['reinitialized','Fresh initialization']]);
  options('axes',[[0,'Original X and Y'],[1,'Exchange X and Y']]);
  for(const id of ['family','work','method','seed','flip','note'])$(id).onchange=()=>drawTrial(0);
  for(const id of ['scale','cohort','scoreSeed'])$(id).onchange=compare;
  $('pair').onchange=()=>{pairChoices();packages()};
  $('study').onchange=()=>{chooseStudy();packages()};
  $('operation').onchange=$('pairFlip').onchange=$('pairMethod').onchange=packages;
  $('pattern').onchange=()=>{signature=value('pattern');model()};
  $('init').onchange=$('axes').onchange=model;
  $('restart').onclick=()=>drawTrial(0);$('end').onclick=()=>drawTrial(20);
  $('forward').onclick=()=>drawTrial(stage+1);$('back').onclick=()=>drawTrial(stage-1);
  $('seek').oninput=()=>drawTrial(Number(value('seek')));
  document.querySelectorAll('nav button').forEach(button=>button.onclick=()=>navigate(button.dataset.tab));
  if(data.status!=='CONTROLLED_DISCRIMINATION_ONLY'){
    t('alert',data.status==='BLOCKED_INTERPRETATION'?'Interpretation blocked. See the failed integrity checks in the study report.':data.status==='PERFORMANCE_GATE_MISSED'?'One or more performance gates were missed.':data.status);
  }
  t('fingerprint','Report SHA-256 · '+data.report.slice(0,16)+'…');
  navigate('trial');drawTrial(2);
}
start();
