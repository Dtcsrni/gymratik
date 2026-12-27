"""Inyecta el selector visual de discos en las cuatro rutinas autocontenidas."""

from __future__ import annotations

import re


STYLE = r'''<style data-enhancement="plate-picker-v1">
.platePickerToggle{display:flex;align-items:center;gap:.65rem;width:100%;min-height:52px;margin-top:.45rem;padding:.62rem .8rem;border:1px solid rgba(105,215,255,.38);border-radius:.9rem;background:linear-gradient(110deg,#102f40,#0a2233);color:#e8faff;font:inherit;font-size:.88rem;font-weight:900;text-align:left;cursor:pointer;box-shadow:inset 0 1px rgba(255,255,255,.06);transition:border-color .2s ease,background .2s ease,transform .2s ease}
.platePickerToggle:hover{border-color:rgba(105,215,255,.75);background:linear-gradient(110deg,#123b4a,#0b293a)}.platePickerToggle:active{transform:scale(.99)}
.platePickerApplied{display:flex;align-items:center;gap:.32rem;min-width:0;min-height:0;margin:.35rem 0 0;padding:.25rem .3rem;border:1px solid rgba(101,242,221,.24);border-radius:.62rem;background:rgba(5,25,37,.6)}.platePickerApplied[hidden]{display:none!important}.platePickerAppliedLabel{flex:none;color:#93b8c4;font-size:.62rem;font-weight:850}.platePickerAppliedPieces{display:flex;flex-wrap:wrap;align-items:center;gap:.25rem;min-width:0}.platePickerAppliedPiece{display:inline-flex;align-items:center;gap:.12rem;padding:.12rem .28rem;border:1px solid rgba(101,242,221,.25);border-radius:999px;background:rgba(101,242,221,.07);color:#dffbf6;font-size:.62rem;font-weight:950;white-space:nowrap}.platePickerAppliedPiece[data-unit="lb"]{border-color:rgba(143,199,255,.32);color:#dceeff}.platePickerAppliedPiece img{width:20px;height:20px;object-fit:contain}
.platePickerToggle:focus-visible,.platePickerOption:focus-visible,.platePickerRemove:focus-visible,.platePickerAction:focus-visible,.platePickerDismiss:focus-visible{outline:3px solid #65f2dd;outline-offset:3px}
.platePickerToggleLabel{display:flex;align-items:center;gap:.55rem}.platePickerToggleLabel svg{width:20px;height:20px;color:#65f2dd}.platePickerToggleTotal{margin-left:auto;color:#81f3de;font-size:.8rem;font-weight:950;font-variant-numeric:tabular-nums;text-align:right}
.platePicker,.platePicker *{box-sizing:border-box}.platePicker:not([open]){display:none!important}.platePicker{position:fixed;inset:0;display:grid;grid-template-areas:"header header" "catalog selection" "actions actions";grid-template-columns:minmax(0,1.32fr) minmax(230px,.68fr);grid-template-rows:auto minmax(0,1fr) auto;gap:.85rem;width:min(900px,calc(100vw - 2rem));max-width:900px;max-height:min(86dvh,820px);margin:auto;padding:1rem;border:1px solid rgba(105,215,255,.32);border-radius:1.25rem;background:radial-gradient(ellipse at 100% 0,rgba(30,120,145,.18),transparent 42%),linear-gradient(145deg,#0a2030,#061725);color:#effaff;box-shadow:0 28px 90px rgba(0,0,0,.58),inset 0 1px rgba(255,255,255,.055);overflow:hidden}
.platePicker[open]{animation:platePickerEnter .26s cubic-bezier(.2,.85,.3,1) both}.platePicker::backdrop{background:rgba(1,10,17,.76);backdrop-filter:blur(5px);animation:platePickerBackdropIn .22s ease both}
.platePicker[data-closing="true"]::backdrop{animation:platePickerBackdropOut .18s ease both}
@keyframes platePickerEnter{from{opacity:0;transform:translateY(12px) scale(.975)}to{opacity:1;transform:translateY(0) scale(1)}}@keyframes platePickerBackdropIn{from{opacity:0}to{opacity:1}}@keyframes platePickerBackdropOut{from{opacity:1}to{opacity:0}}
.platePickerHeader{grid-area:header;display:flex;align-items:center;justify-content:space-between;gap:1rem;min-width:0}.platePickerEyebrow{margin:0 0 .15rem;color:#76dccf;font-size:.66rem;font-weight:950;letter-spacing:.14em;text-transform:uppercase}.platePickerTitle{margin:0;color:#f3fbff;font-size:clamp(1.1rem,2.2vw,1.45rem);font-weight:950;line-height:1.15}.platePickerHelp{margin:.22rem 0 0;color:#aac5d1;font-size:.78rem;font-weight:650;line-height:1.35}.platePickerDismiss{display:grid;place-items:center;flex:none;width:44px;height:44px;padding:0;border:1px solid rgba(156,195,211,.25);border-radius:50%;background:rgba(166,210,228,.08);color:#e6f8fd;font:inherit;font-size:1.55rem;line-height:1;cursor:pointer;transition:background .18s ease,transform .18s ease}.platePickerDismiss:hover{background:rgba(166,210,228,.16);transform:rotate(90deg)}
.platePicker .platePickerUnits{grid-area:catalog;display:grid!important;grid-template-columns:repeat(2,minmax(0,1fr));align-content:start;gap:.6rem;width:100%!important;min-width:0;min-height:0;overflow-y:auto;overscroll-behavior:contain;padding:.1rem .18rem .15rem 0;scrollbar-width:thin;scrollbar-color:rgba(105,215,255,.38) transparent}
.platePicker .platePickerUnit{display:grid!important;grid-template-columns:minmax(0,1fr)!important;align-content:start;gap:.46rem;min-width:0;padding:.58rem;border:1px solid rgba(139,179,196,.14);border-radius:.9rem;background:rgba(255,255,255,.025)}.platePickerUnitTitleRow{display:flex;align-items:center;justify-content:space-between;gap:.35rem;min-width:0}.platePickerUnitTitle{margin:0;color:#e7f5fa;font-size:.77rem;font-weight:950}.platePickerUnitBadge{display:grid;place-items:center;min-width:30px;height:24px;padding:0 .35rem;border:1px solid rgba(93,229,211,.4);border-radius:999px;background:rgba(47,187,172,.1);color:#74f3dc;font-size:.63rem;font-weight:1000;letter-spacing:.04em}.platePickerUnit[data-unit="lb"] .platePickerUnitBadge{border-color:rgba(117,181,245,.48);background:rgba(83,147,211,.12);color:#a6d3ff}.platePickerUnitTotal{grid-column:1/-1;min-height:1em;color:#82a3af;font-size:.64rem;font-weight:750}
.platePicker .platePickerGrid{display:grid!important;grid-template-columns:repeat(4,minmax(0,1fr))!important;gap:.32rem;width:100%!important;min-width:0}
.platePicker .platePickerItem{display:grid;grid-template-rows:minmax(0,1fr) 34px;gap:.1rem;min-width:0;min-height:108px;padding:.22rem;border:1px solid rgba(120,163,183,.2);border-radius:.78rem;background:linear-gradient(150deg,rgba(20,47,62,.84),rgba(7,24,37,.94));box-shadow:inset 0 1px rgba(255,255,255,.035);transition:border-color .18s ease,background .18s ease,transform .18s ease,box-shadow .18s ease}
.platePicker .platePickerItem[data-selected="true"]{border-color:rgba(101,242,221,.7);background:linear-gradient(155deg,rgba(17,76,75,.78),rgba(7,36,46,.98));box-shadow:0 0 0 1px rgba(101,242,221,.13),0 5px 18px rgba(54,218,193,.1),inset 0 1px rgba(255,255,255,.08)}.platePicker .platePickerItem.is-bumping{animation:platePickerBump .28s cubic-bezier(.2,.85,.3,1)}@keyframes platePickerBump{45%{transform:translateY(-4px) scale(1.04)}}
.platePicker .platePickerOption{position:relative;display:grid!important;grid-template-rows:minmax(0,1fr) auto;justify-items:center;align-items:center;gap:.1rem;width:100%;min-width:0;min-height:72px;padding:.12rem .05rem;border:0;border-radius:.6rem;background:transparent;color:#fff;font:inherit;cursor:pointer;touch-action:manipulation}.platePicker .platePickerOption:active .platePickerDiscAsset{transform:scale(.9) rotate(-5deg)}
.platePickerDiscFace{position:relative;display:grid;place-items:center;width:min(var(--plate-size,52px),100%);aspect-ratio:1;overflow:hidden;border:1px solid rgba(155,211,222,.32);border-radius:50%;background:radial-gradient(circle,#142733,#08141d 72%);box-shadow:0 4px 10px rgba(0,0,0,.3),inset 0 0 0 2px rgba(255,255,255,.035);transition:transform .18s cubic-bezier(.2,.85,.3,1),filter .18s ease}.platePickerDiscAsset{display:block;width:100%;height:100%;object-fit:contain;filter:drop-shadow(0 2px 3px rgba(0,0,0,.55));transition:transform .18s cubic-bezier(.2,.85,.3,1)}
.platePickerDiscValue{position:absolute;inset:auto 0 5px;color:#fff;font-size:.69rem;font-weight:1000;line-height:1;text-align:center;text-shadow:0 1px 4px #000,0 0 2px #000;white-space:nowrap}.platePickerDiscUnit{position:absolute;top:5px;right:4px;padding:.12rem .22rem;border:1px solid rgba(109,242,218,.72);border-radius:999px;background:#0d3b3b;color:#aaffed;font-size:.46rem;font-weight:1000;line-height:1;text-transform:uppercase;white-space:nowrap}.platePickerDiscFace[data-unit="lb"] .platePickerDiscUnit{border-color:rgba(143,199,255,.78);background:#153b5b;color:#dceeff}
.platePicker .platePickerCount{position:absolute;top:-.1rem;left:-.05rem;display:grid;place-items:center;min-width:23px;height:23px;padding:0 .25rem;border:1px solid rgba(3,27,35,.9);border-radius:999px;background:#70f1d7;color:#05252b;font-size:.67rem;font-weight:1000;line-height:1;box-shadow:0 2px 6px rgba(0,0,0,.35);transform:scale(.8);opacity:.82;transition:transform .18s ease,opacity .18s ease}.platePickerItem[data-selected="true"] .platePickerCount{transform:scale(1);opacity:1}.platePickerItem[data-unit="lb"] .platePickerCount{background:#9bcaff;color:#102b44}
.platePicker .platePickerRemove{display:flex;align-items:center;justify-content:center;gap:.2rem;width:100%;min-width:0;min-height:34px;padding:.15rem;border:0;border-radius:.52rem;background:rgba(255,255,255,.055);color:#b7cbd3;font:inherit;font-size:.68rem;font-weight:850;cursor:pointer;touch-action:manipulation}.platePicker .platePickerRemove:hover{background:rgba(255,214,145,.13);color:#ffe0a4}.platePickerRemove[hidden]{display:none!important}
.platePickerSelection{grid-area:selection;display:grid;align-content:start;gap:.55rem;min-width:0;padding:.85rem;border:1px solid rgba(101,242,221,.28);border-radius:1rem;background:linear-gradient(145deg,rgba(10,47,57,.8),rgba(7,25,38,.98));box-shadow:inset 0 1px rgba(255,255,255,.045)}.platePickerSelectionTitle{color:#9bbbc7;font-size:.66rem;font-weight:950;letter-spacing:.12em;text-transform:uppercase}.platePickerComposition{display:flex;flex-wrap:wrap;align-content:flex-start;gap:.34rem;min-height:34px}.platePickerCompositionEmpty{align-self:center;color:#809ba7;font-size:.76rem;font-weight:650}.platePickerChip{display:inline-flex;align-items:center;gap:.25rem;min-height:30px;padding:.18rem .4rem;border:1px solid rgba(101,242,221,.23);border-radius:999px;background:rgba(89,227,207,.08);color:#e9fbfd;font-size:.68rem;font-weight:900;white-space:nowrap}.platePickerChip[data-unit="lb"]{border-color:rgba(117,181,245,.3);background:rgba(83,147,211,.09)}.platePickerChip img{width:22px;height:22px;object-fit:contain}.platePickerTotal{display:block;color:#7af4dc;font-size:clamp(1.3rem,3vw,1.8rem);font-weight:1000;font-variant-numeric:tabular-nums;line-height:1.05}.platePickerConversion{color:#b9d5df;font-size:.78rem;font-weight:850;font-variant-numeric:tabular-nums}.platePickerTransfer{margin-top:auto;padding-top:.2rem;color:#cde3ea;font-size:.73rem;font-weight:800;line-height:1.4}.platePickerStatus{min-height:1em;margin:0;color:#ffda91;font-size:.69rem;font-weight:750;line-height:1.35}.platePickerSelection[data-updated="true"] .platePickerTotal{animation:platePickerTotalPulse .3s ease-out}@keyframes platePickerTotalPulse{45%{transform:scale(1.045);color:#d3fff5}}
.platePickerActions{grid-area:actions;display:grid;grid-template-columns:minmax(0,.8fr) minmax(0,.8fr) minmax(0,1.6fr);gap:.5rem;padding-top:.65rem;border-top:1px solid rgba(140,187,207,.12)}.platePickerAction{min-width:0;min-height:48px;padding:.48rem .62rem;border:1px solid rgba(105,215,255,.26);border-radius:.72rem;background:linear-gradient(145deg,#102e40,#0b2233);color:#dff4fb;font:inherit;font-size:.79rem;font-weight:900;line-height:1.18;cursor:pointer;transition:transform .18s ease,background .18s ease,border-color .18s ease}.platePickerAction:not(:disabled):active{transform:translateY(1px) scale(.99)}.platePickerActionPrimary{border-color:transparent;background:linear-gradient(105deg,#69efd1,#65d8ef);color:#06222b;box-shadow:0 5px 18px rgba(51,215,194,.15)}.platePickerAction:disabled{opacity:.48;cursor:not-allowed}
@media(max-width:680px){.platePicker{inset:auto 0 0;height:min(88dvh,780px);grid-template-areas:"header" "catalog" "selection" "actions";grid-template-columns:minmax(0,1fr);grid-template-rows:auto minmax(0,1fr) auto auto;gap:.6rem;width:min(100%,560px);max-width:none;max-height:min(88dvh,780px);margin:0 auto;padding:.85rem .75rem max(.75rem,env(safe-area-inset-bottom));border-radius:1.2rem 1.2rem 0 0}.platePicker[open]{animation:platePickerSheetEnter .28s cubic-bezier(.2,.85,.3,1) both}.platePicker[data-closing="true"]{animation:platePickerSheetExit .18s ease-in both}@keyframes platePickerSheetEnter{from{opacity:.65;transform:translateY(32px)}to{opacity:1;transform:translateY(0)}}@keyframes platePickerSheetExit{from{opacity:1;transform:translateY(0)}to{opacity:0;transform:translateY(28px)}}.platePickerHeader{gap:.55rem}.platePicker .platePickerUnits{grid-template-columns:minmax(0,1fr);gap:.4rem;padding-right:.08rem}.platePicker .platePickerUnit{gap:.32rem;padding:.42rem .34rem}.platePickerUnitTitle{font-size:.7rem}.platePickerUnitTotal{font-size:.59rem}.platePicker .platePickerGrid{grid-template-columns:repeat(3,minmax(0,1fr))!important;gap:.22rem}.platePicker .platePickerItem{grid-template-rows:minmax(0,1fr) 32px;min-height:96px;padding:.15rem}.platePicker .platePickerOption{min-height:62px}.platePickerDiscValue{font-size:.64rem}.platePicker .platePickerRemove{min-height:32px}.platePickerSelection{grid-template-columns:minmax(0,1fr) auto;gap:.35rem .65rem;padding:.6rem .68rem}.platePickerSelectionTitle{grid-column:1/-1}.platePickerComposition{grid-row:2/5;max-height:72px;overflow:auto}.platePickerTotal{align-self:end;text-align:right;font-size:1.25rem}.platePickerConversion{text-align:right}.platePickerTransfer{grid-column:1/-1;margin:0;padding:0}.platePickerStatus{grid-column:1/-1}.platePickerActions{grid-template-columns:1fr 1fr;padding-top:.5rem}.platePickerActionPrimary{grid-column:1/-1;grid-row:1;min-height:50px}}
@media(min-width:390px) and (min-height:800px) and (max-width:680px){.platePicker{height:min(64dvh,600px)}}
@media(max-width:360px){.platePicker{gap:.45rem;padding:.68rem .55rem max(.65rem,env(safe-area-inset-bottom))}.platePicker .platePickerUnits{grid-template-columns:minmax(0,1fr);gap:.3rem}.platePicker .platePickerUnit{padding:.34rem .26rem}.platePicker .platePickerItem{min-height:88px}.platePicker .platePickerOption{min-height:56px}.platePicker .platePickerRemove{font-size:.62rem}.platePickerActions{gap:.35rem}.platePickerAction{padding:.4rem;font-size:.74rem}}
@media(prefers-reduced-motion:reduce){.platePicker,.platePicker::backdrop,.platePicker *, .platePickerToggle{animation:none!important;scroll-behavior:auto!important;transition:none!important}}
</style>'''


