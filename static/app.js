'use strict';
const $=id=>document.getElementById(id);const labels={Distracted:'Dikkat dağınıklığı',Drinking:'İçecek tüketimi',Drowsy:'Uyku belirtisi',Eating:'Yemek yeme',PhoneUse:'Telefon kullanımı',SafeDriving:'Güvenli sürüş etiketi',Seatbelt:'Kemer etiketi',Smoking:'Sigara kullanımı'};const riskKeys=Object.keys(labels).filter(k=>!['SafeDriving','Seatbelt'].includes(k));const pages={live:'Canlı izleme',history:'Olay geçmişi',analytics:'Analizler',drivers:'Sürücüler',settings:'Ayarlar'};let state={},page='live',previousCount=0,previousPhase='idle',audio=null,noticeTimer,settings={camera:0,confidence:.5,device:'cpu'};try{settings={...settings,...JSON.parse(localStorage.getItem('dg-settings')||'{}')};document.body.classList.toggle('light',localStorage.getItem('dg-theme')==='light')}catch{}
function element(tag,txt,cls){const el=document.createElement(tag);if(txt!==undefined)el.textContent=txt;if(cls)el.className=cls;return el}function notice(msg,error=false){$('notice').textContent=msg;$('notice').hidden=false;$('notice').classList.toggle('error',error);clearTimeout(noticeTimer);noticeTimer=setTimeout(()=>$('notice').hidden=true,7000)}async function api(path,method='GET',data){const r=await fetch('/api/'+path,{method,headers:data?{'Content-Type':'application/json'}:{},body:data?JSON.stringify(data):undefined,cache:'no-store'});if(!r.ok){let d;try{d=await r.json()}catch{}throw Error(typeof d?.detail==='string'?d.detail:`İstek başarısız (${r.status}).`)}return r.json()}async function action(fn){try{await fn()}catch(e){notice(e.message,true)}}function date(s){return new Date(s).toLocaleString('tr-TR')}function pct(n){return Math.round(n*100)+'%'}
function route(){page=location.hash.slice(1);if(!pages[page])page='live';for(const k of Object.keys(pages))$(k).hidden=k!==page;document.querySelectorAll('[data-page]').forEach(a=>{const on=a.dataset.page===page;a.classList.toggle('active',on);if(on)a.setAttribute('aria-current','page');else a.removeAttribute('aria-current')});$('crumb').textContent=pages[page];action(refreshData)}window.addEventListener('hashchange',route);
function table(id,rows,cols,render){const t=$(id);t.replaceChildren();if(!rows.length){const tr=element('tr'),td=element('td','Henüz kayıt yok.','empty');td.colSpan=cols;tr.append(td);t.append(tr);return}rows.forEach(r=>{const tr=element('tr');render(r).forEach(v=>{const td=element('td');if(v instanceof Node)td.append(v);else td.textContent=v;tr.append(td)});t.append(tr)})}const eventCells=r=>[date(r.created),r.driver||'Bilinmiyor',labels[r.kind]||r.kind,pct(r.confidence)];
async function refreshData(){if(page==='live')table('recent',(await api('events')).slice(0,5),4,eventCells);if(page==='history')table('events',await api('events'+($('filter').value?'?kind='+encodeURIComponent($('filter').value):'')),5,r=>[...eventCells(r),r.session_id]);if(page==='analytics'){const s=await api('summary');$('totalEvents').textContent=s.events;$('totalDrivers').textContent=s.drivers;$('totalSessions').textContent=s.sessions;const bars=$('bars');bars.replaceChildren();if(!s.events)bars.append(element('p','Henüz gerçek olay kaydı yok.'));for(const k of riskKeys){const n=s.counts[k]||0,wrap=element('div'),label=element('div',undefined,'barlabel'),track=element('div',undefined,'track'),fill=element('div',undefined,'fill');label.append(element('span',labels[k]),element('b',n));fill.style.width=(s.events?n/s.events*100:0)+'%';track.append(fill);wrap.append(label,track);bars.append(wrap)}}if(page==='drivers')table('driversList',await api('drivers'),3,r=>{const b=element('button','Sil','danger');b.onclick=()=>action(async()=>{if(confirm('Sürücüyü ve yüz vektörünü silmek istiyor musunuz?')){await api('drivers/'+r.id,'DELETE');notice('Sürücü silindi.');await refreshData()}});return[r.name,date(r.created),b]})}
// Prefer local neural MP3 files, fall back to existing WAV files.
const voiceKinds = new Set(['PhoneUse','Drowsy','Distracted','Smoking','Eating','Drinking']);
const clips = new Map();
let voiceRun = null, voiceCursor = 0, soundGeneration = 0;
const sources = new Set();
async function enableAudio(){
  const Context = window.AudioContext || window.webkitAudioContext;
  if (!Context) throw Error('Tarayıcı ses sistemini desteklemiyor.');
  audio ??= new Context();
  if (audio.state !== 'running') await audio.resume();
  if (audio.state !== 'running') throw Error('Ses engellendi. Ses testi düğmesine basın.');
}
function stopSpeech(){
  soundGeneration++;
  for (const source of sources) { try { source.stop(); } catch {} }
  sources.clear();
}
async function loadClip(kind){
  if (!clips.has(kind)) {
    async function decode(ext){
      const r=await fetch('/static/audio/'+kind+'.'+ext+'?v=3');
      if(!r.ok) throw Error('Ses dosyası bulunamadı: '+kind);
      return audio.decodeAudioData(await r.arrayBuffer());
    }
    const pending = decode('mp3').catch(()=>decode('wav')).catch(e=>{clips.delete(kind);throw e;});
    clips.set(kind,pending);
  }
  return clips.get(kind);
}
async function playAlerts(kinds){
  if (!$('sound').checked) return;
  const token=++soundGeneration;
  if (!audio || audio.state !== 'running') throw Error('Ses hazır değil. Ses testi düğmesine basın.');
  const buffers=await Promise.all(kinds.filter(k=>voiceKinds.has(k)).map(loadClip));
  if (token!==soundGeneration || !$('sound').checked) return;
  let when=audio.currentTime+0.03;
  for (const buffer of buffers){
    const source=audio.createBufferSource();source.buffer=buffer;source.connect(audio.destination);
    sources.add(source);source.onended=()=>sources.delete(source);
    source.start(when);when+=buffer.duration+0.2;
  }
}
function updateVoice(s){
  if (typeof s.run_id !== 'number' || !Array.isArray(s.voice_events)) {
    if (s.phase==='running' && s.event_count>previousCount) notice('Ses güncellemesi için app/monitor.py dosyasını da değiştirin.',true);
    return;
  }
  if (voiceRun===null){voiceRun=s.run_id;voiceCursor=s.event_count;}
  if (s.run_id<voiceRun) return;
  if (s.run_id!==voiceRun){stopSpeech();voiceRun=s.run_id;voiceCursor=0;}
  if (s.phase!=='running'){
    if (previousPhase==='running') stopSpeech();
    voiceCursor=Math.max(voiceCursor,s.event_count);return;
  }
  const pending=s.voice_events.filter(e=>e.id>voiceCursor).sort((a,b)=>a.id-b.id);
  voiceCursor=Math.max(voiceCursor,s.event_count);
  const current=pending.filter(e=>s.alerts.includes(e.kind));
  if (!$('sound').checked || !current.length) return;
  current.sort((a,b)=>(a.kind==='Drowsy'?0:1)-(b.kind==='Drowsy'?0:1));
  stopSpeech();action(()=>playAlerts(current.slice(0,2).map(e=>e.kind)));
}
$('soundTest').onclick=()=>action(async()=>{
  $('sound').checked=true;
  await enableAudio();stopSpeech();await playAlerts(['PhoneUse']);
});
function render(s){state=s;const busy=['starting','running','stopping'].includes(s.phase),running=s.phase==='running';$('start').disabled=busy;$('demo').disabled=busy;$('stop').disabled=!busy||s.phase==='stopping';$('phase').textContent=({idle:'Beklemede',starting:'Başlatılıyor',running:'Aktif',stopping:'Durduruluyor',error:'Hata'})[s.phase];$('mode').textContent=busy?(s.demo?'Simülasyon · veri kaydedilmez':'Gerçek kamera'):'Kamera kapalı';$('driver').textContent=s.driver?.name||(running&&!s.demo?'Bilinmiyor':'—');$('facehint').textContent=s.driver?'Benzerlik: '+s.driver.similarity.toFixed(2):s.faces>1?'Birden fazla yüz':s.faces===1?'Tek yüz algılandı':'Yüz eşleşmesi yok';$('count').textContent=s.event_count;$('fps').textContent=s.fps+' FPS';$('livebadge').textContent=running?(s.demo?'DEMO':'CANLI'):s.phase==='starting'?'YÜKLENİYOR':'BEKLEMEDE';$('livebadge').classList.toggle('active',running);$('risk').textContent=s.alerts.length?'Uyarı: '+s.alerts.map(k=>labels[k]).join(', '):running?'Doğrulanmış uyarı yok':'Henüz değerlendirme yok';$('risk').classList.toggle('risk',!!s.alerts.length);$('scenarios').hidden=!running||!s.demo;document.querySelectorAll('[data-scenario]').forEach(b=>b.classList.toggle('selected',b.dataset.scenario===s.scenario));if(!running){$('frame').hidden=true;$('placeholder').hidden=false}$('signals').replaceChildren();for(const [k,label] of Object.entries(labels)){const v=s.detections[k],row=element('div',undefined,'signal'+(s.alerts.includes(k)?' alert':v!==undefined?' detected':'')),left=element('div');left.append(element('span',undefined,'marker'),element('span',label));row.append(left,element('small',v===undefined?'—':pct(v)));$('signals').append(row)}$('models').replaceChildren();for(const m of Object.values(s.models)){const d=element('div');d.append(element('b',m.available?'✓ Dosya mevcut':'! Eksik dosya'),element('p',m.file));$('models').append(d)}if(s.phase==='error'&&previousPhase!=='error')notice(s.error,true);updateVoice(s);if(running&&s.event_count>previousCount){action(refreshData)}previousCount=s.event_count;previousPhase=s.phase}
async function poll(){try{const s=await api('status');$('connection').textContent='● Yerel bağlantı';render(s)}catch(e){$('connection').textContent='Bağlantı kesildi';$('start').disabled=true;$('demo').disabled=true;$('stop').disabled=true}finally{setTimeout(poll,600)}}let oldURL;async function frameLoop(){try{if(state.phase==='running'&&page==='live'){const r=await fetch('/api/frame',{cache:'no-store'});if(r.ok&&r.status!==204){const url=URL.createObjectURL(await r.blob());if(state.phase==='running'){const img=$('frame');img.src=url;img.hidden=false;$('placeholder').hidden=true;if(oldURL)URL.revokeObjectURL(oldURL);oldURL=url}else URL.revokeObjectURL(url)}}}catch{}finally{setTimeout(frameLoop,140)}}
async function start(demo){if($('sound').checked){try{await enableAudio()}catch(e){notice(e.message,true)}}const s=await api('start','POST',{...settings,demo});render(s);notice(demo?'Demo başlatılıyor.':'Modeller yükleniyor; ilk açılış uzun sürebilir.')}$('start').onclick=()=>action(()=>start(false));$('demo').onclick=()=>action(()=>start(true));$('stop').onclick=()=>action(async()=>render(await api('stop','POST')));$('sound').onchange=()=>{if($('sound').checked)action(enableAudio);else stopSpeech()};$('theme').onclick=()=>{document.body.classList.toggle('light');localStorage.setItem('dg-theme',document.body.classList.contains('light')?'light':'dark')};$('filter').onchange=()=>action(refreshData);for(const [k,label] of Object.entries(labels)){const b=element('button',label);b.dataset.scenario=k;b.onclick=()=>action(async()=>render(await api('scenario','POST',{kind:k})));$('scenarioButtons').append(b);if(riskKeys.includes(k)){const o=element('option',label);o.value=k;$('filter').append(o)}}$('enroll').onsubmit=e=>{e.preventDefault();action(async()=>{await api('drivers','POST',{name:$('name').value,consent:$('consent').checked});e.target.reset();notice('Sürücü kaydedildi.');await refreshData()})};$('clear').onclick=()=>action(async()=>{if(confirm('Tüm olaylar ve oturumlar kalıcı olarak silinsin mi?')){await api('history','DELETE');notice('Geçmiş temizlendi.');await refreshData()}});$('cameraIndex').value=settings.camera;$('confidence').value=Math.round(settings.confidence*100);$('device').value=settings.device;function confidenceLabel(){$('confValue').textContent=$('confidence').value+'%'}$('confidence').oninput=confidenceLabel;confidenceLabel();$('settingsForm').onsubmit=e=>{e.preventDefault();settings={camera:Number($('cameraIndex').value),confidence:Number($('confidence').value)/100,device:$('device').value};localStorage.setItem('dg-settings',JSON.stringify(settings));notice('Ayarlar kaydedildi.')};route();poll();frameLoop();setInterval(()=>action(refreshData),5000);
