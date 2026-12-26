"""YieldLab: five-coin dashboard (Project 2, interface).  Run with: streamlit run app.py"""
import xml.etree.ElementTree as ET          # reads the RSS news feed
from email.utils import parsedate_to_datetime  # converts RSS dates
import re
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import requests
import streamlit as st
from helper import guide_and_chat, tip  # welcome guide, tab tips and AI chat

DATA_FILE = "Crypto_5_Years_Historical_Data.xlsx"
COINS = ["Bitcoin", "Ethereum", "Tether", "Solana", "Binance Coin"]
# Simple word lists for tagging headlines. Edit these to improve the tags.
GOOD = {"surge", "surges", "rally", "rallies", "gain", "gains", "soar", "soars", "jump", "jumps",
        "rise", "rises", "bullish", "approval", "approves", "adoption", "record", "rebound"}
BAD = {"crash", "crashes", "fall", "falls", "drop", "drops", "plunge", "plunges", "hack", "exploit",
       "bearish", "ban", "lawsuit", "fraud", "selloff", "slump", "slumps", "losses", "fear"}

st.set_page_config(page_title="YieldLab", layout="wide")


# ---------- Data ----------
@st.cache_data  # read the Excel file once, not on every click
def load_data():
    """Return {coin name: table of daily prices, oldest first}."""
    sheets = pd.read_excel(DATA_FILE, sheet_name=COINS)
    return {c: d.sort_values("Date").set_index("Date") for c, d in sheets.items()}


def rsi(close, days=14):
    """Relative Strength Index (simple average version): 0 to 100."""
    change = close.diff()
    up = change.clip(lower=0).rolling(days).mean()
    down = -change.clip(upper=0).rolling(days).mean()
    return 100 * up / (up + down)


def stats(d, risk_free):
    """Comparison measures for one coin over the chosen period."""
    close = d["Close"]
    ret = close.pct_change().dropna()            # daily returns
    vol = ret.std() * 365 ** 0.5                 # crypto trades 365 days a year
    mean = ret.mean() * 365                      # annualised average return
    return {
        "Return %": (close.iloc[-1] / close.iloc[0] - 1) * 100,
        "Volatility %": vol * 100,
        "Sharpe ratio": (mean - risk_free) / vol if vol else None,
        "Biggest fall %": (close / close.cummax() - 1).min() * 100,  # max drawdown
        "Avg daily volume ($bn)": d["Volume"].mean() / 1e9,
    }


# ---------- News ----------
@st.cache_data(ttl=600)  # keep headlines for 10 minutes
def get_news(query):
    """Fetch headlines from Google News RSS. Returns a list of dictionaries."""
    reply = requests.get("https://news.google.com/rss/search", timeout=10,
                         params={"q": query, "hl": "en-IN", "gl": "IN", "ceid": "IN:en"})
    reply.raise_for_status()
    items = []
    for item in ET.fromstring(reply.content).iter("item"):
        title = item.findtext("title", "")
        words = set(re.findall(r"[a-z]+", title.lower()))
        score = len(words & GOOD) - len(words & BAD)
        items.append({
            "title": title,
            "link": item.findtext("link", ""),
            "date": parsedate_to_datetime(item.findtext("pubDate")),
            "tag": "Positive" if score > 0 else "Negative" if score < 0 else "Neutral",
        })
    return sorted(items, key=lambda x: x["date"], reverse=True)


def show_news(items):
    """Print headlines with their date and tag."""
    colour = {"Positive": "green", "Negative": "red", "Neutral": "gray"}
    if not items:
        st.info("No headlines found.")
    for n in items:
        title = re.sub(r"([\\`*_\[\]$<>~])", r"\\\1", n["title"])  # stop symbols breaking layout
        st.markdown(f":{colour[n['tag']]}[**{n['tag']}**] · [{title}]({n['link']})  \n"
                    f"{n['date']:%d %b %Y, %H:%M} GMT")


def gauge(value, title, top):
    """Dial chart, like the volatility gauge in the benchmark."""
    fig = go.Figure(go.Indicator(mode="gauge+number", value=value, title={"text": title},
                                 gauge={"axis": {"range": [0, top]}, "bar": {"color": "#10b981"}}))
    return fig.update_layout(height=260, margin=dict(l=30, r=30, t=60, b=10))


# ---------- Page ----------
guide_and_chat()
data = load_data()
last_day = data["Bitcoin"].index.max()

st.title("YieldLab")
st.caption(f"Prices are historical, up to {last_day:%d %b %Y} (not live). News is fetched online. "
           "Educational use only, not financial advice.")

