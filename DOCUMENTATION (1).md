# YieldLab: code documentation

## Run
1. Install Python 3.10 or newer.
2. In this folder: `pip install -r requirements.txt`
3. `streamlit run app.py`

## Files
| File | Purpose |
|---|---|
| app.py | The dashboard, with comments |
| requirements.txt | Python libraries needed |
| .streamlit/config.toml | Dark theme (hidden folder; keep it) |
| Crypto_5_Years_Historical_Data.xlsx | Team's price data |

## Parts of app.py
| Part | What it does |
|---|---|
| load_data | Reads one sheet per coin |
| rsi | 14-day RSI, simple average version |
| stats | Return, volatility, Sharpe ratio, biggest fall, volume |
| get_news | Google News RSS plus word-list tagging |
| show_news | Displays headlines |
| gauge | Dial charts |
| Page section | Sidebar, coin cards and four tabs |

## Formulas
- Daily return = today's close / yesterday's close - 1
- Volatility = standard deviation of daily returns x square root of 365
- Sharpe = (average daily return x 365 - risk-free rate) / volatility
- Biggest fall = lowest value of price / highest price so far - 1 (within the chosen period)

## Assumptions and limits
- Risk-free rate defaults to 4%. This is a placeholder: replace it with a sourced figure.
- Prices are historical, not live.
- News tags read headline words only, so they miss context and sarcasm.

## Not built yet
DeFi yield simulator, live prices, report generation, online deployment.

## AI use
Code and this document were written with Claude (Anthropic). Record the prompts for citation.

## Risk questionnaire ("My risk profile" tab)
- Score = sum of (rating / 5 x weight). Weights: risk tolerance 35, horizon 25, loss capacity 25, DeFi knowledge 15.
- Bands (assumption): below 40 Conservative, 40 to 69 Moderate, 70 and above Aggressive.
- Safety rules: horizon under 1 month gives no strategy. Beginner, low tolerance, loss under 5% or capital preservation limits the suggestion to yield optimisation.
- The answer ratings, bands and rules are assumptions to be tested by the team.

## Guide and help assistant (helper.py)
- Welcome pop-up once per visit, a tip on each tab (can be switched off) and a sidebar chat.
- Chat uses Google Gemini. Add GEMINI_API_KEY = "..." in Streamlit Secrets. Never put the key in GitHub.
- Limit: 10 questions per visit. Free-tier limits and data terms are set by Google and can change.
