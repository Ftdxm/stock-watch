# 📊 Stock Watch

*Your personal market dashboard, built by Hermes.*

---

### What is this?

An AI-powered stock monitoring system that:
- 📈 Runs technical analysis on 32+ US/HK/ETF stocks
- 🕯️ Detects 12 candlestick patterns (Doji, Engulfing, Three White Soldiers...)
- 📰 Scans financial news from 8 RSS feeds (Bloomberg, CNBC, Reuters, FT...)
- 🎨 Generates a beautiful interactive HTML dashboard with inline sparklines
- ⏰ Runs automatically at market close via Hermes cron

### Quick start

```bash
pip install yfinance plotly ta
python3 coordinator.py
```

Open `reports/report_YYYYMMDD.html` in your browser.

### Stack

| Part | Tool |
|------|------|
| Data | yfinance |
| Charts | Plotly + inline SVG sparklines |
| Indicators | RSI, MACD, Bollinger Bands, Volume |
| Patterns | Doji, Hammer, Engulfing, Three Soldiers, Harami... |
| News | RSS feeds |
| Automation | Hermes cron |

### Why?

Because checking 32 stocks manually every day is boring. Let the AI do it.

---

*Built with ❤️ by [Hermes Agent](https://hermes-agent.nousresearch.com)*
