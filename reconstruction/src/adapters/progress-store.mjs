function store(){
  const value=window.TrainingProgressStore;
  if(!value)throw new Error('El almacenamiento local de Gymratik no está disponible.');
  return value;
}

export function readLocalSnapshot(){
  return store().exportData();
}

export function writeLocalProfile(profile){
  return store().saveProfile(profile);
}
