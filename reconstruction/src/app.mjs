const nav=document.querySelector('.mobile-primary-nav');
const home=document.body.dataset.uiSurface==='home';
const cta=document.getElementById('nextSessionCta');

if (nav) {
  const [today,plan,progress,historyLink,profile]=nav.querySelectorAll('a');
  const train=historyLink;
  train.className='gk-train';
  train.innerHTML='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 3l14 9-14 9Z" fill="currentColor"/></svg><span>Entrenar</span>';
  progress.querySelector('span').textContent='Progreso';
  nav.replaceChildren(today,plan,train,progress,profile);
  train.href='./#train';
  if (home) {
    today.href='#today';
    train.addEventListener('click',event=>{
      event.preventDefault();
      cta.click();
    });
  }
  function route() {
    const hash=location.hash;
    const destination=!home?'progress':hash==='#routines'?'plan':hash==='#profile'?'profile':
      hash.startsWith('#progress')?'progress':'today';
    const current=destination==='plan'?plan:destination==='profile'?profile:destination==='progress'?progress:today;
    for(const link of nav.children) {
      if(link===current) link.setAttribute('aria-current','page');
      else link.removeAttribute('aria-current');
    }
    if(!home) return;
    const view=destination;
    document.body.dataset.view=view;
    const sections=document.querySelectorAll('main > section');
    for(const el of sections) {
      const owner=el.id==='routines'||el.matches('.quick-start')?'plan':
        el.id==='profile'?'profile':el.id.startsWith('progress')?'progress':'today';
      el.classList.toggle('gk-away',owner!==view);
    }
    const heading=document.querySelector('main > section:not(.gk-away) :is(h1,h2)');
    if(heading){
      heading.tabIndex=-1;
      heading.focus({preventScroll:true});
    }
    window.scrollTo({top:0,behavior:'instant'});
    if(current===progress) {
      Promise.all([import('./ui/rewards.mjs'),import('./ui/history.mjs')])
        .then(([rewards,history])=>Promise.all([rewards.showRewards(),history.showHistory()]));
    }
    if(hash==='#train') {
      const open=()=>{
        if(document.documentElement.classList.contains('gymratik-loading')) return;
        observer.disconnect();
        window.history.replaceState(null,'','#today');
        cta.click();
      };
      const observer=new MutationObserver(open);
      observer.observe(document.documentElement,{attributes:true,attributeFilter:['class']});
      open();
    }
  }
  route();
  window.addEventListener('hashchange',route);
} else if(document.querySelector('.exerciseTracker')) {
  const {mountGuide}=await import('./ui/guide.mjs');
  mountGuide();
}

\n