import {loadHistoryRecords} from '../application/progress.mjs';

const make=(tag,text='',className='')=>{
  const node=document.createElement(tag);
  if(text)node.textContent=text;
  if(className)node.className=className;
  return node;
};
const timestamp=value=>{
  const n=Number(value);
  return Number.isFinite(n)&&n>0&&n<=Date.now()?n:0;
};
const formatDate=value=>new Intl.DateTimeFormat('es-MX',{dateStyle:'medium'}).format(new Date(value));
const dayKey=value=>{
  const d=new Date(value);
  return `${d.getFullYear()}-${d.getMonth()+1}-${d.getDate()}`;
};

function chart(rows,rangeLabel){
  const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');
  svg.setAttribute('viewBox','0 0 360 132');
  svg.setAttribute('role','img');
  svg.setAttribute('aria-labelledby','gk-chart-title gk-chart-desc');
  const title=document.createElementNS(svg.namespaceURI,'title');title.id='gk-chart-title';title.textContent=`Series por día · ${rangeLabel}`;
  const desc=document.createElementNS(svg.namespaceURI,'desc');desc.id='gk-chart-desc';desc.textContent=rows.map(row=>`${row.label}: ${row.value} series`).join('; ');
  svg.append(title,desc);
  const max=Math.max(1,...rows.map(x=>x.value));
  rows.forEach((row,index)=>{
    const slot=336/rows.length;
    const width=Math.min(32,slot*.64);
    const x=12+index*slot+(slot-width)/2;
    const bar=document.createElementNS(svg.namespaceURI,'rect');
    const height=row.value?Math.max(3,Math.round(row.value/max*76)):2;
    bar.setAttribute('x',String(x));bar.setAttribute('y',String(92-height));bar.setAttribute('width',String(width));bar.setAttribute('height',String(height));bar.setAttribute('rx','7');bar.setAttribute('fill',row.value?'#62e9c7':'#26373d');
    const value=document.createElementNS(svg.namespaceURI,'text');value.setAttribute('x',String(x+width/2));value.setAttribute('y',String(82-height));value.setAttribute('text-anchor','middle');value.setAttribute('fill','#f4fffc');value.setAttribute('font-size','10');value.textContent=String(row.value);
    const label=document.createElementNS(svg.namespaceURI,'text');label.setAttribute('x',String(x+width/2));label.setAttribute('y','112');label.setAttribute('text-anchor','middle');label.setAttribute('fill','#b7cbd0');label.setAttribute('font-size','9');label.textContent=row.label;
    svg.append(bar,value,label);
  });
  return svg;
}

