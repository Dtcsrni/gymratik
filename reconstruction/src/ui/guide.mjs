const percent = (done, total) => total ? Math.round(done / total * 100) : 0;

export function mountGuide(){
  const cards=[...document.querySelectorAll('article[data-exercise-index]')];
  const summary=document.getElementById('floatingSessionSummary');
  if(!cards.length||!summary) return;

  const panel=document.createElement('aside');
  panel.className='gk-guide-status';
  panel.setAttribute('aria-label','Avance de la sesión');
  panel.innerHTML='<strong>Sesión guiada</strong><span class="gk-guide-copy"></span><span class="gk-guide-track" aria-hidden="true"><span></span></span><button type="button">Ir al ejercicio actual</button>';
  const copy=panel.querySelector('.gk-guide-copy');
  const track=panel.querySelector('.gk-guide-track');
  const jumpCurrent=panel.querySelector('button');
  document.body.append(panel);

  const list=document.createElement('dialog');
  list.className='gk-list';
  list.setAttribute('aria-label','Ejercicios de la sesión');
  const trigger=document.createElement('button');
  trigger.className='gk-list-open';
  trigger.textContent='Ver ejercicios';
  trigger.type='button';
  trigger.setAttribute('aria-haspopup','dialog');
  document.body.append(list,trigger);

  const currentCard=()=>cards.find(card=>{
    const tracker=card.querySelector('.exerciseTracker');
    const progress=tracker?.querySelector('.exerciseProgress')?.textContent||'0/0';
    const [done,total]=progress.split('/').map(Number);
    return !card.classList.contains('exerciseSkipped')&&done<total;
  })||cards.at(-1);
  const reveal=target=>{
    if(!target)return;
    target.tabIndex=-1;
    target.focus({preventScroll:true});
    target.scrollIntoView({block:'start',behavior:'instant'});
  };
  jumpCurrent.addEventListener('click',()=>reveal(currentCard()));
  const update=()=>{
    const card=currentCard();
    const index=cards.indexOf(card)+1;
    const tracker=card?.querySelector('.exerciseTracker');
    const [done,total]=String(tracker?.querySelector('.exerciseProgress')?.textContent||'0/0').split('/').map(Number);
    const count=cards.reduce((sum,item)=>sum+(Number(item.querySelector('.exerciseProgress')?.textContent.split('/')[0])||0),0);
    const maximum=cards.reduce((sum,item)=>sum+(Number(item.querySelector('.exerciseProgress')?.textContent.split('/')[1])||0),0);
    const label=card?.querySelector('.exTitle')?.textContent.trim()||'Sesión completa';
    const occupied=card?.querySelector('.machinePendingToggle[aria-pressed="true"]');
    copy.textContent=card?`Ejercicio ${index} de ${cards.length}: ${label} · Serie ${Math.min(done+1,total)} de ${total}${occupied?' · Máquina ocupada':''}`:'Sesión completada';
    panel.dataset.complete=String(!card||count>=maximum);
    track.firstElementChild.style.transform=`scaleX(${percent(count,maximum)/100})`;
    track.setAttribute('role','progressbar');
    track.setAttribute('aria-label','Series efectivas completadas');
    track.setAttribute('aria-valuemin','0');
    track.setAttribute('aria-valuemax',String(maximum));
    track.setAttribute('aria-valuenow',String(count));
    track.setAttribute('aria-valuetext',`${count} de ${maximum} series completadas`);
    jumpCurrent.disabled=!card||count>=maximum;
  };
  const observer=new MutationObserver(update);
  cards.forEach(card=>observer.observe(card,{subtree:true,childList:true,characterData:true,attributes:true,attributeFilter:['class','aria-pressed','hidden']}));
  update();

  const add=(label,target,progress='')=>{
    const btn=document.createElement('button');
    btn.type='button';
    btn.textContent=[label,progress].filter(Boolean).join(' · ');
    btn.addEventListener('click',()=>{list.close();reveal(target);});
    list.append(btn);
  };
  trigger.addEventListener('click',()=>{
    list.replaceChildren();
    const close=document.createElement('button');close.type='button';close.textContent='Cerrar lista ×';close.addEventListener('click',()=>list.close());list.append(close);
    add('Calentamiento',document.getElementById('warmupTracker'),document.getElementById('warmupPhase')?.textContent||'Pendiente');
    cards.forEach((card,i)=>{
      const name=card.querySelector('.exTitle')?.textContent.trim()||'Ejercicio';
      const progress=card.querySelector('.exerciseProgress')?.textContent||'0/0';
      const occupied=card.querySelector('.machinePendingToggle[aria-pressed="true"]');
      add(`${i+1}. ${name}${occupied?' · Máquina ocupada':''}`,card,`${progress} series`);
    });
    list.showModal();
  });
}
