(function(){
var H=document.documentElement;H.classList.add('js');
// Google サイトの中では上のメニューが二重になるので隠す
var up=[].slice.call(location.ancestorOrigins||[]).join(' ')||document.referrer;
if(window.top!==window.self&&/google/.test(up))H.classList.add('embedded');
// 今日以降で最も近い回を示す
var now=new Date();now=new Date(now.getFullYear(),now.getMonth(),now.getDate());
var W='日月火水木金土',best=null;
function day(s){var a=s.split(' ')[0].split('-');return new Date(+a[0],a[1]-1,+a[2])}
document.querySelectorAll('.lec').forEach(function(t){
  var hit=null;
  t.querySelectorAll('tr[data-dates]').forEach(function(r){
    r.dataset.dates.split(',').forEach(function(s){var d=day(s);if(d>=now&&(!hit||d<hit.d))hit={d:d,r:r,u:s.split(' ')[1]}})});
  if(!hit)return;
  hit.r.classList.add('now');
  var box=t.closest('section').querySelector('.next');
  if(box){box.textContent='次回'+(hit.u?'（'+hit.u+'）':'')+'：'+(hit.d.getMonth()+1)+'月'+hit.d.getDate()+'日（'+W[hit.d.getDay()]+'）　'+hit.r.querySelector('.n').firstChild.textContent+'　'+hit.r.querySelector('.t').textContent;box.classList.add('on')}
  if(!best||hit.d<best.d)best={d:hit.d,p:t.closest('[role=tabpanel]')};
});
// A・B の切り替え
var tabs=[].slice.call(document.querySelectorAll('[role=tab]'));
function show(id,focus){tabs.forEach(function(b){var on=b.getAttribute('aria-controls')===id;b.setAttribute('aria-selected',on);b.tabIndex=on?0:-1;document.getElementById(b.getAttribute('aria-controls')).hidden=!on;if(on&&focus)b.focus()})}
if(tabs.length){
  var ids=tabs.map(function(b){return b.getAttribute('aria-controls')});
  var fromHash=function(){var h=location.hash.slice(1);if(ids.indexOf(h)>=0){show(h);return true}};
  if(!fromHash())show(best&&best.p?best.p.id:ids[0]);
  addEventListener('hashchange',fromHash);
  tabs.forEach(function(b,i){
    b.addEventListener('click',function(){show(ids[i])});
    b.addEventListener('keydown',function(e){var k={ArrowRight:1,ArrowLeft:-1}[e.key];if(k)show(ids[(i+k+ids.length)%ids.length],true)})});
}
// 折りたたみの中へのリンクで開く
var openTo=function(){var d=document.getElementById(location.hash.slice(1));if(d&&d.tagName==='DETAILS'){d.open=true;d.scrollIntoView()}};
openTo();addEventListener('hashchange',openTo);
// 補助情報の絞り込み
var q=document.getElementById('q');
if(q){
  q.closest('.find').hidden=false;
  var norm=function(s){return s.normalize('NFKC').toLowerCase()};
  q.addEventListener('input',function(){
    var w=norm(q.value).split(/\s+/).filter(Boolean),n=0;
    document.querySelectorAll('.group').forEach(function(g){
      var any=false,head=norm(g.querySelector('h2,summary').textContent);
      g.querySelectorAll('.res li').forEach(function(li){var s=head+norm(li.textContent),ok=w.every(function(x){return s.indexOf(x)>=0});li.hidden=!ok;if(ok){any=true;n++}});
      g.hidden=!any;if(g.tagName==='DETAILS')g.open=!!w.length&&any});
    document.getElementById('hit').textContent=w.length?(n?n+'件':'見つかりません。言葉を短くするか、授業運営の質問チャットで聞いてください。'):'';
  });
}
})();
