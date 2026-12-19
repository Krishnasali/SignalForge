const $ = id=>document.getElementById(id);
let csv, report;
const chart = $('chart'), ctx = chart.getContext('2d');
const percent = value=>(100*value).toFixed(1)+'%';

function plot({rows,threshold}) {
  const scores = rows.map(r=>r.score);
  const lo = Math.min(threshold,...scores), hi = Math.max(threshold,...scores);
  const x = i=>75+1330*i/(rows.length-1);
  const y = s=>442-390*(s-lo)/(hi-lo||1);
  ctx.fillStyle = '#ffffff';
  ctx.fillRect(0,0,1440,520);
  ctx.font = '22px monospace';
  ctx.fillStyle = '#636a81';
  ctx.textAlign = 'right';
  for (let j=0;j<5;j++) {
    const value = lo+(hi-lo)*j/4;
    ctx.fillText(value.toFixed(1),66,448-390*j/4);
    ctx.fillStyle = '#e7eaf0';
    ctx.fillRect(75,442-390*j/4,1330,2);
    ctx.fillStyle = '#636a81';
  }
  for (let j=0;j<=4;j++) {
    const i = Math.round((rows.length-1)*j/4);
    ctx.textAlign = !j ? 'left' : j===4 ? 'right' : 'center';
    ctx.fillText(rows[i].step,x(i),495);
  }
  ctx.strokeStyle = '#6956da';
  ctx.lineWidth = 3;
  ctx.beginPath();
  rows.forEach((r,i)=>ctx.lineTo(x(i),y(r.score)));
  ctx.stroke();
  ctx.lineTo(1405,442);
  ctx.lineTo(75,442);
  ctx.fillStyle = '#8675ea20';
  ctx.fill();
  ctx.setLineDash([10,9]);
  ctx.strokeStyle = '#df824b';
  ctx.beginPath();
  ctx.moveTo(75,y(threshold));
  ctx.lineTo(1405,y(threshold));
  ctx.stroke();
  ctx.setLineDash([]);
  ctx.fillStyle = '#da6327';
  rows.forEach((r,i)=>{
    if (!r.alert) return;
    ctx.beginPath();
    ctx.arc(x(i),y(r.score),5,0,2*Math.PI);
    ctx.fill();
  });
}

function show(data) {
  report = data;
  const {rows,metrics:m,threshold,train,calibration,test} = data;
  const alerts = rows.filter(r=>r.alert);
  $('m0').textContent = alerts.length;
  ['precision','recall','f1'].forEach((field,i)=>$('m'+(i+1)).textContent=m?percent(m[field]):'N/A');
  $('range').textContent = 'Steps '+rows[0].step+' – '+rows.at(-1).step;
  $('cut').textContent = 'Threshold '+threshold.toFixed(3);
  $('split').innerHTML = `<span>Fit · ${train}</span><span>Cal · ${calibration}</span><span>Test · ${test}</span>`;
  $('matrix').innerHTML = m ?
    `<div class="row"><span>True positives</span><b>${m.tp}</b></div>
     <div class="row"><span>False positives</span><b>${m.fp}</b></div>
     <div class="row"><span>Missed faults</span><b>${m.fn}</b></div>
     <div class="row"><span>True negatives</span><b>${m.tn}</b></div>` :
    '<p>Add a label column to measure precision, recall and F1.</p>';
  $('rows').innerHTML = alerts.map(r=>
    `<tr><td>${r.step}</td><td>${r.score.toFixed(3)}</td><td>${r.sensor} · ${r.deviation}σ</td><td>${r.label===null?'—':r.label?'Fault':'Normal'}</td></tr>`).join('') ||
    '<tr><td colspan="4">No alerts for this configuration.</td></tr>';
  $('error').textContent = data.warning;
  $('hint').textContent = 'Move over the chart to inspect a reading.';
  plot(data);
  $('export').disabled = false;
}

chart.onpointermove = event=>{
  if (!report) return;
  const f = (event.offsetX*1440/chart.clientWidth-75)/1330;
  const r = report.rows[Math.round(Math.max(0,Math.min(1,f))*(report.rows.length-1))];
  $('hint').textContent = 'Step '+r.step+' · '+report.features.map((name,i)=>name+' '+r.values[i]).join(' · ');
};

async function run(source, name) {
  for (const key of ['run','demo','open','method','q','export']) $(key).disabled = true;
  $('run').textContent = 'Fitting model…';
  try {
    const response = await fetch('/api/run',{method:'POST',headers:{'Content-Type':'application/json'},
      body:JSON.stringify({csv:source,method:$('method').value,quantile:+$('q').value})});
    const data = await response.json();
    if (!response.ok) throw Error(data.error);
    csv = source;
    $('source').textContent = name;
    show(data);
  } catch (e) {
    $('error').textContent = e.message + (report ? ' Previous results retained.' : '');
  } finally {
    for (const key of ['run','demo','open','method','q']) $(key).disabled = false;
    $('run').textContent = 'Run experiment';
    $('export').disabled = !report;
  }
}
$('open').onclick = ()=>$('file').click();
$('file').onchange = async e=>{
  const file = e.target.files[0];
  e.target.value = '';
  if (!file) return;
  if (file.size>1500000) return $('error').textContent = 'Select a CSV smaller than 1.5 MB.';
  run(await file.text(),'Imported');
};
$('q').oninput = ()=>$('pct').value = $('q').value+'%';
$('run').onclick = ()=>run(csv,$('source').textContent);
$('demo').onclick = async ()=>{
  $('method').value = 'ensemble';
  $('q').value = 98;
  $('q').oninput();
  run(await (await fetch('sample.csv')).text(),'Synthetic');
};
$('export').onclick = ()=>{
  const rows = report.rows.map(r=>[r.step,...r.values,r.score,report.threshold,+r.alert,r.sensor,r.deviation,r.label].join(','));
  const header = 'step,'+report.features.join(',')+',score,threshold,alert,sensor,robust_z,label\n';
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([header+rows.join('\n')],{type:'text/csv'}));
  a.download = 'test-scores.csv';
  a.click();
  setTimeout(()=>URL.revokeObjectURL(a.href),1000);
};
$('demo').onclick();
