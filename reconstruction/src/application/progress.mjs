import {catalog} from '../domain/catalog.mjs';
import {project} from '../domain/progress.mjs';
import {readLocalSnapshot,writeLocalProfile} from '../adapters/progress-store.mjs';

export async function loadProgress(){
  const snapshot=await readLocalSnapshot();
  return {...snapshot,state:project(snapshot.data.sessions,snapshot.profile.profileId)};
}

export async function loadHistoryRecords(){
  const snapshot=await readLocalSnapshot();
  return snapshot.data.sessions.filter(session=>(session.profileId||'local-default')===snapshot.profile.profileId);
}

export async function equipCosmetic(profile,state,kind,itemId){
  const field={A:'accessoryId',E:'petId',T:'themeId'}[kind];
  const item=catalog.find(entry=>entry.id===itemId&&entry.id.startsWith(kind));
  if(!field||!item||!state.unlocked.has(itemId))throw new Error('Ese elemento todavía no está desbloqueado.');
  const cosmeticLoadout={themeId:null,accessoryId:null,petId:null,...profile.cosmeticLoadout,[field]:itemId};
  const saved=await writeLocalProfile({...profile,cosmeticLoadout});
  return saved.profile;
}
