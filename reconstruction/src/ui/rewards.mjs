import {catalog} from '../domain/catalog.mjs';
import {equipCosmetic,loadProgress} from '../application/progress.mjs';

const el=(tag,text)=>{
  const node=document.createElement(tag);
  node.textContent=text;
  return node;
};
const categories={I:'Insignias',M:'Misiones',A:'Equipo',E:'Mascotas',T:'Temas'};
const periodLabels={día:'hoy',semana:'esta semana',mes:'este mes'};
let sequence=0;

function renewalDate(period){
  const now=new Date();
  if(period==='día')now.setDate(now.getDate()+1);
  else if(period==='semana')now.setDate(now.getDate()+((8-now.getDay())%7||7));
  else if(period==='mes')return new Intl.DateTimeFormat('es-MX',{dateStyle:'medium'}).format(new Date(now.getFullYear(),now.getMonth()+1,1));
  else return '';
  now.setHours(0,0,0,0);
  return new Intl.DateTimeFormat('es-MX',{dateStyle:'medium'}).format(now);
}

export async function showRewards(){
  const token=++sequence;
  let panel=document.getElementById('gk-rewards');
  if(!panel){
    panel=el('div','');
    panel.id='gk-rewards';
    document.getElementById('progress').prepend(panel);
  }
  panel.replaceChildren(el('p','Calculando logros…'));
  try {
    const {profile,state}=await loadProgress();
    if(token!==sequence) return;
    const title=el('h2',state.rank+' · Nivel '+state.level);
    const caption=el('strong','PRESTIGIO '+state.prestige+'  /  '+state.xp.toLocaleString('es-MX')+' XP');
    const detail=el('p',state.remaining+' XP para avanzar · Etapa '+state.stage+' de 20');
    const counts=el('div','');
    counts.className='gk-categories';
    const list=el('ul','');
    const status=el('p','');
    status.role='status';
    let loadout={themeId:null,accessoryId:null,petId:null,...profile.cosmeticLoadout};
    const fields={A:'accessoryId',E:'petId',T:'themeId'};
    const equipped=el('p','');equipped.className='gk-loadout';
    const renderLoadout=()=>{
      const names=Object.fromEntries(catalog.filter(x=>Object.values(loadout).includes(x.id)).map(x=>[x.id,x.name]));
      equipped.textContent=`Equipo · Tema: ${names[loadout.themeId]||'Base'} · Accesorio: ${names[loadout.accessoryId]||'Ninguno'} · Mascota: ${names[loadout.petId]||'Base'}`;
      const theme=catalog.find(x=>x.id===loadout.themeId);
      if(theme?.color)document.documentElement.style.setProperty('--gk-color-accent',theme.color);
      else document.documentElement.style.removeProperty('--gk-color-accent');
    };
    const filter=el('select','');
    filter.setAttribute('aria-label','Frecuencia de misiones');
    for(const [key,name] of Object.entries({all:'Todas',once:'Permanentes','día':'Hoy',semana:'Semana',mes:'Mes'})){
      filter.add(new Option(name,key));
    }
    function select(key) {
      filter.hidden=key!=='M';
      for(const btn of counts.children) btn.setAttribute('aria-pressed',String(btn.dataset.kind===key));
      const items=catalog.filter(item=>item.id.startsWith(key) &&
        (key!=='M'||filter.value==='all'||(item.period||'once')===filter.value));
      const earned=items.filter(x=>state.unlocked.has(x.id)).length;
      status.textContent=earned+' de '+items.length+' · '+categories[key];
      list.replaceChildren(...items.map(item=>{
        const row=el('li','');
        const earned=state.unlocked.has(item.id);
        const mission=catalog.find(m=>m.reward===item.id);
        const reward=item.reward&&catalog.find(x=>x.id===item.reward);
        row.dataset.earned=String(earned);
        row.append(el('b',item.name),el('span',earned?'✓ Conseguido':'Pendiente'));
        const current=Math.max(0,Number(state.values[item.id])||0);
        const best=Math.max(current,Number(state.bestValues?.[item.id])||0);
        const note=item.goal?item.detail+' · '+current+' / '+item.goal:
          mission?'Misión · '+mission.name:'Nivel '+item.level+' · '+item.pose;
        row.append(el('small',note+(reward?' · Premio: '+reward.name:'')));
        if(item.goal){
          const progress=document.createElement('progress');
          progress.max=item.goal;progress.value=Math.min(item.goal,current);
          progress.setAttribute('aria-label',`${item.name}: ${current} de ${item.goal}`);
          row.append(progress);
        }
        if(item.id.startsWith('M')){
          const period=item.period?periodLabels[item.period]:'permanente';
          const evidence=item.period&&best>=item.goal
            ?`Conseguida en un periodo anterior · mejor ${best} de ${item.goal}`
            :item.period?`${period}: ${current} de ${item.goal} · renueva ${renewalDate(item.period)}`
              :`Progreso acumulado: ${current} de ${item.goal}`;
          row.append(el('small',evidence));
        }
        if(item.color) row.style.borderInlineStart='4px solid '+item.color;
        const field=fields[key];
        if(field&&earned){
          const action=el('button',loadout[field]===item.id?'Equipado':'Equipar');
          action.type='button';action.disabled=loadout[field]===item.id;
          action.setAttribute('aria-label',`${action.textContent}: ${item.name}`);
          action.addEventListener('click',async()=>{
            action.disabled=true;action.textContent='Guardando…';
            try{
              const saved=await equipCosmetic(profile,state,key,item.id);
              loadout={themeId:null,accessoryId:null,petId:null,...saved.cosmeticLoadout};
              profile.cosmeticLoadout=loadout;
              renderLoadout();select(key);
            }catch{
              action.disabled=false;action.textContent='Reintentar';status.textContent='No se pudo guardar el equipamiento. Revisa el almacenamiento local.';
            }
          });
          row.append(action);
        }
        return row;
      }));
    }
    for(const [key,label] of Object.entries(categories)){
      const btn=el('button',label);
      btn.dataset.kind=key;
      btn.onclick=()=>select(key);
      counts.append(btn);
    }
    filter.onchange=()=>select('M');
    const collection=el('details','');
    collection.append(el('summary','Mi colección'),counts,filter,status,list);
    renderLoadout();
    panel.replaceChildren(caption,title,detail,equipped,collection);
    if(state.flagged)panel.append(el('p',state.flagged+' sesiones requieren revisión.'));
    select('M');
  }catch{
    const retry=el('button','Reintentar');
    retry.onclick=showRewards;
    panel.replaceChildren(el('p','No se pudieron consultar los logros locales.'),retry);
  }
}