export async function showHistory(){
  const host=document.getElementById('progress');
  if(!host)return;
  let panel=document.getElementById('gk-history');
  if(!panel){panel=make('section');panel.id='gk-history';panel.setAttribute('aria-labelledby','gk-history-title');host.append(panel);}
  panel.replaceChildren(make('h2','Tu progreso','gk-section-title'),make('p','Consultando tus registros locales…'));
  try{
    const records=await loadHistoryRecords();
    const byId=new Map();
    for(const session of records){
      if(!session.sessionId)continue;
      const id=`${session.routineId}:${session.sessionId}`;
      const prior=byId.get(id);
      if(!prior||Number(session.updatedAt)>Number(prior.updatedAt))byId.set(id,session);
    }
    const sessions=[...byId.values()].filter(s=>timestamp(s.startedAt)).sort((a,b)=>timestamp(b.startedAt)-timestamp(a.startedAt));
    const today=new Date();today.setHours(0,0,0,0);
    const weekStart=new Date(today);weekStart.setDate(today.getDate()-(today.getDay()+6)%7);
    const complete=sessions.filter(s=>s.completionKind==='complete'&&s.status==='completed');
    const weekly=complete.filter(s=>timestamp(s.startedAt)>=weekStart.getTime());
    const totalSets=sessions.reduce((sum,s)=>sum+Math.max(0,Number(s.completedSeries)||0),0);
    const summary=make('div','','gk-history-metrics');
    for(const [value,label] of [[complete.length,'Sesiones completas'],[weekly.length,'Esta semana'],[totalSets,'Series registradas']]){
      const card=make('article');card.append(make('strong',String(value)),make('span',label));summary.append(card);
    }
    const heading=make('h3','Tendencia de entrenamiento');heading.id='gk-history-title';
    const period=make('select');period.setAttribute('aria-label','Periodo de la gráfica');
    for(const [value,label] of [['7','Últimos 7 días'],['30','Últimos 30 días']])period.add(new Option(label,value));
    const chartHost=make('div','','gk-history-chart');
    const chartSummary=make('p','','gk-chart-summary');chartSummary.setAttribute('aria-live','polite');
    const recordTitle=make('h3','Historial de sesiones');
    const filter=make('select');filter.setAttribute('aria-label','Filtrar sesiones');
    for(const [value,label] of [['all','Todas'],['complete','Completas'],['partial','Parciales'],['active','En curso o archivadas']])filter.add(new Option(label,value));
    const list=make('ol','','gk-history-list');
    const status=make('p','','gk-history-status');status.setAttribute('role','status');
    function renderChart(){
      const days=Number(period.value),now=new Date();now.setHours(0,0,0,0);
      const daily=Array.from({length:days},(_,i)=>{
        const date=new Date(now);date.setDate(now.getDate()-days+1+i);
        const sessionsOnDay=sessions.filter(s=>dayKey(timestamp(s.startedAt))===dayKey(date));
        return {date,label:days===7?new Intl.DateTimeFormat('es-MX',{weekday:'short'}).format(date).replace('.',''):String(date.getDate()),value:sessionsOnDay.reduce((sum,s)=>sum+Math.max(0,Number(s.completedSeries)||0),0)};
      });
      const rows=days===7?daily:Array.from({length:10},(_,i)=>({label:`${daily[i*3].label}–${daily[Math.min(daily.length-1,i*3+2)].label}`,value:daily.slice(i*3,i*3+3).reduce((sum,row)=>sum+row.value,0)}));
      chartHost.replaceChildren(chart(rows,period.selectedOptions[0].textContent));
      chartSummary.textContent=`${rows.reduce((sum,row)=>sum+row.value,0)} series registradas en ${period.selectedOptions[0].textContent.toLowerCase()}.`;
    }
    function renderList(){
      const kind=filter.value;
      const rows=sessions.filter(s=>kind==='all'||(kind==='complete'?s.completionKind==='complete'&&s.status==='completed':kind==='partial'?s.completionKind==='partial':s.completionKind!=='complete'&&s.completionKind!=='partial'));
      list.replaceChildren(...rows.map(s=>{
        const row=make('li','','gk-history-card');
        const name=s.label||s.routineId||'Sesión';
        const state=s.completionKind==='complete'?'Completa':s.completionKind==='partial'?'Parcial':s.status==='active'?'En curso':'Archivada';
        const records=Array.isArray(s.performance)?s.performance:[];
        row.append(make('h4',name),make('p',`${formatDate(timestamp(s.startedAt))} · ${state}`),make('p',`${Number(s.completedSeries)||0} de ${Number(s.totalSeries)||0} series · ${records.length} registros de rendimiento`));
        if(records.length){
          const details=make('details','','gk-performance-details');
          details.append(make('summary',`Ver ${records.length} registros de carga y repeticiones`));
          const entries=make('ul');
          for(const record of records){
            const load=Number.isFinite(Number(record.load))?`${record.load} ${record.loadUnit||'kg'}`:'Carga no registrada';
            entries.append(make('li',`${record.exerciseName||'Ejercicio'} · serie ${Number(record.setNumber)||'—'} · ${Number(record.reps)||'—'} rep · ${load}`));
          }
          details.append(entries);row.append(details);
        }
        return row;
      }));
      status.textContent=rows.length?`${rows.length} sesiones en el historial`:'Aún no hay sesiones en este filtro.';
    }
    period.addEventListener('change',renderChart);filter.addEventListener('change',renderList);
    const empty=make('p','Aún no hay sesiones guardadas. Completa una serie para iniciar tu historial.');
    panel.replaceChildren(heading,summary,period,chartHost,chartSummary,recordTitle,filter,status,...(sessions.length?[list]:[empty]));
    renderChart();renderList();
  }catch{
    const retry=make('button','Reintentar');retry.type='button';retry.onclick=showHistory;
    panel.replaceChildren(make('h2','Tu progreso','gk-section-title'),make('p','No se pudo leer el historial local. Tus datos no se modificaron.'),retry);
  }
}

\n