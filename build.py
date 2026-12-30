"""授業サイトの生成。 python build.py で _site/ に出力する。
本文は pages/、見た目は assets/ を直す。授業一覧の表は公開中のスプレッドシートから毎回読み取る。
表の中の Zoom や Box のリンクを履歴に残さないため、_site/ はリポジトリに入れない。"""
import concurrent.futures as cf, hashlib, html, re, shutil, sys, urllib.parse as up, urllib.request as ur
from pathlib import Path
import site; sys.path.append(site.getusersitepackages())
from lxml import html as LH

ROOT = Path(__file__).parent
OUT = ROOT / '_site'
SITES = 'https://sites.google.com/view/kawadem-lec-slides/'
# ページ名 → 今の Google サイトでの場所（まだ作っていないページはそちらへつなぐ）
PAGES = {'index': 'home', 'pubecon': 'pubecon', 'pubecon-supple': 'pubecon/pe-supple',
         'pubecon-reading': 'pubecon/PE-RList', 'pubfin': 'pubfin', 'pubfin-supple': 'pubfin/pb-supple',
         'pubfin-reading': 'pubfin/PF-RList', 'archive': '過去教材', 'emtrcs-u': '過去教材/emtrcs-u',
         'emtrcs-g': '過去教材/emtrcs-g', 'macro-u': '過去教材/macro-u', 'macro-g': '過去教材/macro-g'}
# ほかのページにまとめたページ。古いアドレスで開いた人を移す
MOVED = {f'{k}-{s}': f'{k}.html#{s}' for k in ('pubecon', 'pubfin') for s in ('supple', 'reading')}
NOINDEX = True   # 新年度の切り替えまでは検索結果に出さない。切り替え時に False にする
NAV = [('index', 'ホーム'), ('pubecon', '公共経済学'), ('pubfin', '財政学')]
# 何か所にも出てくるリンク
LINKS = {'chat': 'https://notebooklm.google.com/notebook/43036289-36c2-4215-bd42-8313bdabc191',
         'contactform': 'https://docs.google.com/forms/d/e/1FAIpQLSdirEd8SGTVFuTKWXw6n0EUPRBa2rAl4_SLUKEdxOMsq685oA/viewform'}
# 音声付きスライドがある講義：(授業一覧のシート, 解説動画の欄の文字) → スライドの場所
SLIDES = {('1t7CoJAV2q0ABGjVa3KkySQCg1rjUeYWTBbYzGpirD40', '第０８講'): 'https://masumi-kawade-lab.github.io/lecture-pubecon/a08/'}
# 公共経済学の日程と配信の並び：シート → (前期の曜日, 後期の曜日)。シートの「火曜」「金曜」の列をこの順に置く
TERMS = {'1t7CoJAV2q0ABGjVa3KkySQCg1rjUeYWTBbYzGpirD40': '火金', '1qtgRROSCUJZx34HPnbhDt51PARnPeVE4TiRuKFhtqLg': '金火'}
# 2つの大学で同じ授業をする科目：シート → 日程の見出し。シートに2つ目の「日程」の列ができるまでは「未定」と出す
UNIV = ('専大', '○大')
SHARED = {'1513i_or4CqQUxw20_lEoY67zVVXoaGCVoVJgYOvhR6Y': UNIV, '1KuK2F009bbcQZezwK26zKbNcYHZ2-l8OCcAz-QMJvz0': UNIV}
esc = lambda s: html.escape(s or '', quote=True)

def fetch(url):
    for i in range(3):
        try:
            with ur.urlopen(ur.Request(url, headers={'User-Agent': 'Mozilla/5.0'}), timeout=40) as r:
                return r.read().decode('utf-8')
        except OSError:
            if i == 2: raise

def href(key):
    if key in LINKS: return LINKS[key]
    if key in MOVED: return MOVED[key]
    if key not in PAGES: raise KeyError(f'知らないリンク名: {key}')
    return f'{key}.html' if (ROOT / 'pages' / f'{key}.html').exists() else SITES + up.quote(PAGES[key])

def clean(u):
    p = up.urlparse(u)
    return up.parse_qs(p.query)['q'][0] if p.netloc.endswith('google.com') and p.path == '/url' else u

def text(td): return re.sub(r'[\s\u200b]+', ' ', ''.join(td.itertext())).strip(' \u200b')

