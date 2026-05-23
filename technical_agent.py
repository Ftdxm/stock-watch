#!/usr/bin/env python3
"""Stock Watch — Technical Analysis Agent (persisted in vault)"""

import json, os, sys, warnings
warnings.filterwarnings('ignore')
from datetime import datetime
from pathlib import Path

import yfinance as yf
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots

BASE = Path(__file__).parent
REPORTS = BASE / 'reports'
REPORTS.mkdir(exist_ok=True)
VAULT_STOCK = Path('/vault/StockWatch/reports')
VAULT_STOCK.mkdir(parents=True, exist_ok=True)

def load_config():
    with open(BASE / 'config.json') as f:
        return json.load(f)

def calc_rsi(series, period=14):
    delta = series.diff()
    gain = delta.where(delta>0,0).rolling(period).mean()
    loss = (-delta.where(delta<0,0)).rolling(period).mean()
    rs = gain/loss
    rsi = 100 - 100/(1+rs)
    return rsi.iloc[-1] if not pd.isna(rsi.iloc[-1]) else 50.0

def calc_macd(df):
    e12 = df['Close'].ewm(span=12).mean()
    e26 = df['Close'].ewm(span=26).mean()
    m = e12 - e26
    s = m.ewm(span=9).mean()
    return {'macd':round(m.iloc[-1],2),'signal':round(s.iloc[-1],2),
            'histogram':round((m-s).iloc[-1],2),
            'status':'BULLISH' if m.iloc[-1]>s.iloc[-1] else 'BEARISH'}

def calc_ma(df):
    c = df['Close']
    return {
        'ma20': round(c.rolling(20).mean().iloc[-1],2),
        'ma50': round(c.rolling(50).mean().iloc[-1],2) if len(df)>=50 else None,
        'ma200': round(c.rolling(200).mean().iloc[-1],2) if len(df)>=200 else None,
    }

def detect_patterns(df):
    patterns = {}
    if len(df)<3: return patterns
    c = df.iloc[-1]; p = df.iloc[-2]; pp = df.iloc[-3] if len(df)>=3 else None
    body = abs(c['Close']-c['Open'])
    uw = c['High']-max(c['Close'],c['Open'])
    lw = min(c['Close'],c['Open'])-c['Low']
    tr = c['High']-c['Low']
    if tr==0: return patterns
    avg_body = df['Close'].sub(df['Open']).abs().rolling(14).mean().iloc[-1] or body
    small = body < (tr*0.15) or body < (avg_body*0.3)
    c_bull = c['Close']>c['Open']
    p_bull = p['Close']>p['Open']
    p_body = abs(p['Close']-p['Open'])

    # Doji
    if small and body<(tr*0.1): patterns['Doji']='neutral'
    if small and uw>body*3 and lw>body*3: patterns['Long-Legged Doji']='neutral'
    # Hammer
    if lw>=tr*0.6 and body<tr*0.3 and uw<body:
        if len(df)>=7 and df['Close'].iloc[-2]>df['Close'].iloc[-7]*1.03:
            patterns['Hanging Man']='bearish'
        else: patterns['Hammer']='bullish'
    # Shooting Star
    if uw>=tr*0.6 and body<tr*0.3 and lw<body: patterns['Shooting Star']='bearish'
    # Engulfing
    if p_body>0:
        if not p_bull and c_bull and c['Open']<p['Close'] and c['Close']>p['Open']:
            patterns['Bullish Engulfing']='bullish'
        if p_bull and not c_bull and c['Open']>p['Close'] and c['Close']<p['Open']:
            patterns['Bearish Engulfing']='bearish'
    # Three Soldiers/Crows
    if pp is not None:
        if (pp['Close']>pp['Open']) and p_bull and c_bull:
            if p['Close']>pp['Close'] and c['Close']>p['Close']:
                patterns['Three White Soldiers']='bullish'
        if not (pp['Close']>pp['Open']) and not p_bull and not c_bull:
            if p['Close']<pp['Close'] and c['Close']<p['Close']:
                patterns['Three Black Crows']='bearish'
    # Harami
    if body<p_body*0.5 and body<avg_body:
        if not p_bull and c_bull: patterns['Bullish Harami']='bullish'
        if p_bull and not c_bull: patterns['Bearish Harami']='bearish'
    # Spinning Top
    if small and uw>body and lw>body: patterns['Spinning Top']='neutral'
    return patterns

