from playwright.sync_api import sync_playwright
BASE='http://127.0.0.1:8766'
with sync_playwright() as pw:
 b=pw.chromium.launch(headless=True);c=b.new_context(viewport={'width':390,'height':844});c.add_init_script("sessionStorage.setItem('gymratik-install-confirmed-v1','true');localStorage.setItem('gymratik-network-preference-v2','ask');sessionStorage.setItem('gymratik-network-permission-v1-answer','denied')")
 p=c.new_page();errors=[];p.on('pageerror',lambda e:errors.append(str(e)));p.goto(BASE+'/',wait_until='domcontentloaded');p.wait_for_selector('.mobile-primary-nav a.gk-train');p.wait_for_function("!document.documentElement.classList.contains('gymratik-loading')")
 now=p.evaluate('Date.now()')
 payload={'format':'gymratik-backup','schemaVersion':4,'exportedAt':now,'profile':{'profileId':'local-default','schemaVersion':3,'units':'metric'},'data':{'progress':[],'activity':[],'archives':[],'sessions':[{'sessionId':'synthetic-a','profileId':'local-default','routineId':'day1','label':'Día 1 · Tirón','startedAt':now-86400000,'endedAt':now-82800000,'updatedAt':now-82800000,'status':'completed','completionKind':'complete','completedSeries':2,'totalSeries':23,'completedExercises':1,'skippedExercises':0,'warmupCompleted':True,'performance':[{'exerciseId':'row','exerciseName':'Remo horizontal en máquina','setKey':'e1s1','setNumber':1,'reps':10,'load':20,'loadUnit':'kg','loadKg':20,'updatedAt':now-82800000}],'warmupPerformance':[]},{'sessionId':'synthetic-b','profileId':'local-default','routineId':'day3','label':'Día 3 · Empuje','startedAt':now-172800000,'endedAt':now-169200000,'updatedAt':now-169200000,'status':'completed','completionKind':'complete','completedSeries':3,'totalSeries':22,'completedExercises':1,'skippedExercises':0,'warmupCompleted':True,'performance':[{'exerciseId':'press','exerciseName':'Press pecho','setKey':'e1s1','setNumber':1,'reps':8,'load':30,'loadUnit':'kg','loadKg':30,'updatedAt':now-169200000}],'warmupPerformance':[]}]}}
 result=p.evaluate("payload=>window.TrainingProgressStore.previewImport(payload)",payload);p.evaluate("payload=>window.TrainingProgressStore.importData(payload)",payload)
 p.reload(wait_until='domcontentloaded');p.wait_for_function("!document.documentElement.classList.contains('gymratik-loading')");p.get_by_role('link',name='Progreso',exact=True).click();p.wait_for_function("document.body.dataset.view==='progress'");p.locator('#gk-rewards').wait_for()
 print('reward',p.locator('#gk-rewards').inner_text())
 history=p.evaluate("async()=>window.TrainingProgressStore.getHistory()")
 assert len(history)>=2 and all(s.get('profileId')=='local-default' for s in history)
 print('history-api',len(history),[s['sessionId'] for s in history])
 p.locator('#gk-history').wait_for(state='visible',timeout=5000)
 visible=p.locator('#gk-history').inner_text()
 assert 'Día 1' in visible and 'Día 3' in visible,visible[:400]
 p.locator('.gk-performance-details summary').first.click()
 assert '20 kg' in p.locator('.gk-history-card').first.inner_text()
 p.set_viewport_size({'width':320,'height':740});p.get_by_label('Periodo de la gráfica').select_option('30')
 assert p.locator('.gk-history-chart svg').get_attribute('viewBox')=='0 0 360 132'
 assert p.locator('.gk-history-chart svg').evaluate('(svg)=>svg.getBoundingClientRect().right<=window.innerWidth'), 'la gráfica desborda el viewport móvil'
 assert 'series registradas en últimos 30 días' in p.locator('.gk-chart-summary').inner_text()
 p.get_by_label('Filtrar sesiones').select_option('complete')
 assert '2 sesiones en el historial' in p.locator('.gk-history-status').inner_text()
 collection=p.locator('#gk-rewards details');collection.locator('summary').click();p.get_by_role('button',name='Equipo',exact=True).click()
 p.get_by_role('button',name='Equipar: Visera',exact=True).click(timeout=3000)
 p.wait_for_function("document.querySelector('#gk-rewards .gk-loadout')?.textContent.includes('Accesorio: Visera')")
 profile=p.evaluate("async()=>window.TrainingProgressStore.getProfile()")
 assert profile['cosmeticLoadout']['accessoryId']=='A001'
 backup=p.evaluate("async()=>window.TrainingProgressStore.exportData()")
 assert backup['schemaVersion']==5 and backup['profile']['schemaVersion']==4
 p.evaluate("payload=>window.TrainingProgressStore.importData(payload)",backup)
 imported=p.evaluate("async()=>window.TrainingProgressStore.getProfile()")
 assert imported['cosmeticLoadout']['accessoryId']=='A001'
 p.reload(wait_until='domcontentloaded');p.wait_for_function("!document.documentElement.classList.contains('gymratik-loading')")
 restored=p.evaluate("async()=>window.TrainingProgressStore.getProfile()")
 assert restored['cosmeticLoadout']['accessoryId']=='A001'
 print('preview',result,'reward',p.locator('#gk-rewards').inner_text().splitlines()[0],'history-sessions',len(history),'history-filter','complete','backup-schema',backup['schemaVersion'],'equip-persisted',restored['cosmeticLoadout']['accessoryId'],'errors',errors)
 c.close();b.close()

\n