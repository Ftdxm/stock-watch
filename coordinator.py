#!/usr/bin/env python3
"""Stock Watch — Coordinator. Generates professional dashboard with inline sparklines."""

import json, subprocess, sys, math
from datetime import datetime
from pathlib import Path

BASE = Path(__file__).parent
REPORTS = BASE / 'reports'
REPORTS.mkdir(exist_ok=True)
VAULT = Path('/vault/StockWatch/reports')
VAULT.mkdir(parents=True, exist_ok=True)

def sparkline_svg(prices, width=140, height=36, color='#3fb950'):
    """Generate an inline SVG sparkline from price data."""
    if not prices or len(prices) < 2:
        return ''
    mn, mx = min(prices), max(prices)
    rng = mx - mn if mx != mn else 1
    pts = []
    n = len(prices)
    for i, p in enumerate(prices):
        x = (i / (n-1)) * (width - 4) + 2
        y = height - 4 - ((p - mn) / rng) * (height - 8)
        pts.append(f'{x:.1f},{y:.1f}')
    path = ' '.join(pts)
    # Gradient fill
    grad = f'<linearGradient id="g_{id(prices)}" x1="0" y1="0" x2="0" y2="1">' \
           f'<stop offset="0%" stop-color="{color}" stop-opacity="0.25"/>' \
           f'<stop offset="100%" stop-color="{color}" stop-opacity="0.0"/></linearGradient>'
    fill = f'<polygon fill="url(#g_{id(prices)})" points="2,{height-4} {path} {width-2},{height-4}"/>'
    return f'<svg width="{width}" height="{height}" viewBox="0 0 {width} {height}" xmlns="http://www.w3.org/2000/svg">{grad}{fill}<polyline fill="none" stroke="{color}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" points="{path}"/><circle cx="{pts[-1].split(",")[0]}" cy="{pts[-1].split(",")[1]}" r="2.5" fill="{color}"/></svg>'

def run(agent, name):
    print(f'  {name}...', end='', flush=True)
    r = subprocess.run([sys.executable, str(BASE/f'{agent}.py')], capture_output=True, text=True, timeout=300)
    if r.returncode: print(f'⚠️\n{r.stderr[:300]}')
    else: print('✅')

def fmt_mcap(v):
    if not v: return '—'
    v = float(v)
    for u in ['','K','M','B','T']:
        if abs(v) < 1000: return f'{v:.1f}{u}'
        v /= 1000
    return f'{v:.1f}T'

