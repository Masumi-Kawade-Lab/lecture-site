(function(){
var H=document.documentElement;H.classList.add('js');
// Google サイトの中では上のメニューが二重になるので隠す
var up=[].slice.call(location.ancestorOrigins||[]).join(' ')||document.referrer;
if(window.top!==window.self&&/google/.test(up))H.classList.add('embedded');
// 文節での折り返しに対応していないブラウザー（Safari など）では、かなの後ろで漢字・カタカナ・英数字に変わる所を切れ目にする
if(!(window.CSS&&CSS.supports&&CSS.supports('word-break','auto-phrase'))){
  H.classList.add('phrase');
  var root=document.getElementById('main'),it=document.createTreeWalker(root,NodeFilter.SHOW_TEXT),nodes=[],nd;
  while(nd=it.nextNode())if(nd.data.trim()&&!nd.parentNode.closest('script,style,button'))nodes.push(nd);
  var prev='';
  nodes.forEach(function(n){
    var s=n.data,cut=[],p=prev;
    for(var i=0;i<s.length;i++){
      var a=(i?s[i-1]:p.slice(-1)),b=(i>1?s[i-2]:(p+s.slice(0,i)).slice(-2,-1)),c=s[i];
      var yes=/[ぁ-ん]/.test(a)&&/[一-龠々ァ-ヶA-Za-zＡ-Ｚ0-9０-９「『（]/.test(c);
      if(yes&&/[おご]/.test(a))yes=false;             // お知らせ、ご連絡
      if(yes&&/[りいしきけえちみれせ]/.test(a)&&/[一-龠々]/.test(b)&&/[一-龠々]/.test(c))yes=false; // 取り扱い、繰り返し
      if(/[・：／]/.test(a)&&/[一-龠々ぁ-んァ-ヶA-Za-z]/.test(c))yes=true;
      if(yes)cut.push(i)}
    prev=(p+s).slice(-2);
    for(var k=cut.length-1;k>=0;k--){var t=cut[k]?n.splitText(cut[k]):n;t.parentNode.insertBefore(document.createElement('wbr'),t)}});
}
// 今日以降で最も近い回を示す
var now=new Date();now=new Date(now.getFullYear(),now.getMonth(),now.getDate());
var best=null;
function day(s){var a=s.split(' ')[0].split('-');return new Date(+a[0],a[1]-1,+a[2])}
document.querySelectorAll('.lec').forEach(function(t){
  var hit=null;
  t.querySelectorAll('tr[data-dates]').forEach(function(r){
    r.dataset.dates.split(',').forEach(function(s){var d=day(s);if(d>=now&&(!hit||d<hit.d))hit={d:d,r:r,u:s.split(' ')[1]}})});
  if(!hit)return;
  hit.r.classList.add('now');
  var box=t.closest('section').querySelector('.next');
  if(box){box.textContent='次回'+(hit.u?'・'+hit.u:'')+'：'+(hit.d.getMonth()+1)+'月'+hit.d.getDate()+'日　'+hit.r.querySelector('.n').firstChild.textContent+'　'+hit.r.querySelector('.t').textContent;box.classList.add('on')}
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
// ページ全体の検索：当たった行や項目だけを残し、折りたたみは開いて示す
var q=document.getElementById('q');
if(q){
  q.closest('.find').hidden=false;
  var main=document.getElementById('main'),hit=document.getElementById('hit'),was=null;
  var norm=function(s){return s.normalize('NFKC').toLowerCase()};
  var key=function(s){return norm(s).replace(/第0+(?=\d)/g,'第')};      // 「第8講」で「第０８講」も当たる
  var all=function(e,s){return [].slice.call(e.querySelectorAll(s))};
  var off=function(e,x){e.classList.toggle('nohit',x)};
  var secs=all(main,'section').filter(function(s){return s.parentNode.closest('section')===null});
  var units=[];
  secs.forEach(function(s){
    var h=s.querySelector('h2').textContent;
    all(s,'.lec tbody tr,li,dd,p').forEach(function(e){
      if(e.closest('.bar,#hit')||e.parentNode.closest('li,tr,dd'))return;
      var g=e.closest('[role=tabpanel],.group'),k=g&&g.querySelector('h3,summary'),dt=e.tagName==='DD'?e.previousElementSibling:null;
      units.push({e:e,s:s,name:h,dt:dt,text:key([h,k?k.textContent:'',dt?dt.textContent:'',e.textContent].join(' '))})})});
  var boxes=all(main,'section section,details,ul,ol,dl,table').reverse(),heads=all(main,'section h3,section h4').reverse();
  // 当たった文字に色を付ける（対応しているブラウザーだけ）
  var paint=function(w){
    if(!window.CSS||!CSS.highlights||!window.Highlight)return;
    CSS.highlights.delete('hit');if(!w.length)return;
    var rs=[];
    units.forEach(function(u){if(u.e.classList.contains('nohit'))return;
      var it=document.createTreeWalker(u.e,NodeFilter.SHOW_TEXT),n;
      while(n=it.nextNode()){var s='',at=[],d=n.data;
        for(var i=0;i<d.length;i++){var c=norm(d[i]);for(var j=0;j<c.length;j++)at.push(i);s+=c}
        w.forEach(function(x){for(var p=s.indexOf(x);p>=0;p=s.indexOf(x,p+x.length)){var r=new Range();r.setStart(n,at[p]);r.setEnd(n,at[p+x.length-1]+1);rs.push(r)}})}});
    var hl=new Highlight();rs.forEach(function(r){hl.add(r)});CSS.highlights.set('hit',hl)};
  var search=function(){
    var w=key(q.value).split(/\s+/).filter(Boolean),on=w.length>0,det=all(main,'details');
    if(on&&!was)was=det.map(function(d){return d.open});
    main.classList.toggle('searching',on);
    if(!on){all(main,'.nohit').forEach(function(e){off(e,false)});if(was)det.forEach(function(d,i){d.open=was[i]});was=null;hit.textContent='';paint([]);return}
    var n=0,by={};
    units.forEach(function(u){var ok=w.every(function(x){return u.text.indexOf(x)>=0});off(u.e,!ok);if(u.dt)off(u.dt,!ok);if(ok){n++;by[u.name]=(by[u.name]||0)+1}});
    var live=function(e){return units.some(function(u){return e.contains(u.e)&&!u.e.classList.contains('nohit')})};
    boxes.forEach(function(b){var x=!live(b);off(b,x);if(b.tagName==='DETAILS')b.open=!x});
    heads.forEach(function(h){var any=false;for(var e=h.nextElementSibling;e&&!(/^H[2-4]$/.test(e.tagName)&&e.tagName<=h.tagName);e=e.nextElementSibling)if(live(e))any=true;off(h,!any)});
    secs.forEach(function(s,i){off(s,i>0&&!live(s))});
    hit.textContent=n?n+'件（'+Object.keys(by).map(function(k){return k+' '+by[k]}).join('、')+'）':'「'+q.value.trim()+'」は見つかりません。言葉を短くするか、別の言葉で探してください。';
    paint(q.value.split(/\s+/).map(norm).filter(Boolean))};
  var clear=function(){if(q.value){q.value='';search()}};
  q.addEventListener('input',function(e){if(!e.isComposing)search()});
  q.addEventListener('compositionend',search);
  q.addEventListener('keydown',function(e){if(e.key==='Escape'&&!e.isComposing)clear()});
  tabs.forEach(function(b){b.addEventListener('click',clear)});
  // 目次などページ内のリンクを押したら、検索を終えてその場所へ移る
  document.addEventListener('click',function(e){var a=e.target.closest('a[href^="#"]');if(a)clear()},true);
  if(q.value)search();
}
})();