def analyze(ticker, period='3mo'):
    stock = yf.Ticker(ticker)
    df = stock.history(period=period)
    if df.empty or len(df)<2:
        return {'ticker':ticker,'error':'No data'}
    info = stock.info or {}
    price = df['Close'].iloc[-1]
    prev = df['Close'].iloc[-2]
    change = ((price-prev)/prev)*100
    rsi = calc_rsi(df['Close'])
    macd = calc_macd(df)
    ma = calc_ma(df)
    pats = detect_patterns(df)
    vol = df['Volume'].iloc[-1]
    avg_vol = df['Volume'].tail(20).mean()
    vol_ratio = vol/avg_vol if avg_vol>0 else 1
    bb_sma = df['Close'].rolling(20).mean().iloc[-1]
    bb_std = df['Close'].rolling(20).std().iloc[-1]
    bb_u = bb_sma+2*bb_std; bb_l = bb_sma-2*bb_std
    if len(df)>=5: trend_pct = (df['Close'].iloc[-1]/df['Close'].iloc[-5]-1)*100
    else: trend_pct = change
    if trend_pct>3: trend,emo='BULLISH','📈'
    elif trend_pct>1: trend,emo='UPTREND','↗️'
    elif trend_pct>-1: trend,emo='NEUTRAL','➡️'
    elif trend_pct>-3: trend,emo='DOWNTREND','↘️'
    else: trend,emo='BEARISH','📉'
    return {
        'ticker':ticker,'name':info.get('shortName',ticker),
        'price':round(price,2),'change_pct':round(change,2),
        'rsi':round(rsi,1),'macd':macd,'moving_avg':ma,
        'patterns':pats,'trend':trend,'trend_emoji':emo,
        'volume':int(vol),'volume_ratio':round(vol_ratio,2),
        'bb_width':round((bb_u-bb_l)/bb_sma*100,2),
        'pe':info.get('trailingPE'),'market_cap':info.get('marketCap'),
        'high_52w':info.get('fiftyTwoWeekHigh'),
        'low_52w':info.get('fiftyTwoWeekLow'),
        'close_prices':[round(x,2) for x in df['Close'].tail(60).tolist()],
    }

def gen_chart(df, ticker, pats, rsi, macd, path):
    fig = make_subplots(rows=4,cols=1,shared_xaxes=True,vertical_spacing=0.05,
        row_heights=[0.45,0.15,0.2,0.2])
    fig.add_trace(go.Candlestick(x=df.index,open=df['Open'],high=df['High'],
        low=df['Low'],close=df['Close'],name=ticker,
        increasing_line_color='#26a69a',decreasing_line_color='#ef5350'),row=1,col=1)
    for m,c in [(20,'#FFD700'),(50,'#FF9800'),(200,'#E040FB')]:
        ma = df['Close'].rolling(m).mean()
        if not ma.isna().all(): fig.add_trace(go.Scatter(x=df.index,y=ma,
            name=f'MA{m}',line=dict(color=c,width=1)),row=1,col=1)
    if pats:
        fig.add_annotation(x=df.index[-1],y=df['High'].iloc[-1],
            text='🔍 '+', '.join(pats.keys()),showarrow=True,arrowhead=1,
            font=dict(color='#FFD700',size=10),bgcolor='rgba(0,0,0,0.7)',yshift=15,
            row=1,col=1)
    fig.add_trace(go.Scatter(x=df.index,y=rsi,name='RSI',
        line=dict(color='#7C4DFF',width=2)),row=2,col=1)
    fig.add_hline(y=70,line_dash='dash',line_color='red',row=2,col=1)
    fig.add_hline(y=30,line_dash='dash',line_color='green',row=2,col=1)
    fig.update_yaxes(range=[0,100],row=2,col=1)
    e12 = df['Close'].ewm(span=12).mean(); e26 = df['Close'].ewm(span=26).mean()
    m = e12-e26; s = m.ewm(span=9).mean(); h = m-s
    fig.add_trace(go.Scatter(x=df.index,y=m,name='MACD',line=dict(color='#2196F3',width=2)),row=3,col=1)
    fig.add_trace(go.Scatter(x=df.index,y=s,name='Signal',line=dict(color='#FF9800',width=1)),row=3,col=1)
    fig.add_trace(go.Bar(x=df.index,y=h,name='Hist',marker_color=['#26a69a' if v>=0 else '#ef5350' for v in h]),row=3,col=1)
    vc = ['#26a69a' if df['Close'].iloc[i]>=df['Open'].iloc[i] else '#ef5350' for i in range(len(df))]
    fig.add_trace(go.Bar(x=df.index,y=df['Volume'],name='Vol',marker_color=vc),row=4,col=1)
    fig.update_layout(template='plotly_dark',height=1100,hovermode='x unified',
        xaxis_rangeslider_visible=False,title=f'{ticker} Candlestick Chart',
        margin=dict(l=60,r=30,t=60,b=30))
    fig.write_html(str(path))