def sheet(doc):
    """最初のシートを授業一覧の表にする。列は見出しの文字で見分ける。"""
    src = fetch(f'https://docs.google.com/spreadsheets/d/{doc}/htmlembed')
    m = re.search(r'items\.push\(\{name: "(?:[^"\\]|\\.)*", pageUrl: "((?:[^"\\]|\\.)*)"', src)
    if not m: raise ValueError(f'シートが読めない: {doc}')
    url = re.sub(r'\\x(..)', lambda x: chr(int(x[1], 16)), m[1]).replace('\\/', '/')
    rows = []
    for tr in LH.fromstring(fetch(url)).xpath('//table[contains(@class,"waffle")]/tbody/tr'):
        r = []
        for td in tr.xpath('./td'):
            a = td.xpath('.//a/@href')
            r.append((text(td), clean(a[0]) if a else None))
            r += [None] * (int(td.get('colspan') or 1) - 1)      # 結合されたセルの続き
        rows.append(r)
    head = [re.sub(r'\s', '', c[0]) if c else '配信続き' for c in rows[0]]
    if head[0] != '回数' or '内容' not in head: raise ValueError(f'表の見出しが変わった: {head}')
    days = [i for i, h in enumerate(head) if h.endswith('曜') or h.startswith('日')]
    names = SHARED.get(doc)
    live = [i for i, h in enumerate(head) if h.startswith('配信')]
    if doc in TERMS:
        week = [head[i][0] for i in days]        # 配信の列も、日程の列と同じ曜日の順に並んでいる
        if sorted(week) != sorted(TERMS[doc]) or len(live) != 2: raise ValueError(f'日程か配信の列が変わった: {head}')
        days, live = ([cols[week.index(w)] for w in TERMS[doc]] for cols in (days, live))
        names = tuple(f'{t}({w})' for t, w in zip('前後', TERMS[doc]))
    if len(days) > 1 and not names: raise ValueError(f'日程の列が増えた: {head}')
    known = {'回数', '準備', '解説動画', '配布', '内容', '参考', '数理', '関連', '補助', '配信続き', '配信'} | {head[i] for i in days}
    if set(head) - known: raise ValueError(f'知らない列がある: {set(head) - known}')
    def show(c, label=None):
        if not c or c[0] in ('', '―'): return ''
        t = label or c[0]
        if c[1]: return f'<a href="{esc(c[1])}">{esc(t)}</a>'
        return f'<span class="off">{esc(c[0])}</span>'
    out = []
    for r in rows[1:]:
        r += [None] * (len(head) - len(r))
        g = lambda h: r[head.index(h)] if h in head else None
        if not any(c and c[0] for c in r): continue
        num, st = g('回数')[0], (g('準備') or ('',))[0]
        n = f'第{num}回' if num else '続き'
        mark = f'<span class="st">{esc(st)}</span>' if st not in ('', '了') else ''
        iso, ds = [], []
        for j, i in enumerate(days):
            if not r[i] or not r[i][0]: ds.append(''); continue
            m = re.fullmatch(r'(\d\d)/(\d\d)/(\d\d)', r[i][0])
            if m:
                iso.append(f'20{m[1]}-{m[2]}-{m[3]}' + (f' {names[j]}' if names else ''))
                ds.append(f'<span title="20{m[1]}年">{int(m[2])}/{int(m[3])}</span>')
            else: ds.append(esc(r[i][0].strip('【】')))
        if not iso: ds.sort(key=lambda x: not x)      # 「前講合併」だけの行は左の列に出す
        if doc in SHARED and len(days) == 1: ds.append('<span class="off">未定</span>' if iso else ds[0])
        pdf = g('配布')
        sl = SLIDES.get((doc, (g('解説動画') or ('',))[0]))
        lv = []
        for i, lab in zip(live, '前後' if len(live) > 1 else ['']):
            c = r[i]
            if c and c[0]: lv.append(show(c, lab or None) if c[1] else f'<span class="off">{lab} {esc(c[0])}</span>')
        ex = ''.join(show(g(h), h) for h in ('参考', '数理', '関連', '補助'))
        dcell = lambda ds: ''.join(f'<td class="d" data-h="{t}">{x}</td>' if x else '<td class="d"></td>' for t, x in zip(names, ds)) if names else f'<td class="d">{"".join(ds)}</td>'
        out.append(f'<tr{" data-dates=" + chr(34) + ",".join(iso) + chr(34) if iso else ""}>'
                   f'<td class="n">{n}{mark}</td><td class="t">{esc(g("内容")[0])}</td>{dcell(ds)}'
                   f'<td class="v l">{show(g("解説動画"))}{show(("HTML", sl)) if sl else ""}{show(pdf, "PDF")}</td>'
                   + (f'<td class="p l" data-h="配信">{"".join(lv)}</td>' if lv else '<td class="p l"></td>' if live else '')
                   + (f'<td class="l" data-h="補足">{ex}</td></tr>' if ex else '<td class="l"></td></tr>'))
    return ('<table class="lec"><thead><tr><th>回</th><th>内容</th>' + (''.join(f'<th>{t}</th>' for t in names) if names else '<th>日程</th>') + '<th>解説動画・配布</th>' + ('<th>配信</th>' if live else '') + '<th>補足</th></tr></thead>\n<tbody>'
            + '\n'.join(out) + '</tbody></table>')

