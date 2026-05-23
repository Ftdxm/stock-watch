#!/usr/bin/env python3
"""Stock Watch — News Agent (persisted in vault)"""

import json
from datetime import datetime
from pathlib import Path
from xml.etree import ElementTree
from urllib.request import urlopen, Request

BASE = Path(__file__).parent
REPORTS = BASE / 'reports'
REPORTS.mkdir(exist_ok=True)

FEEDS = [
    ("Yahoo Finance","https://finance.yahoo.com/news/rssindex"),
    ("MarketWatch","https://feeds.marketwatch.com/marketwatch/topstories"),
    ("CNBC","https://search.cnbc.com/rs/search/combinedcms/view.xml?partnerId=wrss01&id=100003114"),
    ("Reuters","https://www.reutersagency.com/feed/?taxonomy=best-sectors&post_type=best&best-sectors=business-finance"),
    ("Bloomberg","https://feeds.bloomberg.com/markets/news.rss"),
    ("Seeking Alpha","https://seekingalpha.com/feed.xml"),
    ("BBC Business","https://feeds.bbci.co.uk/news/business/rss.xml"),
    ("FT","https://www.ft.com/?format=rss"),
]

def fetch(url, timeout=8):
    articles = []
    try:
        data = urlopen(Request(url,headers={'User-Agent':'HermesSW/1.0'}),timeout=timeout).read()
        root = ElementTree.fromstring(data)
        items = root.findall('.//item') + root.findall('.//{http://www.w3.org/2005/Atom}entry')
        for item in items:
            t = item.find('title'); title = t.text.strip() if t is not None and t.text else ''
            l = item.find('link')
            link = l.text.strip() if l is not None and l.text else (l.get('href','') if l is not None else '')
            s = item.find('source') or item.find('{http://www.w3.org/2005/Atom}source')
            src = s.text.strip() if s is not None and s.text else url.split('/')[2]
            if title: articles.append({'title':title,'link':link,'source':src})
    except: pass
    return articles

def main():
    with open(BASE/'config.json') as f: config = json.load(f)
    all_t = config.get('US',[])+config.get('HK',[])+config.get('ETF',[])
    all_articles = []; seen=set()
    for name,url in FEEDS:
        for a in fetch(url):
            k = a['title'][:60].lower()
            if k not in seen: seen.add(k); a['feed']=name; all_articles.append(a)
    print(f'News: {len(all_articles)} articles from {len(FEEDS)} feeds\n')
    ticker_news = {}
    for t in all_t:
        matches = [a for a in all_articles if t.upper() in (a['title']+' '+a.get('description','')).upper().split()]
        if matches: ticker_news[t] = matches[:3]
    output = {
        'timestamp':datetime.now().isoformat(),
        'general':[{'title':a['title'],'source':a.get('feed',a['source']),'link':a['link']} for a in all_articles[:15]],
        'ticker_news':{t:[{'title':a['title'],'source':a.get('feed',a['source']),'link':a['link']} for a in arts] for t,arts in ticker_news.items()}
    }
    today = datetime.now().strftime('%Y%m%d')
    (REPORTS/f'news_{today}.json').write_text(json.dumps(output, indent=2, default=str))
    VAULT = Path('/vault/StockWatch/reports')
    VAULT.mkdir(parents=True,exist_ok=True)
    (VAULT/f'news_{today}.json').write_text(json.dumps(output, indent=2, default=str))
    print(f'Top: {output["general"][0]["title"][:80] if output["general"] else "No news"}')
    for t,arts in ticker_news.items():
        print(f'  {t}: {arts[0]["title"][:70]}')
    return output

if __name__=='__main__': main()
