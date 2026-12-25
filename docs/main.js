'use strict';
const el = id => document.getElementById(id);
const photo = el('scene');
const modes = [...document.querySelectorAll('[data-mode]')];
let index = 0, mode = 'box', english = false;
const copy = [...document.querySelectorAll('[data-en]')].map(node=>[node,node.textContent]);
const pad = num => String(num).padStart(2,'0');
function draw() {
  const scene = SCENES[index];
  const full = mode === 'full';
  const [cx,cy,w,h] = full ? [.5,.5,1,1] : scene[mode];
  const size = Math.min(1,Math.max(w,h)+.08);
  const start = c => Math.max(0, Math.min(1-size, c-size/2));
  const x = start(cx), y = start(1-cy);
  const roi = el('roi');
  roi.hidden = full;
  Object.assign(roi.style,{left:x*100+'%',top:y*100+'%',width:size*100+'%',height:size*100+'%'});
  if (photo.complete && photo.naturalWidth) {
    const n = photo.naturalWidth;
    el('pixels').getContext('2d').drawImage(photo,x*n,y*n,n*size,n*size,0,0,48,48);
  }
}
function display() {
  const scene = SCENES[index];
  el('frame').textContent = 'T'+pad(scene.task)+' / '+pad(scene.init);
  el('counter').textContent = pad(index+1)+' / '+pad(SCENES.length);
  el('instruction').textContent = english ? 'Bowl '+scene.en : '取'+scene.zh+'的碗';
  photo.alt = english ? 'Simulated robot and two bowls on a table' : '仿真桌面、机械臂与两只同款黑碗';
  const src = 'assets/t'+scene.task+'.png';
  if (photo.getAttribute('src') !== src) photo.src = src;
  draw();
}
photo.addEventListener('load',draw);
for (const [button,d] of [['prev',-1],['next',1]]) {
  el(button).onclick = () => {index = (index+d+SCENES.length)%SCENES.length; display();};
}
for (const tab of modes) tab.onclick = () => {
  mode = tab.dataset.mode;
  for (const t of modes) t.setAttribute('aria-pressed',String(t===tab));
  draw();
};
COUNTS[0].forEach((_,i)=>el('seed').add(new Option(String(42+i),String(i))));
function chart() {
  const s = Number(el('seed').value);
  const n = s<0 ? COUNTS[0].length*400 : 400;
  const counts = COUNTS.map(a => s<0 ? a.reduce((x,y)=>x+y,0) : a[s]);
  const decimals = s<0 ? 1 : 2;
  el('gain').textContent = '+'+((counts[2]-counts[0])*100/n).toFixed(decimals);
  el('caption').textContent = english ? 'Crop '+counts[2]+'/'+n+' · Full view '+counts[0]+'/'+n : '裁剪 '+counts[2]+'/'+n+' · 全图 '+counts[0]+'/'+n;
  document.querySelectorAll('.row').forEach((row,i)=>{
    const rate = counts[2-i]*100/n;
    row.querySelector('b').textContent = rate.toFixed(decimals)+'%';
    row.querySelector('i').style.width = rate+'%';
  });
}
el('seed').onchange = chart;
el('lang').onclick = () => {
  english = !english;
  document.documentElement.lang = english ? 'en' : 'zh-CN';
  document.title = (english ? 'Where should robots look?' : '机器人该看哪里？')+' · Target-Centric Routing';
  el('lang').textContent = english ? '中文' : 'EN';
  for (const [node,zh] of copy) node.textContent = english ? node.dataset.en : zh;
  display(); chart();
};
display(); chart();
