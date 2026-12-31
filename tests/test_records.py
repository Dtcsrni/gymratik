import unittest
import subprocess
import json
import re
from pathlib import Path


ROOT = Path(__file__).parents[1]


class RecordsScreenContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.page = (ROOT / "records.html").read_text(encoding="utf-8")
        cls.script = (ROOT / "records.js").read_text(encoding="utf-8")
        cls.style = (ROOT / "records.css").read_text(encoding="utf-8")
        cls.home = (ROOT / "index.html").read_text(encoding="utf-8")

    def test_homepage_links_to_full_read_only_records_view(self):
        self.assertIn('href="./records.html"', self.home)
        self.assertIn('id="progressWeekSessions"', self.home)
        self.assertIn('series de hoy', self.home)
        self.assertIn('sesiones esta semana', self.home)
        self.assertIn('startedAt >= weekStart && startedAt < weekEnd', self.home)
        self.assertIn('Number(session.completedSeries) > 0', self.home)

    def test_mobile_navigation_is_present_and_marks_history_as_current(self):
        nav = self.page.split('<nav class="mobile-primary-nav"', 1)[1].split('</nav>', 1)[0]
        self.assertIn('aria-label="Navegación principal"', nav)
        self.assertIn('href="./records.html" aria-current="page"', nav)
        self.assertIn('href="./#routines"', nav)
        self.assertIn('href="./#progress"', nav)
        self.assertIn('href="./#profile"', nav)
        self.assertIn('href="./app-navigation.css"', self.page)

    def test_records_disables_mobile_page_zoom(self):
        viewport = re.search(r'<meta name="viewport" content="([^"]+)"', self.page)
        self.assertIsNotNone(viewport)
        self.assertIn("width=device-width", viewport.group(1))
        self.assertIn("maximum-scale=1", viewport.group(1))
        self.assertIn("user-scalable=no", viewport.group(1))

    def test_hidden_page_pauses_css_animations(self):
        self.assertIn(':root[data-page-hidden="true"] *', (ROOT / "display-mode.css").read_text(encoding="utf-8"))
        self.assertIn("document.documentElement.dataset.pageHidden = String(document.hidden)", self.script)

    def test_records_refresh_when_local_profile_changes_in_another_tab(self):
        self.assertIn("window.addEventListener('training-profile-updated', refresh)", self.script)

    def test_records_screen_offers_periods_and_useful_metrics(self):
        for marker in ('value="7"', 'value="30"', 'value="all"', 'id="sessionComparison"', 'id="periodComparison"', 'id="weeklyChart"', 'id="dailyChart"', 'id="monthlyChart"', 'id="exerciseLoads"', 'id="routineBreakdown"', 'id="sessionHistory"'):
            self.assertIn(marker, self.page)
        for marker in ('statSessions', 'statSets', 'statReps', 'statDays'):
            self.assertIn(f'id="{marker}"', self.page)

    def test_milestones_use_local_mascots_and_explain_validation_bounds(self):
        for marker in ('id="heroLoad"', 'id="milestoneExercises"', 'id="milestonePrs"', 'id="milestoneCorrections"', 'id="milestoneList"', 'id="reviewList"'):
            self.assertIn(marker, self.page)
        self.assertIn('states-v1/female-strength.png', self.page)
        self.assertIn('states-v1/male-strength.png', self.page)
        self.assertIn('25&nbsp;%–250&nbsp;%', self.page)
        self.assertIn('id="loadValidationMethod"', self.page)
        self.assertIn('Cómo se validan las cargas', self.page)
        self.assertIn('no hay referencia para el ejercicio', self.page)
        self.assertIn('los datos originales no se borran', self.page)
        self.assertIn('.validation-method summary { display:flex;', self.style)
        self.assertIn('prefers-reduced-motion:reduce', self.style)
        self.assertIn('transform:translateY', self.style)
        self.assertIn('opacity:', self.style)

    def test_analytics_explain_period_cutoffs_and_use_accessible_animations(self):
        self.assertIn('mismo día y hora de la semana anterior', self.page)
        self.assertIn('role="img" aria-label="Gráfica diaria', self.page)
        self.assertIn('role="img" aria-label="Gráfica mensual', self.page)
        self.assertIn('prefers-reduced-motion:reduce', self.style)
        self.assertIn('@keyframes bar-rise', self.style)
        self.assertIn('Semana en curso · mismo tramo', self.script)
        self.assertIn('Mes en curso · mismo tramo', self.script)
        self.assertIn('Última sesión frente a la anterior', self.page)

    def test_records_are_read_from_local_store_without_mutation_or_html_injection(self):
        self.assertIn('TrainingProgressStore.getHistoryWindow', self.script)
        self.assertIn('GymratikInstallGate?.isInstalled()', self.script)
        self.assertIn('node.textContent = String(text)', self.script)
        self.assertNotIn('.innerHTML', self.script)
        self.assertNotIn('TrainingProgressStore.clear', self.script)
        self.assertNotIn('TrainingProgressStore.capture', self.script)
        self.assertNotIn('TrainingProgressStore.save', self.script)

    def test_milestone_analysis_is_shared_for_the_same_history_snapshot(self):
        self.assertIn('const milestoneValidationCache = new WeakMap()', self.script)
        self.assertIn('function milestoneValidationFor(sessions)', self.script)
        self.assertIn('milestoneValidationCache.get(sessions)', self.script)
        self.assertIn('milestoneValidationCache.set(sessions, result)', self.script)
        self.assertIn('milestoneValidationFor(sessions)', self.script)
        self.assertIn('milestoneValidationFor(allSessions)', self.script)
        self.assertGreaterEqual(self.script.count('milestoneValidationFor(allSessions)'), 2)

    def test_records_replace_loading_copy_when_local_history_is_unavailable(self):
        script = r"""
const fs = require('fs'), vm = require('vm'), assert = require('assert');
const source = fs.readFileSync(process.argv[1], 'utf8');
function renderCase(installed, getHistory) {
  const elements = Object.fromEntries(['dataStatus','recordsContent','periodFilter','milestoneStatus'].map(id => [id, {
    id, textContent: id === 'milestoneStatus' ? 'Preparando tus hitos…' : '', hidden: false, dataset: {}, value: '30',
    listeners: {}, addEventListener(name, callback) { this.listeners[name] = callback; }
  }]));
  const document = { documentElement: { dataset: {} }, hidden: false, querySelector(selector) { return elements[selector.slice(1)]; }, addEventListener() {} };
  const window = {
    addEventListener() {},
    GymratikInstallGate: { isInstalled: () => installed },
    TrainingProgressStore: { getHistoryWindow: async () => ({ recent: await getHistory(), window: await getHistory() }), getProfile: () => Promise.resolve({ units: 'metric' }) }
  };
  vm.runInNewContext(source, { window, document, console: { error(...args) { process.stderr.write(args.map(value => value?.stack || String(value)).join(' ')); } }, Date, Intl, Map, Set, Number, Math, String, Array, Object, JSON });
  return elements;
}
(async () => {
  const uninstalled = renderCase(false, () => Promise.resolve([]));
  assert.match(uninstalled.milestoneStatus.textContent, /PWA instalada/);
  assert.doesNotMatch(uninstalled.milestoneStatus.textContent, /Preparando/);
  assert.strictEqual(uninstalled.dataStatus.dataset.state, 'notice');
  assert.strictEqual(uninstalled.milestoneStatus.dataset.state, 'notice');
  assert.strictEqual(uninstalled.recordsContent.hidden, true);
  const unavailable = renderCase(true, () => Promise.reject(new Error('IndexedDB no disponible')));
  await new Promise(resolve => setTimeout(resolve, 0));
  assert.match(unavailable.milestoneStatus.textContent, /no se pudieron preparar tus hitos/i);
  assert.doesNotMatch(unavailable.milestoneStatus.textContent, /Preparando/);
  assert.match(unavailable.dataStatus.textContent, /Tu información no se modificó/);
  assert.strictEqual(unavailable.dataStatus.dataset.state, 'error');
  assert.strictEqual(unavailable.milestoneStatus.dataset.state, 'error');
  assert.strictEqual(unavailable.recordsContent.hidden, true);
  const blocked = renderCase(true, () => Promise.reject(new Error('IndexedDB está bloqueada por otra pestaña')));
  await new Promise(resolve => setTimeout(resolve, 0));
  assert.match(blocked.dataStatus.textContent, /bloqueada por otra pestaña/i);
  assert.match(blocked.dataStatus.textContent, /vuelve a intentarlo/i);
  assert.strictEqual(blocked.dataStatus.dataset.state, 'error');
  console.log(JSON.stringify({ ok: true }));
})().catch(error => { console.error(error); process.exit(1); });
""".replace("process.argv[1]", json.dumps(str(ROOT / "records.js")))
        result = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {"ok": True})

    def test_records_screen_is_mobile_responsive_and_respects_reduced_motion(self):
        self.assertIn('@media(max-width:460px)', self.style)
        self.assertIn('@media(prefers-reduced-motion:reduce)', self.style)
        self.assertIn('min-width:320px', self.style)

    def test_records_use_shared_oled_palette_and_display_preference(self):
        self.assertIn('<meta name="theme-color" content="#000000">', self.page)
        self.assertIn('<script src="./display-preferences.js"></script>', self.page)
        self.assertIn('<link rel="stylesheet" href="./display-mode.css">', self.page)
        self.assertLess(self.page.index('<meta charset="utf-8">'), self.page.index('<meta name="theme-color" content="#000000">'))
        self.assertLess(self.page.index('<meta name="theme-color" content="#000000">'), self.page.index('<script src="./display-preferences.js"></script>'))
        self.assertLess(self.page.index('<script src="./display-preferences.js"></script>'), self.page.index('<link rel="stylesheet" href="./records.css">'))
        self.assertEqual(self.page.count('<link rel="stylesheet" href="./ui-system.css">'), 1)
        self.assertIn('<body data-ui-surface="records">', self.page)

    def test_records_statuses_use_text_and_visual_state_tokens(self):
        self.assertIn('data-state="loading"', self.page)
        self.assertIn("status.dataset.state = sessions.length > 0 ? 'ready' : 'empty'", self.script)
        self.assertIn("status.dataset.state = 'notice'", self.script)
        self.assertIn("status.dataset.state = 'error'", self.script)
        shared_styles = (ROOT / 'ui-system.css').read_text(encoding='utf-8')
        self.assertIn('.status[data-state="ready"]::before', shared_styles)
        self.assertIn('.status[data-state="error"]::before', shared_styles)

    def test_records_visual_refresh_matches_shared_palette_and_touch_targets(self):
        self.assertIn('--cyan:var(--gk-color-accent-secondary)', self.style)
        self.assertIn('.back-link { min-height:46px', self.style)
        self.assertIn('.session-list summary { min-height:54px; }', self.style)
        self.assertIn(':where(a,button,input,select,summary,[tabindex]):focus-visible', self.style)

    def test_period_comparisons_aggregate_four_ranges_in_one_session_pass(self):
        self.assertIn('const stats = aggregatePeriodStats(sessions, ranges);', self.script)
        self.assertNotIn('statsInRange(', self.script)
        match = re.search(r'^  function aggregatePeriodStats\(sessions, ranges\) \{.*?^  \}', self.script, re.M | re.S)
        self.assertIsNotNone(match)
        runtime = r"""
const assert = require('node:assert/strict');
const number = value => Math.max(0, Math.round(Number(value) || 0));
const dateOf = session => Number(session?.startedAt) || Number(session?.updatedAt) || Number(session?.endedAt) || 0;
const safeRecords = session => Array.isArray(session?.performance) ? session.performance.filter(item => item && typeof item === 'object') : [];
__HELPER__
const start = Date.UTC(2026,5,15,12);
const sessions = [
  {sessionId:'left',startedAt:start,completedSeries:2,performance:[{reps:8},{reps:9}]},
  {sessionId:'overlap',startedAt:start+3600000,completedSeries:3,performance:[{reps:10}]},
  {sessionId:'fallback-date',startedAt:0,updatedAt:start+7200000,completedSeries:1,performance:[{reps:5}]},
  {sessionId:'right-boundary',startedAt:start+14400000,completedSeries:1,performance:[]},
  {sessionId:'zero-series',startedAt:start+3600000,completedSeries:0,performance:[{reps:20}]},
  {sessionId:'outside',startedAt:start+14400001,completedSeries:4,performance:[{reps:40}]},
];
const result = aggregatePeriodStats(sessions, {
  current:{from:start,through:start+10800000},
  previous:{from:start+3600000,through:start+14400000},
});
assert.deepEqual(result.current,{sessions:3,sets:6,reps:32,days:1});
assert.deepEqual(result.previous,{sessions:3,sets:5,reps:15,days:1});
console.log(JSON.stringify(result));
""".replace('__HELPER__', match.group(0))
        result = subprocess.run(['node', '-e', runtime], cwd=ROOT, capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(result.stdout), {
            'current': {'sessions': 3, 'sets': 6, 'reps': 32, 'days': 1},
            'previous': {'sessions': 3, 'sets': 5, 'reps': 15, 'days': 1},
        })

    def test_records_render_correctly_from_synthetic_local_history(self):
        script = r"""
const assert = require('node:assert/strict');
const ids = ['dataStatus','recordsContent','periodFilter','statSessions','statSets','statReps','statDays','sessionComparisonHint','sessionComparison','periodComparison','weeklyChart','dailyChart','dailyTrendSummary','monthlyChart','monthlyTrendSummary','exerciseLoads','routineBreakdown','sessionHistory','historyCount','heroLoad','heroLoadContext','milestoneStatus','milestoneSessionCount','milestoneExercises','milestonePrs','milestoneCorrections','milestoneList','reviewDetails','reviewList','reviewCount'];
class Element {
  constructor(id='') { this.id=id; this.children=[]; this.dataset={}; this.style={}; this.classList={items:[],add(value){this.items.push(value);}}; this.hidden=false; this.value='30'; this.textContent=''; this.listeners={}; }
  append(...items) { this.children.push(...items); }
  replaceChildren(...items) { this.children=[...items]; }
  setAttribute(name,value) { this[name]=value; }
  addEventListener(name,fn) { this.listeners[name]=fn; }
}
const elements = Object.fromEntries(ids.map(id => [id,new Element(id)]));
elements.heroArt = new Element('hero-art');
global.document = { documentElement:{dataset:{}}, hidden:false, querySelector:s=>s === '.hero-art' ? elements.heroArt : elements[s.slice(1)], createElement:()=>new Element(), createElementNS:()=>new Element(), addEventListener(){} };
const now = Date.now();
let historyRows = [];
const windowListeners = {};
const session = (sessionId, offset, load, reps=8, otherRecords=[]) => ({sessionId,routineId:'day1',label:'Día 1 · Tirón',startedAt:now-offset,updatedAt:now-offset,status:'completed',completedSeries:2,totalSeries:3,performance:[{exerciseId:'row',exerciseName:'Remo horizontal en máquina',setNumber:1,reps,load,loadUnit:'kg',loadKg:load},...otherRecords]});
historyRows = [
  session('fixture-1',5000,20,8,[{exerciseId:'row',exerciseName:'Remo horizontal en máquina',setNumber:2,reps:10,load:2,loadUnit:'kg',loadKg:2}]),
  session('fixture-2',4000,22.5,7),
  session('fixture-3',3000,80),
  session('fixture-4',2000,20),
  session('fixture-5',1000,12.5),
];
let analysisRows = [...historyRows, ...Array.from({length:65}, (_,index) => ({...session(`window-${index}`,120*86400000 + index*1000,20), performance:[]}))];
global.window = { addEventListener(name, callback){ windowListeners[name]=callback; }, GymratikInstallGate:{isInstalled:()=>true}, TrainingProgressStore:{getHistory:async limit=>{
  assert.equal(limit,50);
  return historyRows;
},getHistoryWindow:async(cutoff,limit)=>{assert.ok(cutoff>0);assert.equal(limit,50);return {recent:historyRows,window:analysisRows};},getProfile:async()=>({units:'metric',sex:'female'}),capture(){throw new Error('la vista no debe escribir');},clearAll(){throw new Error('la vista no debe borrar');}} };
require(__SCRIPT__);
setTimeout(async()=>{
  assert.equal(elements.statSessions.textContent,'5');
  assert.equal(elements.statSets.textContent,'10');
  assert.equal(elements.statReps.textContent,'49');
  assert.equal(elements.statDays.textContent,'1');
  assert.equal(elements.historyCount.textContent,'5');
  assert.equal(elements.exerciseLoads.children[0].children[1].textContent,'22.5 kg · 49.6 lb');
  assert.equal(elements.routineBreakdown.children.length,1);
  assert.equal(elements.sessionComparison.children.length,1);
  assert.equal(elements.sessionComparison.children[0].className,'session-pair-card');
  assert.equal(elements.periodComparison.children.length,2);
  assert.equal(elements.weeklyChart.children.length,12);
  assert.equal(elements.dailyChart.children.length,14);
  assert.equal(elements.monthlyChart.children.length,6);
  assert.match(elements.monthlyChart['aria-label'], /65 sesiones/);
  assert.match(elements.dailyTrendSummary.textContent,/series en \d+ día(?:s)? activ(?:o|os)/);
  assert.match(elements.monthlyTrendSummary.textContent,/mes anterior completo/);
  assert.equal(elements.heroLoad.textContent,'22.5 kg · 49.6 lb');
  assert.equal(elements.milestoneExercises.textContent,'1');
  assert.equal(elements.milestonePrs.textContent,'1');
  assert.equal(elements.milestoneCorrections.textContent,'3');
  assert.equal(elements.milestoneList.children.length,1);
  assert.equal(elements.milestoneList.children[0].children[4].children[0].role, 'img');
  assert.match(elements.milestoneList.children[0].children[4].children[1].textContent, /Δ última captura −2.5 kg/);
  assert.match(elements.milestoneList.children[0].children[3].children[0].textContent, /\+12.5 %/);
  assert.equal(elements.reviewList.children.length,3);
  const flaggedLowSet = elements.sessionHistory.children[0].children[1].children[1];
  assert.equal(flaggedLowSet.classList.items.includes('review-row'),true);
  assert.equal(elements.sessionHistory.children[0].children[1].children[0].classList.items.includes('review-row'),false);
  const flaggedHistoryRow = elements.sessionHistory.children[2].children[1].children[0];
  assert.equal(flaggedHistoryRow.classList.items.includes('review-row'),true);
  assert.equal(flaggedHistoryRow.children[1].children[0].textContent,'Revisar · no cuenta para hitos');
  assert.equal(elements.heroArt.dataset.sex,'female');
  assert.equal(elements.recordsContent.hidden,false);
  assert.equal(elements.dataStatus.dataset.state,'ready');
  historyRows = [session('fixture-old',40*86400000,20)];
  analysisRows = historyRows;
  elements.periodFilter.value = '7';
  await windowListeners.pageshow();
  assert.equal(elements.dataStatus.dataset.state,'empty');
  assert.match(elements.dataStatus.textContent,/No hay sesiones en este periodo/);
  historyRows = [];
  analysisRows = [];
  await windowListeners.pageshow();
  assert.equal(elements.dataStatus.dataset.state,'empty');
  assert.match(elements.dataStatus.textContent,/Aún no hay sesiones registradas/);
  assert.equal(elements.milestoneStatus.dataset.state,'empty');
},20);
""".replace("__SCRIPT__", json.dumps(str(ROOT / "records.js")))
        result = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
