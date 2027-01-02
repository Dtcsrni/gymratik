from playwright.sync_api import sync_playwright
from urllib.parse import urlparse
BASE='http://127.0.0.1:8766'
with sync_playwright() as pw:
 b=pw.chromium.launch(headless=True)
 c=b.new_context(viewport={'width':390,'height':844});p=c.new_page();errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
 p.goto(BASE+'/',wait_until='domcontentloaded');p.wait_for_url('**/instalar.html',timeout=5000)
 print('public-install',p.locator('h1').inner_text().replace('\n',' '));assert 'user-scalable=no' in p.locator('meta[name="viewport"]').get_attribute('content');c.close()
 c=b.new_context(viewport={'width':390,'height':844})
 c.add_init_script("sessionStorage.setItem('gymratik-install-confirmed-v1','true');localStorage.setItem('gymratik-network-preference-v2','ask');sessionStorage.setItem('gymratik-network-permission-v1-answer','denied')")
 p=c.new_page();p.on('pageerror',lambda e:errors.append(str(e)));p.goto(BASE+'/',wait_until='domcontentloaded')
 p.wait_for_selector('.mobile-primary-nav a.gk-train',timeout=5000)
 print('nav',[x.inner_text() for x in p.locator('.mobile-primary-nav a').all()])
 p.get_by_role('link',name='Plan',exact=True).click(timeout=2500);p.wait_for_function("document.body.dataset.view==='plan'");print('plan',p.locator('body').get_attribute('data-view'))
 p.get_by_role('link',name='Progreso',exact=True).click(timeout=2500);p.wait_for_function("document.body.dataset.view==='progress'");p.locator('#gk-rewards').wait_for(state='visible');print('rewards',p.locator('#gk-rewards').inner_text()[:95].replace('\n',' / '))
 p.get_by_role('link',name='Perfil',exact=True).click(timeout=2500);p.wait_for_function("document.body.dataset.view==='profile'");print('profile',p.locator('body').get_attribute('data-view'))
 p.set_viewport_size({'width':320,'height':740});assert p.evaluate('document.documentElement.scrollWidth<=window.innerWidth'), 'overflow horizontal en 320 px';p.set_viewport_size({'width':740,'height':320});assert p.evaluate('document.documentElement.scrollWidth<=window.innerWidth'), 'overflow horizontal en horizontal';p.set_viewport_size({'width':390,'height':844});print('responsive','320×740','740×320')
 p.locator('.mobile-primary-nav a.gk-train').click(timeout=2500);p.wait_for_url('**/Rutina_Dia_*.html',timeout=7000);p.locator('.gk-list-open').wait_for(timeout=5000);print('train',urlparse(p.url).path.rsplit('/',1)[-1])
 p.goto(BASE+'/records.html',wait_until='domcontentloaded');p.locator('.mobile-primary-nav a.gk-train').wait_for(timeout=5000);print('history-nav',[x.inner_text() for x in p.locator('.mobile-primary-nav a').all()])
 p.goto(BASE+'/data/rutinas_autocontenidas/canonicas/Rutina_Dia_1_Espalda_Biceps_V1.html',wait_until='domcontentloaded');p.locator('.gk-list-open').wait_for(timeout=5000);p.locator('.gk-list-open').click();print('routine-list-items',p.locator('.gk-list button').count());p.locator('.gk-list button').first.click();p.locator('.gk-guide-status').wait_for();assert 'Ejercicio 1 de 7' in p.locator('.gk-guide-copy').inner_text();assert p.locator('.gk-guide-track').get_attribute('aria-valuemax')=='23';print('guided-status',p.locator('.gk-guide-copy').inner_text())
 print('page-errors',errors);c.close();b.close()