def gen():
    today = datetime.now().strftime('%Y%m%d')
    date_hr = datetime.now().strftime('%B %d, %Y · %H:%M')
    
    tech = json.loads((REPORTS/f'data_{today}.json').read_text()) if (REPORTS/f'data_{today}.json').exists() else []
    news = json.loads((REPORTS/f'news_{today}.json').read_text()) if (REPORTS/f'news_{today}.json').exists() else {}
    cfg = json.loads((BASE/'config.json').read_text())
    
    cats = {'US':[],'HK':[],'ETF':[]}
    for r in tech:
        for c in cats:
            if r.get('ticker') in cfg.get(c,[]): cats[c].append(r)
    
    cat_names = {'US':'🇺🇸 US EQUITIES','HK':'🇭🇰 HONG KONG','ETF':'📊 ETFs'}
    
    h = []
    h.append('''<!DOCTYPE html><html lang="en"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Stock Watch — ''' + date_hr + '''</title>
<style>
*{margin:0;padding:0;box-sizing:border-box}
body{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',system-ui,sans-serif;background:#0a0e14;color:#c9d1d9;padding:24px}
.dash{max-width:1400px;margin:0 auto}
h1{font-size:22px;font-weight:600;color:#f0f6fc;letter-spacing:-0.3px;display:flex;align-items:center;gap:10px}
.sub{color:#6e7681;font-size:13px;margin:4px 0 20px;display:flex;gap:16px;flex-wrap:wrap}
.sub span{padding:2px 10px;background:#161b22;border-radius:12px;border:1px solid #21262d}
.nav{display:flex;gap:6px;margin-bottom:20px;flex-wrap:wrap}
.nav a{color:#58a6ff;text-decoration:none;padding:4px 14px;border-radius:14px;border:1px solid #30363d;font-size:12px;transition:.15s}
.nav a:hover{background:#1f6feb22;border-color:#58a6ff}
.stitle{font-size:13px;font-weight:600;color:#8b949e;text-transform:uppercase;letter-spacing:1px;margin:20px 0 10px;padding-bottom:6px;border-bottom:1px solid #21262d}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(380px,1fr));gap:8px;margin-bottom:8px}
.card{background:#111820;border:1px solid #21262d;border-radius:8px;padding:12px 14px;transition:border-color .15s;position:relative}
.card:hover{border-color:#30363d}
.top{display:flex;align-items:center;gap:8px;margin-bottom:4px}
.tkr{font-size:14px;font-weight:700;color:#f0f6fc;text-decoration:none;min-width:70px}
.tkr:hover{color:#58a6ff}
.pr{font-size:15px;font-weight:600;margin-left:auto;white-space:nowrap}
.pos{color:#3fb950}.neg{color:#f85149}
.ch{font-size:11px;margin-left:4px}
.body{display:flex;gap:10px;align-items:stretch;margin-top:6px}
.chart-col{flex-shrink:0;display:flex;align-items:center;padding:2px 0}
.info-col{flex:1;min-width:0;display:flex;flex-direction:column;gap:3px}
.tag-row{display:flex;flex-wrap:wrap;gap:3px}
.tag{font-size:10px;padding:1px 6px;border-radius:4px;font-weight:500;line-height:1.6}
.tb{background:#3fb95018;color:#3fb950;border:1px solid #3fb95030}
.tbr{background:#f8514918;color:#f85149;border:1px solid #f8514930}
.tn{background:#8b949e18;color:#8b949e;border:1px solid #8b949e30}
.ti{background:#58a6ff18;color:#58a6ff;border:1px solid #58a6ff30}
.tw{background:#d2992218;color:#d29922;border:1px solid #d2992230}
.meta{font-size:11px;color:#6e7681;display:flex;gap:10px;flex-wrap:wrap;line-height:1.5}
.meta b{color:#8b949e}
.news-box{background:#111820;border:1px solid #21262d;border-radius:8px;padding:12px 14px;margin-bottom:8px}
.ni{display:flex;gap:8px;padding:6px 0;border-bottom:1px solid #1c2128;font-size:12px;align-items:flex-start}
.ni:last-child{border:0}
.nd{color:#58a6ff;text-decoration:none;flex:1}
.nd:hover{text-decoration:underline}
.ns{color:#6e7681;white-space:nowrap;font-size:10px;padding-top:1px}
.sect{margin-top:24px}
.sect:first-child{margin-top:0}
@media(max-width:820px){.grid{grid-template-columns:1fr}}
.candle-mini{width:140px;height:36px}
</style></head><body><div class="dash">
<h1>📊 Stock Watch Dashboard</h1>
<div class="sub"><span>''' + date_hr + '''</span><span>''' + str(len(tech)) + ''' stocks</span><span>''' + (news.get('general',[{}])[0].get('title','')[:50] if news.get('general') else '') + '''</span></div>
<div class="nav">''')
    
    for c in ['US','HK','ETF']:
        count = len(cats[c])
        if count:
            h.append(f'<a href="#{c}">{cat_names[c]} ({count})</a>')
    h.append(f'<a href="#news">📰 News ({len(news.get("general",[]))})</a></div>')
    
    # === STOCK CARDS ===
    for cn,cr in cats.items():
        if not cr: continue
        h.append(f'<div class="sect" id="{cn}"><div class="stitle">{cat_names[cn]}</div><div class="grid">')
        
        for r in cr:
            ticker = r['ticker']
            p = r['price']; chg = r['change_pct']
            cc = 'pos' if chg>=0 else 'neg'
            arrow = '▲' if chg>=0 else '▼'
            prices = r.get('close_prices', [])
            sp_color = '#3fb950' if chg>=0 else '#f85149'
            sp = sparkline_svg(prices, 140, 36, sp_color) if prices else ''
            
            pat_tags = ''
            for pat_name, direction in r.get('patterns',{}).items():
                cls = 'tb' if direction=='bullish' else ('tbr' if direction=='bearish' else 'tn')
                pat_tags += f'<span class="tag {cls}">{pat_name[:16]}</span>'
            
            rsi = r['rsi']
            rsi_tag = f'<span class="tag {"tbr" if rsi>70 else "tb" if rsi<30 else "tn"}">RSI {rsi:.0f}</span>'
            if rsi > 70: rsi_tag += '<span class="tag tw">Overbought</span>'
            elif rsi < 30: rsi_tag += '<span class="tag tb">Oversold</span>'
            
            macd_s = r['macd']['status']
            macd_tag = f'<span class="tag {"tb" if macd_s=="BULLISH" else "tbr"}">MACD {macd_s[:4]}</span>'
            
            vol_r = r.get('volume_ratio',1)
            vs = 'EXTREME' if vol_r>2 else 'HIGH' if vol_r>1.5 else 'NORMAL' if vol_r>0.7 else 'LOW'
            vc = 'tw' if vol_r>2 else 'ti'
            vol_tag = f'<span class="tag {vc}">Vol {vs}</span>'
            
            bb = r.get('bb_width',0)
            bb_tag = f'<span class="tag ti">BB {bb:.1f}%</span>'
            
            ma = r.get('moving_avg',{})
            ma20 = ma.get('ma20','—')
            
            h.append(f'''<div class="card">
<div class="top">
<a class="tkr" href="{ticker}_{today}.html">{ticker}</a>
<span class="pr {cc}">${p:,.2f} <span class="ch">{arrow}{abs(chg):.2f}%</span></span>
</div>
<div class="body">
<div class="chart-col">{sp}</div>
<div class="info-col">
<div class="tag-row">{rsi_tag}{macd_tag}{vol_tag}{bb_tag}</div>
<div class="tag-row">{pat_tags}</div>
<div class="meta">MA20: <b>${ma20:,.2f}</b>''' + 
(f' · P/E: <b>{r["pe"]}</b>' if r.get('pe') else '') + 
(f' · MCap: <b>{fmt_mcap(r.get("market_cap"))}</b>' if r.get('market_cap') else '') +
'''</div>
</div>
</div>
</div>''')
        
        h.append('</div></div>')
    
    # === NEWS SECTION ===
    h.append(f'<div class="sect" id="news"><div class="stitle">📰 Financial News</div><div class="news-box">')
    for a in news.get('general',[])[:12]:
        title = a.get('title','')
        source = a.get('source','')
        link = a.get('link','#')
        h.append(f'<div class="ni"><a class="nd" href="{link}" target="_blank">{title[:120]}</a><span class="ns">{source}</span></div>')
    h.append('</div></div>')
    
    # === TICKER NEWS ===
    tn = news.get('ticker_news',{})
    if tn:
        h.append(f'<div class="stitle">🎯 Ticker Mentions</div><div class="grid">')
        for tic, arts in sorted(tn.items()):
            if not arts: continue
            h.append(f'<div class="news-box"><div class="top"><span class="tkr" style="min-width:auto">{tic}</span></div>')
            for a in arts[:3]:
                h.append(f'<div class="ni"><a class="nd" href="{a.get("link","#")}" target="_blank">{a["title"][:100]}</a><span class="ns">{a.get("source","")}</span></div>')
            h.append('</div>')
        h.append('</div>')
    
    h.append('''
<div style="margin-top:20px;padding:10px 14px;background:#0d1117;border:1px solid #21262d;border-radius:6px;font-size:11px;color:#6e7681;line-height:1.7">
<b>Legend</b> · RSI &lt;30 Oversold &gt;70 Overbought · MACD BULLISH=upward momentum · BB width=volatility<br> 
Candle patterns: 🟢 Bullish 🔴 Bearish ⚪ Neutral · Vol EXTREME &gt;2x average · Charts auto-refresh with market data
</div>
</div></body></html>''')
    
    html = '\n'.join(h)
    for d in [REPORTS, VAULT]:
        (d/f'report_{today}.html').write_text(html)
    print(f'  ✅ Report: {VAULT}/report_{today}.html')

if __name__=='__main__':
    print(f'{"█"*60}\n  STOCK WATCH\n  {datetime.now()}\n{"█"*60}')
    run('technical_agent','Technical analysis')
    run('news_agent','News')
    print(f'  Report...',end='',flush=True); gen(); print('✅')