MARKUP = r'''
    const platePickerToggle = document.createElement('button'); platePickerToggle.type = 'button'; platePickerToggle.className = 'platePickerToggle'; platePickerToggle.setAttribute('aria-expanded', 'false');
    platePickerToggle.setAttribute('aria-haspopup', 'dialog');
    const platePickerLabel = document.createElement('span'); platePickerLabel.className = 'platePickerToggleLabel'; const platePickerIcon = createPerformanceIcon('weight'); if (platePickerIcon) platePickerLabel.append(platePickerIcon); const platePickerTitle = document.createElement('span'); platePickerTitle.textContent = 'Discos'; platePickerLabel.append(platePickerTitle);
    const platePickerHeaderTotal = document.createElement('span'); platePickerHeaderTotal.className = 'platePickerToggleTotal'; platePickerHeaderTotal.textContent = 'Configurar carga'; platePickerToggle.append(platePickerLabel, platePickerHeaderTotal);
    const platePickerPanel = document.createElement('dialog'); platePickerPanel.className = 'platePicker'; platePickerPanel.setAttribute('aria-modal', 'true'); platePickerPanel.id = `plate-picker-${item.index + 1}`; platePickerToggle.setAttribute('aria-controls', platePickerPanel.id);
    const platePickerHeader = document.createElement('header'); platePickerHeader.className = 'platePickerHeader'; const platePickerHeading = document.createElement('div'); const platePickerEyebrow = document.createElement('p'); platePickerEyebrow.className = 'platePickerEyebrow'; platePickerEyebrow.textContent = 'Configurar carga'; const platePickerDialogTitle = document.createElement('h2'); platePickerDialogTitle.className = 'platePickerTitle'; platePickerDialogTitle.id = `${platePickerPanel.id}-title`; platePickerDialogTitle.textContent = 'Elige tus discos'; const platePickerHelp = document.createElement('p'); platePickerHelp.className = 'platePickerHelp'; platePickerHelp.textContent = 'Toca una pieza para añadirla. Puedes combinar kilogramos y libras.'; platePickerHeading.append(platePickerEyebrow,platePickerDialogTitle,platePickerHelp); platePickerPanel.setAttribute('aria-labelledby',platePickerDialogTitle.id); const platePickerDismiss = document.createElement('button'); platePickerDismiss.type = 'button'; platePickerDismiss.className = 'platePickerDismiss'; platePickerDismiss.setAttribute('aria-label','Cerrar selector de discos'); platePickerDismiss.textContent = '×'; platePickerHeader.append(platePickerHeading,platePickerDismiss);
    const platePickerSelection = document.createElement('section'); platePickerSelection.className = 'platePickerSelection'; platePickerSelection.dataset.updated = 'false'; const platePickerSelectionTitle = document.createElement('span'); platePickerSelectionTitle.className = 'platePickerSelectionTitle'; platePickerSelectionTitle.textContent = 'Tu combinación'; const platePickerComposition = document.createElement('div'); platePickerComposition.className = 'platePickerComposition'; const platePickerTotal = document.createElement('output'); platePickerTotal.className = 'platePickerTotal'; platePickerTotal.setAttribute('aria-live','polite'); platePickerTotal.textContent = '0 kg'; const platePickerConversion = document.createElement('span'); platePickerConversion.className = 'platePickerConversion'; platePickerConversion.textContent = '0 lb'; const platePickerTransfer = document.createElement('span'); platePickerTransfer.className = 'platePickerTransfer'; platePickerTransfer.textContent = 'No incluye barra ni máquina.'; const platePickerStatus = document.createElement('p'); platePickerStatus.className = 'platePickerStatus'; platePickerStatus.setAttribute('role','status'); platePickerSelection.append(platePickerSelectionTitle,platePickerComposition,platePickerTotal,platePickerConversion,platePickerTransfer,platePickerStatus);
    const platePickerGroups = document.createElement('div'); platePickerGroups.className = 'platePickerUnits'; const plateStateKey = () => `${item.index + 1}:${item.performanceWarmupMode ? 'warmup' : 'normal'}`; const savedPlateCounts = state.__platePickerComposition?.[plateStateKey()] || {}; const platePickerCounts = new Map(Object.entries(savedPlateCounts).map(([key,count]) => [key, Number(count)]).filter(([,count]) => Number.isInteger(count) && count > 0)); const platePickerTileRenderers = [];
    const platePickerApplied = document.createElement('div'); platePickerApplied.className = 'platePickerApplied'; platePickerApplied.setAttribute('aria-label','Discos elegidos para esta carga'); platePickerApplied.hidden = true; const platePickerAppliedLabel = document.createElement('span'); platePickerAppliedLabel.className = 'platePickerAppliedLabel'; platePickerAppliedLabel.textContent = 'Discos'; const platePickerAppliedPieces = document.createElement('span'); platePickerAppliedPieces.className = 'platePickerAppliedPieces'; platePickerApplied.append(platePickerAppliedLabel,platePickerAppliedPieces);
    const platePickerUnitSummaries = new Map();
    const platePickerOptions = [['lb',[45,35,25,20,15,10,5,2.5]],['kg',[25,20,15,10,5,2.5,1.25,0.5,0.25]]];
    platePickerOptions.forEach(([unit,values]) => { const group = document.createElement('section'); group.className = 'platePickerUnit'; group.dataset.unit = unit; const headingRow = document.createElement('div'); headingRow.className = 'platePickerUnitTitleRow'; const heading = document.createElement('h3'); heading.className = 'platePickerUnitTitle'; heading.textContent = unit === 'lb' ? 'Libras' : 'Kilogramos'; const badge = document.createElement('span'); badge.className = 'platePickerUnitBadge'; badge.textContent = unit; const unitTotal = document.createElement('span'); unitTotal.className = 'platePickerUnitTotal'; unitTotal.textContent = 'Sin discos'; platePickerUnitSummaries.set(unit,unitTotal); headingRow.append(heading,badge); const grid = document.createElement('div'); grid.className = 'platePickerGrid'; values.forEach(weight => { const key = `${unit}:${weight}`; const tile = document.createElement('article'); tile.className = 'platePickerItem'; tile.dataset.weight = String(weight); tile.dataset.unit = unit; tile.dataset.selected = 'false'; const plateKg = loadMath.toKg(weight, unit); const minRoot = Math.sqrt(0.25); const maxRoot = Math.sqrt(25); const plateSize = 42 + 20 * Math.max(0,Math.min(1,(Math.sqrt(plateKg)-minRoot)/(maxRoot-minRoot))); tile.style.setProperty('--plate-size',`${plateSize.toFixed(1)}px`); const add = document.createElement('button'); add.type = 'button'; add.className = 'platePickerOption'; const face = document.createElement('span'); face.className = 'platePickerDiscFace'; face.dataset.unit = unit; face.setAttribute('aria-hidden','true'); const image = document.createElement('img'); image.className = 'platePickerDiscAsset'; image.src = '../../../assets/branding/gymratik-plate-dark.webp'; image.alt = ''; image.loading = 'lazy'; image.decoding = 'async'; const faceValue = document.createElement('strong'); faceValue.className = 'platePickerDiscValue'; faceValue.textContent = String(weight); const faceUnit = document.createElement('span'); faceUnit.className = 'platePickerDiscUnit'; faceUnit.textContent = unit; face.append(image,faceValue,faceUnit); const count = document.createElement('span'); count.className = 'platePickerCount'; count.textContent = '+'; count.setAttribute('aria-hidden','true'); add.append(face,count); const renderCount = () => { const amount = platePickerCounts.get(key) || 0; tile.dataset.selected = String(amount > 0); count.textContent = amount ? `×${amount}` : '+'; remove.hidden = !amount; add.setAttribute('aria-label',`${amount ? 'Añadir otro' : 'Añadir'} disco de ${weight} ${unit}${amount ? `; seleccionados ${amount}` : ''}`); remove.setAttribute('aria-label',`Quitar un disco de ${weight} ${unit}${amount ? `; quedan ${Math.max(0,amount - 1)}` : ''}`); }; const bump = () => { tile.classList.remove('is-bumping'); void tile.offsetWidth; tile.classList.add('is-bumping'); }; add.setAttribute('aria-label',`Añadir disco de ${weight} ${unit}`); add.addEventListener('click',() => { platePickerCounts.set(key,(platePickerCounts.get(key)||0)+1); renderCount(); bump(); renderPlatePicker(); }); const remove = document.createElement('button'); remove.type = 'button'; remove.className = 'platePickerRemove'; remove.textContent = '− Quitar uno'; remove.hidden = true; remove.addEventListener('click',() => { const amount = (platePickerCounts.get(key)||0)-1; if (amount > 0) platePickerCounts.set(key,amount); else platePickerCounts.delete(key); renderCount(); renderPlatePicker(); }); platePickerTileRenderers.push(renderCount); tile.append(add,remove); grid.append(tile); }); group.append(headingRow,unitTotal,grid); platePickerGroups.append(group); });
    const platePickerActions = document.createElement('div'); platePickerActions.className = 'platePickerActions'; const platePickerClear = document.createElement('button'); platePickerClear.type = 'button'; platePickerClear.className = 'platePickerAction'; platePickerClear.textContent = 'Vaciar'; const platePickerCancel = document.createElement('button'); platePickerCancel.type = 'button'; platePickerCancel.className = 'platePickerAction'; platePickerCancel.textContent = 'Cerrar'; const platePickerApply = document.createElement('button'); platePickerApply.type = 'button'; platePickerApply.className = 'platePickerAction platePickerActionPrimary'; platePickerApply.textContent = 'Añade discos para aplicar'; platePickerApply.disabled = true; platePickerActions.append(platePickerClear,platePickerCancel,platePickerApply);
    platePickerPanel.append(platePickerHeader,platePickerGroups,platePickerSelection,platePickerActions); loadLabel.append(platePickerToggle,platePickerApplied); document.body.append(platePickerPanel);
'''


