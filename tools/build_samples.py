"""報告メールの案文例をPDFにする（ページで実際に作った文面をそのまま載せる）。

使い方（リポジトリの直下で）: python3 tools/build_samples.py [出力先フォルダ]
出力: 雨天出動_報告メール_案文例.pdf（既定は dist/）
例のデータはすべてダミー。フォントの前提は tools/shots.py と同じ。
"""
import json, re, sys, html, pathlib, tempfile
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / 'dist'
OUT.mkdir(parents=True, exist_ok=True)
PAGE = (ROOT / 'index.html').as_uri()
FONT = ROOT / 'tools' / '.fonts' / 'package'
css = ''
if (FONT / '400.css').exists():
    css = ''.join((FONT / f'{w}.css').read_text().replace('./files/', (FONT / 'files').as_uri() + '/') for w in ('400', '700'))

cfg = {"to": ["report1@example.jp"], "cc": [], "company": "ミザック株式会社"}
base = {"me": "山田", "area": "東部方面", "rDate": "2026-11-05", "rTime": "05:00", "n1": "山田 太郎", "p1": "090-0000-0000",
        "n2": "佐藤 次郎", "p2": "090-1111-1111", "type": "start", "planB": "6", "doneB": "6", "contB": "9",
        "result": "ok", "abnN": "1", "other": "", "contSame": True, "cn1": "", "cp1": "", "cn2": "", "cp2": ""}
ng = dict(result="ng", place1="生野区〇〇1丁目 〇〇交差点付近", what1="マンホールから水があふれている", cwo1="鈴木",
          call1="07:25", act1="CWOの指示で、約10ｍ後方から通行車両の誘導を実施（CWOと交代まで）")

# (色, 見出し, いつ送るか, ひとこと, フォームの値)
CASES = [
    ('s', '出動（業務開始報告）', '従事対応時間域が始まる前（この例では 06:00 より前）',
     '5時にアラートが届き、06:00～09:00 を担当するとき。', dict(type='start')),
    ('p', '経過（継続・経過報告）', 'いまの3時間の終わりごろ、次の3時間が始まる前（この例では 09:00 より前）',
     '06:00～09:00 のあと、09:00～12:00 も続けるとき。経過は続けるときだけ送ります。', dict(type='prog')),
    ('e', '終了（業務終了報告）', '実施済時間域が終わってから（この例では 12:00 を過ぎてから）',
     '06:00～12:00 まで出動して終わるとき。時間は出動から最後まで通しで書きます。', dict(type='end', doneB='9')),
    ('x', '異常があったとき（例：終了報告）', 'エリアマネージャーに電話して指示をもらったあと',
     '「異常あり」を選ぶと、案文の例②に、異常内容・電話の応答時刻・対応内容が足されます。', dict(type='end', doneB='9', **ng)),
]

def grab(b, form):
    ctx = b.new_context(locale='ja-JP', color_scheme='light')
    if css: ctx.route(re.compile(r'https://fonts\.(googleapis|gstatic)\.com/.*'), lambda r: r.abort())
    ctx.add_init_script("localStorage.clear();"
                        f"localStorage.setItem('rainReport.cfg.v1', {json.dumps(json.dumps(cfg))});"
                        f"localStorage.setItem('rainReport.form.v1', {json.dumps(json.dumps(form, ensure_ascii=False))});")
    pg = ctx.new_page(); pg.goto(PAGE); pg.wait_for_timeout(300)
    sub, body = pg.locator('#pvSub').text_content(), pg.locator('#pvBody').text_content()
    ctx.close()
    if '●' in sub + body: raise SystemExit('未入力（●）が残っています: ' + sub)
    return sub, body

def card(color, title, when, note, sub, body):
    return f'''<section class="card {color}">
  <div class="hd"><span class="tag {color}">{html.escape(title)}</span><span class="when">送るとき：{html.escape(when)}</span></div>
  <p class="note">{html.escape(note)}</p>
  <div class="mail"><div class="sub"><b>件名</b>{html.escape(sub)}</div><pre>{html.escape(body)}</pre></div>
</section>'''

