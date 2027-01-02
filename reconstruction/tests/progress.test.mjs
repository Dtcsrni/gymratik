import {test} from 'node:test';
import assert from 'node:assert/strict';
import {project,thresholds,levelFor} from '../src/domain/progress.mjs';
import {catalog} from '../src/domain/catalog.mjs';

function session(i,overrides={}) {
  const totalSeries=i%4<2?23:22;
  return {sessionId:String(i),routineId:'day'+(1+i%4),startedAt:+new Date(2024,0,1+i,12),
    totalSeries,completedSeries:totalSeries,completedExercises:7,warmupCompleted:true,
    status:'completed',completionKind:'complete',skippedExercises:0,...overrides};
}
test('catálogo único y conectado',()=>{
  assert.equal(new Set(catalog.map(x=>x.id)).size,400);
  for(const [prefix,count] of Object.entries({I:200,M:100,A:60,T:20,E:20}))
    assert.equal(catalog.filter(x=>x.id.startsWith(prefix)).length,count);
  assert.equal(new Set(catalog.filter(x=>x.reward).map(x=>x.reward)).size,100);
});
test('umbrales y prestigio',()=>{
  assert.equal(thresholds[1],515);
  assert.equal(thresholds[50],65540);
  assert.equal(thresholds[99],208435);
  assert.equal(thresholds[100],212160);
  assert.deepEqual([levelFor(0).prestige,levelFor(0).level,levelFor(0).stage],[0,1,1]);
  for(let i=0;i<100;i++) {
    assert.equal(levelFor(thresholds[i]).level,i+1);
    assert.equal(levelFor(thresholds[i+1]-1).level,i+1);
  }
  assert.equal(levelFor(212155).stage,20);
  assert.equal(levelFor(212160).stage,1);
  assert.equal(levelFor(424320).prestige,2);
});
test('historial completo, duplicados, corrección y restauración',()=>{
  const all=Array.from({length:416},(_,i)=>session(i));
  const state=project(all);
  assert.equal(state.xp,212160);
  assert.equal(state.prestige,1);
  assert.deepEqual(project([...all,...all]),state);
  const correction={...all[0],updatedAt:1,completionKind:'partial'};
  assert.equal(project([...all,correction]).prestige,0);
  assert.deepEqual(project(JSON.parse(JSON.stringify(all))),state);
  assert.equal(project(all.slice(0,4)).xp,2040);
  const corrected={...all[0],updatedAt:all[0].startedAt+1000,completionKind:'partial',completedSeries:22,skippedExercises:1};
  const recorrected=project([...all,corrected]);
  assert.equal(recorrected.prestige,0);
  assert.equal(recorrected.xp,state.xp-110);
  assert.equal(project([...all,corrected,{...corrected,updatedAt:corrected.updatedAt+1,completionKind:'complete',completedSeries:23,skippedExercises:0}]).xp,state.xp);
});
test('no premiar un cierre parcial ni duplicar ejercicios',()=>{
  const p=session(0,{completionKind:'partial'});
  assert.equal(project([p]).xp,415);
  assert.equal(project([p]).metrics[2],0);
  const days=[0,1,5,2].map(i=>session(i));
  assert.ok(!project(days).unlocked.has('I181'));
  assert.ok(project([...days,session(3)]).unlocked.has('I181'));
});
test('ventanas locales, caducidad y fechas ausentes',()=>{
  const partial=(i,n)=>session(i,{completedSeries:n,completedExercises:0,completionKind:'partial'});
  const days=[partial(6,4),partial(7,1)];
  const a=project(days);
  assert.ok(!a.unlocked.has('M012')&&!a.unlocked.has('M002'));
  const b=project([...days,partial(8,5)],undefined,+new Date(2026,5,1));
  assert.ok(b.unlocked.has('M012')&&b.unlocked.has('M002'));
  assert.equal(b.values.M012,0);
  assert.equal(b.bestValues.M012,5);
  assert.equal(b.bestValues.M002,2);
  assert.ok(!project([session(1,{startedAt:0})]).unlocked.has('M011'));
  assert.ok(!project([session(1,{profileId:'other'})]).xp);
});

test('retroactividad sin límite de presentación de 50 sesiones',()=>{
  const oldest=session(0,{sessionId:'oldest-earned-record',startedAt:+new Date(2000,0,1,12)});
  const recent=Array.from({length:50},(_,i)=>session(i+500,{sessionId:`recent-${i}`,startedAt:+new Date(2026,0,1+i,12)}));
  const state=project([...recent,oldest]);
  assert.equal(state.xp,recent.reduce((sum,item)=>sum+item.completedSeries*10+7*25+10+100,515));
  assert.ok(state.unlocked.has('I001'));
  assert.deepEqual(project([...recent,oldest]).unlocked,state.unlocked);
});