HANDLERS = r'''
    const renderAppliedPlates = () => {
      platePickerAppliedPieces.replaceChildren();
      platePickerCounts.forEach((count,key) => {
        if (!count) return;
        const [unit,rawWeight] = key.split(':');
        const chip = document.createElement('span'); chip.className = 'platePickerAppliedPiece'; chip.dataset.unit = unit;
        const image = document.createElement('img'); image.src = '../../../assets/branding/gymratik-plate-dark.webp'; image.alt = ''; image.setAttribute('aria-hidden','true');
        const label = document.createElement('span'); label.textContent = `${count} × ${rawWeight} ${unit}`; chip.append(image,label); platePickerAppliedPieces.append(chip);
      });
      platePickerApplied.hidden = platePickerAppliedPieces.childElementCount === 0;
    };
    renderAppliedPlates();
    const formatPlateValue = value => {
      const rounded = Math.round((Number(value) + Number.EPSILON) * 100) / 100;
      return String(rounded);
    };
    const renderPlatePicker = () => {
      let totalKg = 0; let totalPieces = 0; const pieces = [];
      platePickerOptions.forEach(([unit,values]) => {
        let unitCount = 0;
        values.forEach(weight => {
          const count = platePickerCounts.get(`${unit}:${weight}`) || 0;
          if (!count) return;
          totalKg += loadMath.toKg(weight * count, unit); totalPieces += count; unitCount += count;
          pieces.push({ unit, weight, count });
        });
        const summary = platePickerUnitSummaries.get(unit);
        if (summary) summary.textContent = unitCount ? `${unitCount} ${unitCount === 1 ? 'disco' : 'discos'}` : 'Sin discos';
      });
      totalKg = Math.round(totalKg * 1000000) / 1000000;
      const totalLb = loadMath.toDisplay(totalKg, 'lb');
      const valid = totalKg > 0 && Number.isFinite(totalKg) && totalKg >= item.performanceLoadProfile.minKg && totalKg <= item.performanceLoadProfile.maxKg;
      const targetUnit = item.performanceLoadUnit === 'lb' ? 'lb' : 'kg';
      const appliedValue = valid ? loadMath.toDisplay(totalKg, targetUnit) : NaN;
      const transferText = Number.isFinite(appliedValue) ? `${formatPlateValue(appliedValue)} ${targetUnit}` : '—';
      platePickerComposition.replaceChildren();
      if (!pieces.length) {
        const empty = document.createElement('span'); empty.className = 'platePickerCompositionEmpty'; empty.textContent = 'Toca una placa para empezar.'; platePickerComposition.append(empty);
      } else {
        pieces.forEach(({unit,weight,count}) => {
          const chip = document.createElement('span'); chip.className = 'platePickerChip'; chip.dataset.unit = unit;
          const image = document.createElement('img'); image.src = '../../../assets/branding/gymratik-plate-dark.webp'; image.alt = ''; image.setAttribute('aria-hidden','true');
          const label = document.createElement('span'); label.textContent = `${count} × ${weight} ${unit}`; chip.append(image,label); platePickerComposition.append(chip);
        });
      }
      platePickerSelection.dataset.updated = 'true';
      platePickerTotal.textContent = `${formatPlateValue(loadMath.toDisplay(totalKg,targetUnit))} ${targetUnit}`;
      platePickerConversion.textContent = `${formatPlateValue(totalKg)} kg · ${formatPlateValue(totalLb)} lb`;
      platePickerTransfer.textContent = pieces.length ? `${totalPieces} ${totalPieces === 1 ? 'disco' : 'discos'} · La carga aplicada no incluye barra ni máquina.` : 'La suma se transferirá a Carga. No incluye barra ni máquina.';
      platePickerApply.textContent = valid ? `Usar ${transferText} en Carga` : pieces.length ? 'Revisa el rango de carga' : 'Añade discos para aplicar';
      platePickerApply.disabled = !valid;
      platePickerStatus.textContent = !pieces.length ? '' : !valid ? `Rango del ejercicio: ${item.performanceLoadProfile.minKg}–${item.performanceLoadProfile.maxKg} kg.` : '';
      platePickerHeaderTotal.textContent = pieces.length && Number.isFinite(appliedValue) ? `${totalPieces} · ${transferText}` : 'Configurar carga';
    };
    let platePickerIsClosing = false;
    const closePlatePicker = returnValue => {
      if (!platePickerPanel.open || platePickerIsClosing) return;
      if (matchMedia('(prefers-reduced-motion: reduce)').matches || typeof platePickerPanel.animate !== 'function') { platePickerPanel.close(returnValue); return; }
      platePickerIsClosing = true; platePickerPanel.dataset.closing = 'true';
      const animation = platePickerPanel.animate([{opacity:1,transform:'translateY(0) scale(1)'},{opacity:0,transform:'translateY(24px) scale(.985)'}],{duration:180,easing:'ease-in',fill:'forwards'});
      animation.finished.then(() => { if (platePickerPanel.open) platePickerPanel.close(returnValue); }).catch(() => { if (platePickerPanel.open) platePickerPanel.close(returnValue); }).finally(() => { platePickerIsClosing = false; });
    };
    platePickerToggle.addEventListener('click', () => {
      if (platePickerPanel.open) { closePlatePicker('cancel'); return; }
      renderPlatePicker(); platePickerPanel.showModal(); platePickerToggle.setAttribute('aria-expanded','true');
    });
    platePickerPanel.addEventListener('cancel', event => { event.preventDefault(); closePlatePicker('cancel'); });
    platePickerPanel.addEventListener('click', event => { if (event.target === platePickerPanel) closePlatePicker('cancel'); });
    platePickerPanel.addEventListener('close', () => { platePickerToggle.setAttribute('aria-expanded','false'); platePickerPanel.removeAttribute('data-closing'); platePickerIsClosing = false; platePickerToggle.focus({preventScroll:true}); });
    platePickerDismiss.addEventListener('click',() => closePlatePicker('cancel'));
    platePickerCancel.addEventListener('click',() => closePlatePicker('cancel'));
    const clearPlatePickerCounts = () => { platePickerCounts.clear(); platePickerTileRenderers.forEach(render => render()); renderPlatePicker(); renderAppliedPlates(); };
    const resetPlatePickerDraft = () => { clearPlatePickerCounts(); if (state.__platePickerComposition) delete state.__platePickerComposition[plateStateKey()]; save(); };
    platePickerClear.addEventListener('click', resetPlatePickerDraft);
    const syncPlatePickerHeader = () => { if (!platePickerCounts.size) platePickerHeaderTotal.textContent = 'Configurar carga'; };
    item.performanceLoad.addEventListener('input', () => { resetPlatePickerDraft(); queueMicrotask(syncPlatePickerHeader); });
    loadUnitSelect.addEventListener('change', () => queueMicrotask(() => { renderPlatePicker(); syncPlatePickerHeader(); }));
    loadOutput.addEventListener('click', resetPlatePickerDraft);
    loadLabel.addEventListener('focusout', () => queueMicrotask(syncPlatePickerHeader));
    platePickerApply.addEventListener('click', () => { let totalKg = 0; let totalPieces = 0; for (const [key,count] of platePickerCounts) { const [unit,raw] = key.split(':'); totalKg += loadMath.toKg(Number(raw) * count, unit); totalPieces += count; } totalKg = Math.round(totalKg * 1000000) / 1000000; if (!Number.isFinite(totalKg) || totalKg <= 0 || totalKg < item.performanceLoadProfile.minKg || totalKg > item.performanceLoadProfile.maxKg) return; item.platePickerExactLoadKg = totalKg; item.performanceLoadExact = loadMath.toDisplay(totalKg, item.performanceLoadUnit); item.performanceLoadSelected = true; loadInput.value = String(item.performanceLoadExact); state.__platePickerComposition ||= {}; state.__platePickerComposition[plateStateKey()] = Object.fromEntries(platePickerCounts); save(); renderAppliedPlates(); updateLoadControl(); savePerformanceDraft(); platePickerHeaderTotal.textContent = `${totalPieces} · ${formatPlateValue(item.performanceLoadExact)} ${item.performanceLoadUnit}`; closePlatePicker('apply'); });
    item.performanceLoadClear.addEventListener('click', () => { clearPlatePickerCounts(); if (state.__platePickerComposition) delete state.__platePickerComposition[plateStateKey()]; save(); platePickerHeaderTotal.textContent = 'Configurar carga'; });
'''