# Sidebar controls apply to every tab
period = st.sidebar.radio("Period", ["1M", "3M", "1Y", "5Y"], index=1)
risk_free = st.sidebar.number_input("Risk-free rate for Sharpe (% a year, assumption)", 0.0, 20.0, 4.0) / 100
start = last_day - pd.DateOffset(**{"1M": {"months": 1}, "3M": {"months": 3},
                                    "1Y": {"years": 1}, "5Y": {"years": 5}}[period])
view = {c: d[d.index >= start] for c, d in data.items()}

# Five coin cards: price, daily change, small trend line, day range
for col, coin in zip(st.columns(5), COINS):
    d = view[coin]
    now, before = d["Close"].iloc[-1], d["Close"].iloc[-2]
    dp = 4 if coin == "Tether" else 2  # Tether needs more decimal places
    with col.container(border=True):
        st.metric(coin, f"${now:,.{dp}f}", f"{(now / before - 1) * 100:+.2f}%")
        st.line_chart(d["Close"].tail(30) - d["Close"].tail(30).min(), height=80)  # shape only
        st.caption(f"Day range ${d['Low'].iloc[-1]:,.{dp}f} to ${d['High'].iloc[-1]:,.{dp}f}")

overview, detail, compare, news_tab, risk_tab = st.tabs(
    ["Overview", "Coin detail", "Compare", "Latest news and trends", "My risk profile"])

with overview:
    tip("overview")
    # Coloured bar per coin: who rose and who fell on the last day
    moves = pd.DataFrame({"Coin": COINS, "Change %": [
        (data[c]["Close"].iloc[-1] / data[c]["Close"].iloc[-2] - 1) * 100 for c in COINS]})
    st.subheader("Last day's movers")
    st.plotly_chart(px.bar(moves, x="Coin", y="Change %", color="Change %",
                           color_continuous_scale=["#ef4444", "#334155", "#10b981"],
                           color_continuous_midpoint=0))
    # All coins start at 100 so their performance can be compared fairly
    st.subheader(f"Performance over {period} (start = 100)")
    rebased = pd.DataFrame({c: view[c]["Close"] / view[c]["Close"].iloc[0] * 100 for c in COINS})
    st.plotly_chart(px.line(rebased, labels={"value": "Index", "variable": "Coin"}))

with detail:
    tip("detail")
    coin = st.selectbox("Coin", COINS)
    full, d = data[coin], view[coin]
    # Price with 20-day and 50-day averages (calculated on all history, then trimmed)
    lines = pd.DataFrame({"Price": full["Close"],
                          "20-day average": full["Close"].rolling(20).mean(),
                          "50-day average": full["Close"].rolling(50).mean()}).loc[d.index]
    st.plotly_chart(px.line(lines, labels={"value": "USD", "variable": ""}))

    left, right = st.columns(2)
    vol30 = full["Close"].pct_change().tail(30).std() * 365 ** 0.5 * 100
    left.plotly_chart(gauge(round(vol30, 1), "30-day volatility % (annualised)", max(120, vol30)))
    right.plotly_chart(gauge(round(rsi(full["Close"]).iloc[-1], 1), "RSI (14-day)", 100))

    st.subheader("Why did it move on the last day?")
    move = (full["Close"].iloc[-1] / full["Close"].iloc[-2] - 1) * 100
    btc = (data["Bitcoin"]["Close"].iloc[-1] / data["Bitcoin"]["Close"].iloc[-2] - 1) * 100
    vol_ratio = full["Volume"].iloc[-1] / full["Volume"].iloc[-21:-1].mean()
    st.write(f"- {coin} changed **{move:+.2f}%**.")
    st.write(f"- Trading volume was **{vol_ratio:.2f} times** its previous 20-day average.")
    if coin == "Tether":
        st.write(f"- Tether aims to stay at 1 US dollar. It was **{(full['Close'].iloc[-1] - 1) * 100:+.3f}%** away.")
    elif coin != "Bitcoin":
        st.write(f"- Bitcoin changed **{btc:+.2f}%** the same day.")
    if st.checkbox("Show news from around that date (possible drivers, not proof)"):
        try:
            q = (f"{coin} crypto after:{last_day - pd.Timedelta(days=2):%Y-%m-%d} "
                 f"before:{last_day + pd.Timedelta(days=2):%Y-%m-%d}")
            show_news(get_news(q)[:6])
        except (requests.RequestException, ET.ParseError):
            st.error("Could not load news. Check your internet connection and try again.")

