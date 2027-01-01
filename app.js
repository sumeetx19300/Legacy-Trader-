var $=function(i){return document.getElementById(i)};
function store(k,v){try{if(v===undefined)return localStorage.getItem(k);localStorage.setItem(k,v);return true}catch(e){return null}}
function theme(t){document.documentElement.dataset.theme=t}
theme(store('theme')||'light');
function money(v){return v.toLocaleString('en-IN',{maximumFractionDigits:2,minimumFractionDigits:2})}
function need(ok,msg){if(!ok)throw new Error(msg)}
function n(i){var v=parseFloat($(i).value);need(isFinite(v)&&v>=0,'Fill every field with a number of zero or more.');return v}
function line(box,a,b){var d=document.createElement('div'),s=document.createElement('span'),t=document.createElement('strong');s.textContent=a;t.textContent=b;d.append(s,t);box.append(d)}
function calc(fn){function run(){var o=$('out');o.textContent='';try{fn().forEach(function(r){line(o,r[0],r[1])})}catch(e){o.textContent=e.message}}$('f').addEventListener('input',run);run()}
function net(t){return (t.ex-t.en)*t.q*t.side-t.ch}
function journal(){var list=[];try{list=JSON.parse(store('journal')||'[]')}catch(e){}
 function save(){if(!store('journal',JSON.stringify(list)))alert('This browser is blocking storage. Download the CSV to keep your trades.')}
 function draw(){var body=$('rows');body.textContent='';list.forEach(function(t,i){var tr=body.insertRow();[t.date,t.sym,t.side>0?'Long':'Short',t.en,t.ex,t.q,money(net(t)),t.note].forEach(function(v){tr.insertCell().textContent=v});
   var b=document.createElement('button');b.textContent='Delete';b.onclick=function(){if(confirm('Delete this trade?')){list.splice(i,1);save();draw()}};tr.insertCell().append(b)});
  var s=$('stats'),w=0,total=0;s.textContent='';list.forEach(function(t){total+=net(t);if(net(t)>0)w++});
  line(s,'Trades',list.length);line(s,'Win rate',list.length?(w/list.length*100).toFixed(1)+'%':'-');line(s,'Net P&L',money(total))}
 $('jf').onsubmit=function(e){e.preventDefault();var t=Object.fromEntries(new FormData(e.target));['side','en','ex','q','ch'].forEach(function(k){t[k]=Number(t[k])});list.push(t);save();draw();e.target.reset()};
 $('csv').onclick=function(){var keys=['date','sym','side','en','ex','q','ch','note'];
  function cell(v){v=String(v);if(/^[=+\-@]/.test(v)&&isNaN(v))v="'"+v;return '"'+v.replace(/"/g,'""')+'"'}
  var rows=[keys.concat('net')].concat(list.map(function(t){return keys.map(function(k){return t[k]}).concat(net(t).toFixed(2))}));
  var a=document.createElement('a');a.href=URL.createObjectURL(new Blob([rows.map(function(r){return r.map(cell).join(',')}).join('\n')],{type:'text/csv'}));a.download='trading-journal.csv';a.click()};
 draw()}
document.addEventListener('DOMContentLoaded',function(){
 $('mode').onclick=function(){var t=document.documentElement.dataset.theme==='dark'?'light':'dark';theme(t);store('theme',t)};
 $('search').oninput=function(e){var q=e.target.value.trim().toLowerCase(),r=$('results');r.textContent='';if(q.length<2)return;
  var hit=SEARCH.filter(function(p){return (p[1]+' '+p[2]).toLowerCase().includes(q)}).slice(0,8);
  hit.forEach(function(p){var a=document.createElement('a');a.href=p[0];a.textContent=p[1];r.append(a)});if(!hit.length)r.textContent='No pages found'};
});