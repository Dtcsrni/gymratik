(() => {
  'use strict';
  const root = new URL('.', document.currentScript.src);
  const standalone = window.matchMedia('(display-mode: standalone)');
  function isInstalled() {
    if (standalone.matches || navigator.standalone === true) return true;
    try {
      return sessionStorage.getItem('gymratik-install-confirmed-v1') === 'true';
    } catch { return false; }
  }
  window.GymratikInstallGate = Object.freeze({ isInstalled });
  document.documentElement.dataset.gymratikInstalled = String(isInstalled());
  if (!isInstalled()) {
    location.replace(new URL('instalar.html', root));
    return;
  }
  const css = document.createElement('link');
  css.rel='stylesheet';
  css.href=new URL('reconstruction/src/ui/app.css',root);
  document.head.append(css);
  document.addEventListener('DOMContentLoaded', () => {
    window.dispatchEvent(new CustomEvent('gymratik-install-state-change',{detail:{installed:true}}));
    import(new URL('reconstruction/src/app.mjs',root).href).catch(error=>{
      console.error('No se pudo cargar la interfaz: '+(error?.stack||error));
      const warning=document.createElement('p');
      warning.role='alert';
      warning.textContent='La interfaz está incompleta. Vuelve a abrir Gymratik con conexión.';
      document.body.prepend(warning);
    });
  },{once:true});
})();