def fmt(results, config):
    lines=[]; cats={'US':[],'HK':[],'ETF':[]}
    for r in results:
        for c in cats:
            if r['ticker'] in config.get(c,[]): cats[c].append(r)
    for cn,cr in cats.items():
        if not cr: continue
        lines.append(f'\n{"─"*55}\n  {cn} MARKETS\n{"─"*55}')
        for r in cr:
            pat = ', '.join(r['patterns'].keys()) if r['patterns'] else '—'
            pct = r['change_pct']; v = r['volume_ratio']
            vs = 'EXTREME' if v>2 else 'HIGH' if v>1.5 else 'NORMAL' if v>0.7 else 'LOW'
            lines.append(
                f'  {r["ticker"]:<7s} ${r["price"]:<8.2f}{r["trend_emoji"]} {pct:>+5.2f}% '
                f'RSI:{r["rsi"]:>5.1f} MACD:{r["macd"]["status"]:<8s} Vol:{vs:<7s}')
            if r['patterns']:
                sigs=[('🟢' if d=='bullish' else '🔴' if d=='bearish' else '⚪')+' '+p
                      for p,d in r['patterns'].items()]
                lines.append(f'          Candle: {", ".join(sigs)}')
            ma=r['moving_avg']
            lines.append(f'          MA20: ${ma["ma20"]:<8.2f}  BB Width: {r["bb_width"]:.1f}%')
            if r.get('pe'):
                mcap = r.get('market_cap','')
                if mcap and mcap!='N/A':
                    for u in ['','K','M','B','T']:
                        if abs(float(mcap))<1000: break
                        mcap=float(mcap)/1000
                    mcap=f'{float(mcap):.1f}{u}'
                lines.append(f'          P/E: {r["pe"]:<6.1f}  Market Cap: ${mcap}')
    lines.append(f'\n{"─"*55}\n  Report: {datetime.now().strftime("%Y-%m-%d %H:%M")}')
    return '\n'.join(lines)

def main():
    config = load_config()
    all_t = config.get('US',[])+config.get('HK',[])+config.get('ETF',[])
    print(f'Technical Analysis ({datetime.now().strftime("%H:%M")}) — {len(all_t)} tickers\n')
    results=[]
    for i,t in enumerate(all_t,1):
        print(f'  [{i}/{len(all_t)}] {t}... ',end='',flush=True)
        r = analyze(t)
        if 'error' in r: print(f'❌ {r["error"]}'); continue
        results.append(r)
        today = datetime.now().strftime('%Y%m%d')
        try:
            df = yf.Ticker(t).history(period='3mo')
            rsi_list = []
            for j in range(len(df)):
                chunk = df['Close'].iloc[:j+1]
                rsi_list.append(calc_rsi(chunk) if len(chunk)>=14 else None)
            gen_chart(df, t, r['patterns'], rsi_list, r['macd'], REPORTS/f'{t}_{today}.html')
            gen_chart(df, t, r['patterns'], rsi_list, r['macd'], VAULT_STOCK/f'{t}_{today}.html')
        except: pass
        print('✅')
    summary = fmt(results, config)
    today = datetime.now().strftime('%Y%m%d')
    for d in [REPORTS, VAULT_STOCK]:
        (d/f'summary_{today}.txt').write_text(summary)
        (d/f'data_{today}.json').write_text(json.dumps(results, indent=2, default=str))
    print(summary)

if __name__=='__main__': main()