def folder(fid):
    """公開中の Drive フォルダを、ファイル一覧の表にする。"""
    rows = []
    for x in LH.fromstring(fetch(f'https://drive.google.com/embeddedfolderview?id={fid}#list')).xpath('//div[starts-with(@id,"entry-")]'):
        name, date = (x.xpath(f'string(.//*[@class="flip-entry-{c}"])').strip() for c in ('title', 'last-modified'))
        m = re.fullmatch(r'(\d+)/(\d+)/(\d\d)', date)
        if m: date = f'20{m[3]}/{int(m[1]):02}/{int(m[2]):02}'
        rows.append(f'<tr><td><a href="{esc(x.xpath(".//a/@href")[0])}">{esc(name)}</a></td><td>{esc(date)}</td></tr>')
    if not rows: raise ValueError(f'フォルダが読めない: {fid}')
    return ('<table class="files"><thead><tr><th>タイトル</th><th>最終更新</th></tr></thead>\n<tbody>' + '\n'.join(rows)
            + f'</tbody></table>\n<p class="note"><a href="https://drive.google.com/drive/folders/{fid}">フォルダを開く</a></p>')

KIND = [('youtu', '動画'), ('forms.gle', 'フォーム'), ('notebooklm', 'チャット'), ('drive.google', '資料'), ('note.com', '記事')]
def externals(m):
    tag, u = m[0], m[1]
    return tag if not u.startswith('http') else tag[:-1] + ' target="_blank" rel="noopener">'

def kinds(m):
    k = next((v for s, v in KIND if s in m[2]), '')
    return m[0] + (f'<span class="k">{k}</span>' if k else '')

def main():
    src = {p.stem: p.read_text('utf-8') for p in sorted((ROOT / 'pages').glob('*.html'))}
    ids = sorted({i for t in src.values() for i in re.findall(r'\{\{(sheet|folder):([\w-]+)\}\}', t)})
    with cf.ThreadPoolExecutor(4) as ex: tables = dict(zip(ids, ex.map(lambda i: {'sheet': sheet, 'folder': folder}[i[0]](i[1]), ids)))
    shutil.rmtree(OUT, ignore_errors=True); (OUT / 'assets').mkdir(parents=True)
    for f in (ROOT / 'assets').iterdir(): shutil.copy(f, OUT / 'assets')
    (OUT / '.nojekyll').touch()
    # 直したときに、ブラウザーに残った古い見た目と新しい本文が混ざらないように番号を付ける
    ver = {n: hashlib.sha256((ROOT / 'assets' / n).read_bytes().replace(b'\r\n', b'\n')).hexdigest()[:8] for n in ('style.css', 'site.js')}
    for key, t in src.items():
        meta, body = t.split('\n', 1)
        title, nav = re.fullmatch(r'<!-- title: (.*) \| nav: (.*) -->', meta).groups()
        body = re.sub(r'\{\{(sheet|folder):([\w-]+)\}\}', lambda m: tables[m[1], m[2]], body)
        body = re.sub(r'\{\{([\w-]+)\}\}', lambda m: esc(href(m[1])), body)
        body = re.sub(r'(<li><a href="([^"]*)">[^<]*</a>)(?=<small>|</li>)', lambda m: kinds([m[0], m[1], m[2]]), body) if 'class="res"' in body else body
        menu = ''.join(f'<a href="{href(k)}"{" aria-current=page" if k == nav else ""}>{n}</a>' for k, n in NAV)
        name = '川出真清 学修教材サイト'
        page = f'''<!DOCTYPE html>
<html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">{'<meta name="robots" content="noindex">' if NOINDEX else ""}
<title>{esc(title if key == "index" else f"{title}｜{name}")}</title><link rel="stylesheet" href="assets/style.css?{ver["style.css"]}"></head>
<body><a class="skip" href="#main">本文へ</a>
<header class="site"><div class="wrap"><a class="name" href="{href("index")}">{name}</a><nav aria-label="サイト内">{menu}</nav></div></header>
<main id="main">{body}</main>
<footer><div class="wrap"><a href="https://creativecommons.org/licenses/by-nc/4.0/deed.ja"><img src="assets/cc-by-nc.png" alt="クリエイティブ・コモンズ・ライセンス" width="88" height="31"></a>この作品は<a href="http://creativecommons.org/licenses/by-nc/4.0/deed.ja">クリエイティブ・コモンズ 表示 - 非営利 4.0 国際 ライセンス</a>の下に提供されています。</div></footer>
<script src="assets/site.js?{ver["site.js"]}"></script></body></html>'''
        (OUT / f'{key}.html').write_text(re.sub(r'<a href="([^"]*)">', externals, page), 'utf-8')
    for k, to in MOVED.items():
        (OUT / f'{k}.html').write_text(f'<!DOCTYPE html><html lang="ja"><head><meta charset="utf-8"><meta name="robots" content="noindex"><title>移動しました</title><meta http-equiv="refresh" content="1;url={to}">'
            f'<script>location.replace("{to.split("#")[0]}"+(location.hash.replace("#ask","#contact")||"#{to.split("#")[1]}"))</script></head><body><p><a href="{to}">このページの内容は、授業ページの中に移りました。</a></p></body></html>', 'utf-8')
    print(len(src), 'ページを', OUT, 'に出力')

if __name__ == '__main__': main()