def apply_plate_picker_contract(source: str) -> str:
    """Instala estilos y la UI; conserva la carga confirmada en el contrato actual."""
    style_pattern = re.compile(r'<style\s+data-enhancement="plate-picker-v1">.*?</style>', re.S)
    if style_pattern.search(source):
        source = style_pattern.sub(lambda _match: STYLE, source, count=1)
    else:
        source = source.replace("</head>", STYLE + "\n</head>", 1)
    markup_pattern = re.compile(
        r"    const platePickerToggle = document\.createElement\('button'\);.*?"
        r"(?:loadLabel\.append\(platePickerToggle,\s*platePickerPanel\);|"
        r"loadLabel\.append\(platePickerToggle\);\s*document\.body\.append\(platePickerPanel\);|"
        r"loadLabel\.append\(platePickerToggle,\s*platePickerApplied\);\s*document\.body\.append\(platePickerPanel\);)",
        re.S,
    )
    markup_matches = list(markup_pattern.finditer(source))
    if markup_matches:
        pieces = []
        cursor = 0
        for index, match in enumerate(markup_matches):
            pieces.append(source[cursor:match.start()])
            if index == 0:
                pieces.append(MARKUP.lstrip("\n").rstrip())
            cursor = match.end()
        pieces.append(source[cursor:])
        source = "".join(pieces)
    else:
        anchor = "loadLabel.append(loadHead, loadOutputRow, loadInput);"
        if anchor not in source:
            raise ValueError("No se encontró el selector base de carga para agregar discos")
        source = source.replace(anchor, anchor + MARKUP.lstrip("\n"), 1)
    anchor = "    const savedReps = Number(savedDraft?.reps);"
    if anchor not in source:
        raise ValueError("No se encontró el guardado del borrador para enlazar el selector de discos")
    handler_pattern = re.compile(r"    const (?:renderAppliedPlates = \(\) => \{|formatPlateValue = value => \{|renderPlatePicker = \(\) => \{).*?(?=\n    const savedReps = Number\(savedDraft\?\.reps\);)", re.S)
    if handler_pattern.search(source):
        source = handler_pattern.sub(lambda _match: HANDLERS.lstrip("\n").rstrip(), source, count=1)
    else:
        source = source.replace(anchor, HANDLERS.lstrip("\n").rstrip() + "\n" + anchor, 1)
    source = source.replace("Toca un disco para agregarlo. Puedes combinar libras y kilogramos.", "Toca para sumar; desplázate para ver kg y mezclar unidades.")
    source = source.replace("Selecciona discos para ver la suma", "Sin discos seleccionados")
    source = source.replace("El total suma los discos seleccionados; no incluye barra o máquina.", "No incluye barra ni máquina.")
    source = re.sub(
        r'const selectedValue = Number\(item\.performanceLoadExact\);\s*const displayedValue = item\.performanceLoadSelected && Number\.isFinite\(selectedValue\)\s*\? loadMath\.toDisplay\(loadMath\.normalizeKg\(loadMath\.toKg\(selectedValue, unit\), item\.performanceLoadProfile\), unit\)\s*: profileMin;',
        "const selectedValue = Number(item.performanceLoadExact);\n      const exactPlateKg = Number(item.platePickerExactLoadKg);\n      const hasExactPlateLoad = item.platePickerExactLoadKg != null && Number.isFinite(exactPlateKg) && exactPlateKg >= item.performanceLoadProfile.minKg && exactPlateKg <= item.performanceLoadProfile.maxKg;\n      const displayedValue = item.performanceLoadSelected && Number.isFinite(selectedValue)\n        ? hasExactPlateLoad ? loadMath.toDisplay(exactPlateKg, unit) : Math.min(profileMax, Math.max(profileMin, selectedValue))\n        : profileMin;",
        source,
        count=1,
    )
    source = source.replace(
        "loadInput.min = String(profileMin); loadInput.max = String(profileMax); loadInput.step = String(unitStep);",
        "loadInput.min = String(profileMin); loadInput.max = String(profileMax); loadInput.step = 'any';",
    )
    source = source.replace(
        "const displayValue = unit === 'lb' ? String(Math.round(value)) : Number.isInteger(value) ? String(value) : value.toFixed(1);",
        "const displayValue = String(Number(value.toFixed(2)));",
    )
    source = source.replace("const displayValue = item.platePickerExactLoadKg != null ? String(Math.round(value * 100) / 100) : unit === 'lb' ? String(Math.round(value)) : Number.isInteger(value) ? String(value) : value.toFixed(1);", "const displayValue = String(Number(value.toFixed(2)));")
    source = source.replace("loadInput.step = hasExactPlateLoad ? 'any' : String(unitStep);", "loadInput.step = 'any';")
    source = source.replace("? hasExactPlateLoad ? loadMath.toDisplay(exactPlateKg, unit) : loadMath.toDisplay(loadMath.normalizeKg(loadMath.toKg(selectedValue, unit), item.performanceLoadProfile), unit)", "? hasExactPlateLoad ? loadMath.toDisplay(exactPlateKg, unit) : Math.min(profileMax, Math.max(profileMin, selectedValue))")
    source = source.replace("editor.step = '0.1';", "editor.step = 'any';")
    source = source.replace(
        "item.performanceLoadExact = savedLoadIsValid ? loadMath.toDisplay(loadMath.normalizeKg(savedLoadKg, item.performanceLoadProfile), item.performanceLoadUnit) : 0;",
        "item.performanceLoadExact = savedLoadIsValid ? Number(savedLoadValue) : 0;",
    )
    source = source.replace(
        "item.performanceLoad.addEventListener('input', () => { const enteredKg = loadMath.toKg(item.performanceLoad.value, item.performanceLoadUnit);",
        "item.performanceLoad.addEventListener('input', () => { item.platePickerExactLoadKg = null; const entered = Number(item.performanceLoad.value); item.performanceLoadExact = entered; item.performanceLoadSelected = Number.isFinite(entered); updateLoadControl(); savePerformanceDraft(); });",
    )
    source = source.replace("item.performanceLoad.addEventListener('input', () => { item.platePickerExactLoadKg = null; const enteredKg = loadMath.toKg(item.performanceLoad.value, item.performanceLoadUnit); item.performanceLoadExact = loadMath.toDisplay(loadMath.normalizeKg(enteredKg, item.performanceLoadProfile), item.performanceLoadUnit); item.performanceLoadSelected = Number.isFinite(enteredKg); updateLoadControl(); savePerformanceDraft(); });", "item.performanceLoad.addEventListener('input', () => { item.platePickerExactLoadKg = null; const entered = Number(item.performanceLoad.value); item.performanceLoadExact = entered; item.performanceLoadSelected = Number.isFinite(entered); updateLoadControl(); savePerformanceDraft(); });")
    source = source.replace(
        "loadClear.addEventListener('click', () => { item.performanceLoadSelected = false;",
        "loadClear.addEventListener('click', () => { item.platePickerExactLoadKg = null; item.performanceLoadSelected = false;",
    )
    source = source.replace(
        "editor.value = item.performanceLoadSelected ? (item.performanceLoadUnit === 'lb' ? String(Math.round(item.performanceLoadExact)) : String(item.performanceLoadExact)) : '';",
        "editor.value = item.performanceLoadSelected ? String(item.performanceLoadExact) : '';",
    )
    source = source.replace(
        "if (Number.isFinite(entered) && entered >= Number(loadInput.min) && entered <= Number(loadInput.max)) { item.performanceLoadExact =",
        "if (Number.isFinite(entered) && entered >= Number(loadInput.min) && entered <= Number(loadInput.max)) { item.platePickerExactLoadKg = null; item.performanceLoadExact = entered; item.performanceLoadSelected = true; loadInput.value = String(item.performanceLoadExact);",
    )
    source = source.replace("item.performanceLoadExact = loadMath.toDisplay(loadMath.normalizeKg(loadMath.toKg(entered, item.performanceLoadUnit), item.performanceLoadProfile), item.performanceLoadUnit); item.performanceLoadSelected = true; loadInput.value = String(item.performanceLoadExact);", "item.performanceLoadExact = entered; item.performanceLoadSelected = true; loadInput.value = String(item.performanceLoadExact);")
    source = source.replace(
        "const kilograms = loadMath.toKg(currentLoad, previousUnit);",
        "const kilograms = item.platePickerExactLoadKg != null ? Number(item.platePickerExactLoadKg) : loadMath.toKg(currentLoad, previousUnit);",
    )
    source = source.replace(
        "const rounded = loadMath.toDisplay(loadMath.normalizeKg(kilograms, item.performanceLoadProfile), nextUnit);",
        "const rounded = loadMath.toDisplay(kilograms, nextUnit);",
    )
    source = source.replace("const rounded = item.platePickerExactLoadKg != null ? loadMath.toDisplay(kilograms, nextUnit) : loadMath.toDisplay(loadMath.normalizeKg(kilograms, item.performanceLoadProfile), nextUnit);", "const rounded = loadMath.toDisplay(kilograms, nextUnit);")
    source = source.replace(
        "const loadKg = load === null ? null : loadMath.normalizeKg(loadMath.toKg(load, loadUnit), item.performanceLoadProfile);",
        "const loadKg = load === null ? null : loadMath.toKg(load, loadUnit);",
    )
    source = source.replace(
        "const savedLoadIsValid = savedLoadWasSelected && Number.isFinite(savedLoadKg) && savedLoadKg >= item.performanceLoadProfile.minKg && savedLoadKg <= item.performanceLoadProfile.maxKg;",
        "const savedPlateKg = Number(savedDraft?.platePickerExactLoadKg);\n    const savedLoadIsValid = savedLoadWasSelected && Number.isFinite(savedLoadKg) && savedLoadKg >= item.performanceLoadProfile.minKg && savedLoadKg <= item.performanceLoadProfile.maxKg;\n    item.platePickerExactLoadKg = savedDraft?.platePickerExactLoadKg != null && Number.isFinite(savedPlateKg) && savedPlateKg >= item.performanceLoadProfile.minKg && savedPlateKg <= item.performanceLoadProfile.maxKg ? savedPlateKg : null;",
    )
    source = source.replace(
        "load: item.performanceLoadSelected ? String(item.performanceLoadExact) : '', loadSelected: item.performanceLoadSelected, loadUnit: item.performanceLoadUnit",
        "load: item.performanceLoadSelected ? String(item.performanceLoadExact) : '', loadSelected: item.performanceLoadSelected, loadUnit: item.performanceLoadUnit, platePickerExactLoadKg: item.platePickerExactLoadKg",
    )
    source = source.replace(
        "loadKg: loadSelected ? loadKg : null,\n          loadSelected",
        "loadKg: loadSelected ? loadKg : null,\n          platePickerExactLoadKg: item.platePickerExactLoadKg,\n          loadSelected",
    )
    source = source.replace(
        "item.performanceLoadExact = loadMath.toDisplay(loadMath.normalizeKg(savedKg, item.performanceLoadProfile), savedUnit);",
        "const savedPlateKg = Number(saved?.platePickerExactLoadKg);\n          const exactPlate = saved?.platePickerExactLoadKg != null && Number.isFinite(savedPlateKg) && savedPlateKg >= item.performanceLoadProfile.minKg && savedPlateKg <= item.performanceLoadProfile.maxKg;\n          item.platePickerExactLoadKg = exactPlate ? savedPlateKg : null;\n          item.performanceLoadExact = loadMath.toDisplay(exactPlate ? savedPlateKg : loadMath.normalizeKg(savedKg, item.performanceLoadProfile), savedUnit);",
    )
    source = source.replace(
        "if (commit && editor.value === '') { item.performanceLoadSelected = false;",
        "if (commit && editor.value === '') { item.platePickerExactLoadKg = null; item.performanceLoadSelected = false;",
    )
    source = source.replace(
        "item.performanceLoadExact = normal.load;\n          item.performanceLoadSelected = normal.loadSelected;\n          item.performanceLoadUnit",
        "item.performanceLoadExact = normal.load;\n          item.performanceLoadSelected = normal.loadSelected;\n          item.platePickerExactLoadKg = normal.platePickerExactLoadKg ?? null;\n          item.performanceLoadUnit",
    )
    # Repeated application must not redeclare consts inside the same routine
    # initializer. Older generated pages accumulated these lines on every run,
    # which stopped the whole script at parse time and left progress at 0/total.
    source = re.sub(
        r"(?m)^([ \t]*(?:const savedPlateKg = Number\(savedDraft\?\.platePickerExactLoadKg\);|const savedPlateKg = Number\(saved\?\.platePickerExactLoadKg\);|const exactPlate = saved\?\.platePickerExactLoadKg != null && Number\.isFinite\(savedPlateKg\) && savedPlateKg >= item\.performanceLoadProfile\.minKg && savedPlateKg <= item\.performanceLoadProfile\.maxKg;|item\.platePickerExactLoadKg = savedDraft\?\.platePickerExactLoadKg != null && Number\.isFinite\(savedPlateKg\) && savedPlateKg >= item\.performanceLoadProfile\.minKg && savedPlateKg <= item\.performanceLoadProfile\.maxKg \? savedPlateKg : null;|item\.platePickerExactLoadKg = exactPlate \? savedPlateKg : null;)[ \t]*\n)(?:\1)+",
        r"\1",
        source,
    )
    source = re.sub(
        r"(, platePickerExactLoadKg: item\.platePickerExactLoadKg)(?:\1)+",
        r"\1",
        source,
    )
    source = re.sub(
        r"(?m)^([ \t]*platePickerExactLoadKg: item\.platePickerExactLoadKg,?\n)(?:\1)+",
        r"\1",
        source,
    )
    source = re.sub(
        r"(?m)^([ \t]*item\.platePickerExactLoadKg = normal\.platePickerExactLoadKg \?\? null;\n)(?:\1)+",
        r"\1",
        source,
    )
    source = source.replace(
        "const restored = loadMath.toDisplay(loadMath.snapKg(storedKg, item.performanceLoadProfile.stepKg), item.performanceLoadUnit);",
        "const restored = loadMath.toDisplay(storedKg, item.performanceLoadUnit);",
    )
    return source
