"""旧ページの文とリンクが、新しいページに残っているかを確かめる。
python check.py 旧ページのフォルダ  → _check/ に結果を書く。"""
import html, re, sys, unicodedata, urllib.parse as up
from pathlib import Path
import site; sys.path.append(site.getusersitepackages())
from lxml import html as LH
ROOT = Path(__file__).parent
MAP = {'01_ホーム': 'index', '02_公共経済学': 'pubecon', '03_公共経済学_講義補助情報': 'pubecon-supple',
       '04_公共経済学_参考文献目録': 'pubecon-supple', '05_財政学': 'pubfin', '06_財政学_講義補助情報': 'pubfin-supple',
       '07_財政学_参考文献目録': 'pubfin-supple', '08_過去教材': 'archive', '09_過去教材_学部計量経済学': 'emtrcs-u',
       '10_過去教材_大学院計量経済分析': 'emtrcs-g', '11_過去教材_学部マクロ経済学Ⅰ': 'macro-u', '12_過去教材_大学院マクロ経済分析': 'macro-g'}
SITES = 'https://sites.google.com/view/kawadem-lec-slides/'
sys.path.insert(0, str(ROOT)); from build import PAGES
norm = lambda s: re.sub(r'[\s\u200b:：、。・「」『』（）()＠@=＝]+', '', unicodedata.normalize('NFKC', s)).lower()
def link(u):
    u = up.unquote(html.unescape(u)).strip()
    if u.startswith(SITES): u = {up.unquote(SITES + v): k for k, v in PAGES.items()}.get(u.rstrip('/'), u)
    u = re.sub(r'\.html(#.*)?$', '', u)
    u = re.sub(r'[?&](_gl|usp|feature|si)=[^&]*', '', u)
    u = {'pubecon-reading': 'pubecon-supple', 'pubfin-reading': 'pubfin-supple'}.get(u, u)
    return re.sub(r'^https?://(www\.)?', '', u).rstrip('/')
def main(old):
    new = {}
    for k in MAP.values():
        d = LH.fromstring((ROOT / '_site' / f'{k}.html').read_text('utf-8'))
        new[k] = (norm(''.join(d.xpath('//body')[0].itertext())), {link(a) for a in d.xpath('//a/@href')})
    alltext, alllinks = ''.join(v[0] for v in new.values()), set().union(*(v[1] for v in new.values()))
    for o, k in MAP.items():
        d = LH.fromstring((old / f'{o}.html').read_text('utf-8')); m = d.xpath('//main')[0]
        # 2枚目以降のシート（本年度不使用）は対象外
        for p in m.xpath('.//div[contains(@class,"sheet")]'):
            for x in p.xpath('./div[contains(@class,"pane")]')[1:]: x.drop_tree()
            for x in p.xpath('./div[contains(@class,"tabs")]'): x.drop_tree()
        for x in m.xpath('.//style|.//script'): x.drop_tree()
        cells = [t for t in (''.join(td.itertext()) for td in m.xpath('.//div[contains(@class,"sheet")]//td')) if norm(t)]
        links = [(link(a.get('href')), ''.join(a.itertext()).strip()) for a in m.xpath('.//a[@href]') if not a.get('href').startswith('#')]
        for x in m.xpath('.//div[contains(@class,"sheet")]'): x.drop_tree()
        for x in m.xpath('.//br'): x.tail = '\n' + (x.tail or '')
        parts = []
        for b in m.xpath('.//p|.//h1|.//h2|.//h3|.//div[contains(@class,"lic")]'):
            parts += [s for s in re.split(r'[。\n]', ''.join(b.itertext())) if norm(s)]
        miss = [s.strip() for s in dict.fromkeys(parts) if norm(s) not in new[k][0]]
        ml = [x for x in dict.fromkeys(links) if x[0] not in new[k][1]]
        print(f'\n## {o} → {k}  文 {len(parts)}（そのまま残っていない {len(miss)}） リンク {len(set(l for l, _ in links))}（ない {len(ml)}） 表のセル {len(cells)}')
        for s in miss: print('  文', '(別ページにあり)' if norm(s) in alltext else '', s)
        for l in ml: print('  リンク', '(別ページにあり)' if l[0] in alllinks else '', l)
main(Path(sys.argv[1]))
