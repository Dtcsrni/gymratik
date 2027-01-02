import {catalog} from './catalog.mjs';

const ranks = ['Iniciado','Aprendiz','Constante','Atleta','Avanzado','Élite','Maestro','Campeón','Titán','Leyenda'];
const totals = {day1:23, day2:23, day3:22, day4:22};
export const thresholds = Array.from({length:101}, (_,n) =>
  5 * Math.round((500000*n + 16216*n*n) / 5000));
const cycle = thresholds[100];

export function levelFor(xp) {
  if (!Number.isSafeInteger(xp) || xp < 0) throw new RangeError('XP inválida');
  const current = xp % cycle;
  const level = thresholds.findIndex(t => t > current);
  return {xp, prestige:Math.floor(xp/cycle), level, stage:Math.ceil(level/5),
    rank:ranks[Math.floor((level-1)/10)], remaining:thresholds[level]-current};
}

function calendar(timestamp) {
  if (!Number.isFinite(timestamp) || timestamp <= 0) return null;
  const d = new Date(timestamp);
  if (Number.isNaN(d.valueOf())) return null;
  const month = d.getFullYear()+'-'+(d.getMonth()+1);
  const day = month+'-'+d.getDate();
  d.setHours(12,0,0,0);
  d.setDate(d.getDate() - (d.getDay()+6)%7);
  return {day, month, week:d.getFullYear()+'-'+d.getMonth()+'-'+d.getDate()};
}

function latest(records, profileId) {
  const sessions = new Map();
  for (const s of records) {
    if (!s?.sessionId || (s.profileId || 'local-default') !== profileId ||
        !Object.hasOwn(totals,s.routineId)) continue;
    const id = JSON.stringify([s.routineId,s.sessionId]);
    const prior = sessions.get(id);
    if (!prior || (s.updatedAt || 0) > (prior.updatedAt || 0)) sessions.set(id,s);
  }
  return sessions.values();
}

const increment = (map,key,n) => map.set(key,(map.get(key)||0)+n);
function peak(map) {
  let max=0;
  for(const count of map.values()) max=Math.max(count,max);
  return max;
}

export function project(records,profileId='local-default',now=Date.now()) {
  const days=new Map(), weeks=new Map(), months=new Map();
  const rotations = [0,0,0,0];
  let xp=0, sets=0, complete=0, flagged=0;
  for (const s of latest(records,profileId)) {
    const count=s.completedSeries;
    const exercises=s.completedExercises ?? 0;
    const limit=s.totalSeries ?? totals[s.routineId];
    if (![count,exercises,limit].every(Number.isSafeInteger) || count<0 ||
        count>limit || limit<=0 || exercises<0 || exercises>7 || exercises>count) {
      flagged++;
      continue;
    }
    const full = s.status==='completed' && s.completionKind==='complete' &&
      count===s.totalSeries && s.skippedExercises===0;
    xp += count*10 + exercises*25 + (s.warmupCompleted===true?10:0) + (full?100:0);
    sets+=count;
    if (full) {
      complete++;
      rotations[Number(s.routineId.slice(-1))-1]++;
    }
    const date=calendar(s.startedAt);
    if (!date || !count) continue;
    if(!days.has(date.day)) increment(weeks,date.week,1);
    increment(days,date.day,count);
    increment(months,date.month,full?1:0);
  }
  const metrics=[days.size,sets,complete,...rotations,weeks.size,months.size,Math.min(...rotations)];
  const maxima=[peak(weeks),peak(days),peak(months)];
  const today=calendar(now);
  const active=[weeks.get(today?.week)||0,days.get(today?.day)||0,months.get(today?.month)||0];
  const state=levelFor(xp);
  const unlocked=new Set();
  const values={};
  const bestValues={};
  const periodIndex={semana:0,día:1,mes:2};
  for(const item of catalog) {
    if(item.level && item.level<=state.level) unlocked.add(item.id);
    if(!item.goal) continue;
    const period=item.period?periodIndex[item.period]:undefined;
    if(item.period&&period===undefined)throw new Error(`Periodo de misión desconocido: ${item.period}`);
    if(item.period&&period!==item.metric)throw new Error(`La métrica no corresponde al periodo de misión: ${item.id}`);
    values[item.id]=(item.period?active:metrics)[item.metric];
    bestValues[item.id]=(item.period?maxima:metrics)[item.metric];
    if (bestValues[item.id] >= item.goal) {
      unlocked.add(item.id);
      if(item.reward) unlocked.add(item.reward);
    }
  }
  return {...state,metrics,values,bestValues,unlocked,flagged};
}