TPL = '''<!doctype html><html lang="ja"><head><meta charset="utf-8"><title>雨天出動 報告メール 案文例</title>
<style>
*,*::before,*::after{box-sizing:border-box}
:root{--ink:#14212b;--muted:#566878;--line:#cbd7df;--soft:#f6f9fb;--start:#c2410c;--prog:#1d4ed8;--end:#15803d;--miss:#b42318;
  --font:"BIZ UDPGothic","Hiragino Sans","Hiragino Kaku Gothic ProN","Yu Gothic UI","Meiryo",system-ui,sans-serif}
@page{size:A4;margin:12mm}
body{margin:0;color:var(--ink);font-family:var(--font);font-size:14px;line-height:1.55}
header{display:flex;justify-content:space-between;align-items:flex-end;gap:12px;border-bottom:3px solid var(--ink);padding-bottom:6px;margin-bottom:12px}
h1{font-size:24px;margin:0;line-height:1.3}
.lead{margin:2px 0 0;font-size:13.5px;color:var(--muted)}
.draft{font-size:13px;font-weight:700;color:var(--miss);border:2px solid var(--miss);border-radius:6px;padding:2px 8px;white-space:nowrap}
.card{border:2px solid var(--line);border-left-width:8px;border-radius:12px;padding:10px 14px;margin-bottom:12px;break-inside:avoid}
.card.s{border-left-color:var(--start)} .card.p{border-left-color:var(--prog)} .card.e{border-left-color:var(--end)} .card.x{border-left-color:var(--miss)}
.hd{display:flex;align-items:center;gap:10px;flex-wrap:wrap}
.tag{color:#fff;font-weight:700;border-radius:6px;padding:0 10px;font-size:16px;line-height:1.7}
.tag.s{background:var(--start)} .tag.p{background:var(--prog)} .tag.e{background:var(--end)} .tag.x{background:var(--miss)}
.when{font-weight:700;font-size:14px}
.note{margin:4px 0 6px;font-size:13.5px}
.mail{background:var(--soft);border:1px solid var(--line);border-radius:8px;padding:8px 12px}
.sub{font-size:13.5px;border-bottom:1px solid var(--line);padding-bottom:4px;margin-bottom:4px}
.sub b{display:inline-block;margin-right:10px;color:var(--muted)}
pre{margin:0;font-family:var(--font);font-size:13.5px;line-height:1.6;white-space:pre-wrap;word-break:break-all}
.foot{font-size:13px;color:var(--muted);border-top:1px solid var(--line);padding-top:6px}
</style></head><body>
<header><div><h1>報告メールの案文例</h1>
<p class="lead">ページで入力すると、運用マニュアルの案文どおりにこの文面ができます。宛先・CC は自動で入ります（ここでは省略）。<br>
例：東部方面／2026年11月5日 5時00分にアラート受信／担当 山田・佐藤（名前と電話番号はダミー）</p></div>
<span class="draft">たたき台 {date}</span></header>
{cards}
<p class="foot">結果報告は3種類から選びます：異常なし（案文の例①）／異常あり（例②）／その他（自分で書いた文がそのまま入ります。例③）。</p>
</body></html>'''

with sync_playwright() as p:
    b = p.chromium.launch(args=['--lang=ja-JP'])
    cards = [card(c, t, w, n, *grab(b, dict(base, **f))) for c, t, w, n, f in CASES]
    ctx = b.new_context(locale='ja-JP', color_scheme='light')
    if css: ctx.route(re.compile(r'https://fonts\.(googleapis|gstatic)\.com/.*'), lambda r: r.abort())
    # フォントを file:// から読むので、いったんファイルに書いて開く
    tmp = pathlib.Path(tempfile.mkdtemp()) / 'samples.html'
    tmp.write_text(TPL.replace('{cards}', '\n'.join(cards)).replace('{date}', '2026-11-29'), encoding='utf-8')
    pg = ctx.new_page(); pg.goto(tmp.as_uri())
    if css: pg.add_style_tag(content=css)
    pg.wait_for_timeout(800); pg.emulate_media(media='print')
    pg.pdf(path=str(OUT / '雨天出動_報告メール_案文例.pdf'), format='A4', print_background=True, prefer_css_page_size=True)
    pg.set_viewport_size({'width': 720, 'height': 1000})
    if len(sys.argv) > 2: pg.screenshot(path=sys.argv[2], full_page=True)
    b.close()
print('PDF ->', OUT)