with compare:
    tip("compare")
    table = pd.DataFrame({c: stats(view[c], risk_free) for c in COINS}).T
    st.dataframe(table.style.format("{:.2f}"))
    st.download_button("Download comparison (CSV)", table.to_csv(), "comparison.csv")
    st.subheader("How closely the coins move together")
    returns = pd.DataFrame({c: view[c]["Close"].pct_change() for c in COINS})
    st.plotly_chart(px.imshow(returns.corr(), text_auto=".2f", zmin=-1, zmax=1,
                              color_continuous_scale="RdBu_r"))
    st.caption("Correlation of daily returns: 1 means they move together, 0 means no clear link.")

with news_tab:
    tip("news")
    choice = st.selectbox("Show news for", ["All five"] + COINS)
    if st.button("Refresh news"):
        get_news.clear()
    try:
        feeds = {c: get_news(f"{c} crypto when:7d") for c in (COINS if choice == "All five" else [choice])}
        # Merge the feeds and drop repeated headlines
        items = sorted({n["title"]: n for f in feeds.values() for n in f}.values(),
                       key=lambda x: x["date"], reverse=True)
        for col, tag in zip(st.columns(3), ["Positive", "Neutral", "Negative"]):
            col.metric(f"{tag} headlines", sum(n["tag"] == tag for n in items))
        if choice == "All five":  # count headlines that name each coin in the title
            named = {c: sum(c.lower() in n["title"].lower() for n in items) for c in COINS}
            if max(named.values()):
                st.write(f"Named most in headlines: **{max(named, key=named.get)}**")
        st.caption("Tags come from a simple word list and can be wrong.")
        show_news(items[:30])
    except (requests.RequestException, ET.ParseError):
        st.error("Could not load news. Check your internet connection and press Refresh news.")

# ---------- Investor questionnaire (from the team's working notes) ----------
# Each answer has a rating from 0 to 5. These ratings are assumptions: change if needed.
QUESTIONS = {
    "risk": ("What is your risk tolerance?", {
        "Low: I want to limit potential losses": 1,
        "Moderate: I accept some volatility": 3,
        "High: I accept substantial risk": 5}),
    "knowledge": ("How familiar are you with DeFi?", {"Beginner": 1, "Intermediate": 3, "Advanced": 5}),
    "horizon": ("How long do you intend to invest?", {
        "Less than 1 month": 0, "1 to 6 months": 2, "6 to 12 months": 3, "More than 1 year": 5}),
    "loss": ("What loss could you financially absorb?", {
        "Less than 5%": 1, "5% to 10%": 2, "10% to 25%": 4, "More than 25%": 5}),
    "goal": ("What is your main investment objective?", {  # not scored: notes give it no weight
        "Preserving capital": 0, "Generating yield income": 0,
        "Seeking capital growth": 0, "Balancing return and risk": 0}),
}
# Investor suitability weights from the notes (total 100)
WEIGHTS = {"risk": 35, "horizon": 25, "loss": 25, "knowledge": 15}

with risk_tab:
    tip("risk")
    st.subheader("Investor risk profile")
    with st.form("profile"):
        answers = {key: st.radio(q, list(options), index=None) for key, (q, options) in QUESTIONS.items()}
        sent = st.form_submit_button("Show my risk score")
    if sent and None in answers.values():
        st.warning("Please answer all five questions.")
    elif sent:
        rating = {k: QUESTIONS[k][1][a] for k, a in answers.items()}
        score = sum(rating[k] / 5 * w for k, w in WEIGHTS.items())
        profile = "Conservative" if score < 40 else "Moderate" if score < 70 else "Aggressive"
        st.metric("Risk score (out of 100)", f"{score:.0f}", profile, delta_color="off")

        # Safety rules override the score
        cautious = (rating["knowledge"] == 1 or rating["risk"] == 1 or rating["loss"] == 1
                    or answers["goal"] == "Preserving capital")
        if rating["horizon"] == 0:
            st.warning("Your time period is under 1 month. Consider not committing money to a DeFi strategy yet.")
        elif cautious or profile == "Conservative":
            st.info("Strategy to study first: **automated yield optimisation** (moving funds between lending "
                    "markets). Avoid concentrated liquidity and delta-neutral farming for now.")
        elif profile == "Moderate":
            st.info("Strategies to study: **automated yield optimisation**, then **concentrated liquidity** "
                    "(main risk: impermanent loss).")
        else:
            st.info("Strategies to study: all three, including **delta-neutral yield farming** "
                    "(main risks: hedging cost, funding changes, liquidation).")
        st.caption("Educational guidance only, not financial advice. You can lose money in any DeFi strategy. "
                   "This score covers investor suitability only, not market or protocol risk.")
