"""First-time guide and AI help chat for YieldLab."""
import requests
import streamlit as st

MODEL = "gemini-3.5-flash-lite"   # change here, or set GEMINI_MODEL in Secrets
LIMIT = 10                   # questions per visit, to protect the free quota

# Instructions the chatbot always receives
RULES = """You are the help assistant of YieldLab, a student crypto dashboard. Explain in short, simple
English. Never tell anyone what to buy, sell or hold, and never predict prices. Only answer about this
dashboard and crypto basics. Prices are historical, not live. You cannot see the user's screen or data.
Dashboard: top cards show five coins (Bitcoin, Ethereum, Tether, Solana, Binance Coin). Sidebar sets the
period and risk-free rate. Tabs: Overview (last day's movers, performance from 100); Coin detail (moving
averages, volatility and RSI dials, 'Why did it move?'); Compare (return, volatility, Sharpe, biggest fall,
volume, correlation, CSV download); Latest news and trends (headlines tagged by a word list); My risk
profile (five questions give a suitability score). The yield simulator is not built yet."""

TIPS = {
    "overview": "See which coins rose or fell on the last day, and compare them from a starting value of 100.",
    "detail": "Pick a coin to see its price trend, how much it swings (volatility) and its momentum (RSI).",
    "compare": "Compare return and risk side by side. Higher volatility means bigger price swings.",
    "news": "Read recent headlines. The tags come from a word list and can be wrong.",
    "risk": "Answer all five questions, then press the button to see your risk score.",
}


def tip(name):
    """Short explanation at the top of a tab, unless the user has hidden tips."""
    if st.session_state.get("show_tips", True):
        st.info("**What is this?** " + TIPS[name])


@st.dialog("Welcome to YieldLab")
def welcome():
    st.markdown("- The **cards** at the top show each coin's latest price in our data.\n"
                "- The **sidebar** changes the time period.\n"
                "- The **tabs** show charts, comparisons, news and your risk profile.\n"
                "- Stuck? Ask the **help assistant** in the sidebar.\n\n"
                "Prices are historical. This is not financial advice.")
    if st.button("Got it"):
        st.rerun()


def secret(name, default=None):
    """Read a value from Streamlit Secrets without crashing if there is none."""
    try:
        return st.secrets[name]
    except (KeyError, FileNotFoundError):
        return default


def ask_gemini(history, key):
    """Send the recent conversation to Gemini and return its answer."""
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{secret('GEMINI_MODEL', MODEL)}:generateContent"
    body = {"system_instruction": {"parts": [{"text": RULES}]},
            "contents": [{"role": r, "parts": [{"text": t}]} for r, t in history]}
    reply = requests.post(url, json=body, headers={"x-goog-api-key": key}, timeout=60)
    reply.raise_for_status()
    parts = reply.json()["candidates"][0]["content"]["parts"]
    text = "".join(p.get("text", "") for p in parts if not p.get("thought")).strip()
    if not text:
        raise ValueError("empty answer")
    return text


def guide_and_chat():
    """Show the welcome pop-up once per visit, plus the sidebar help."""
    if "welcomed" not in st.session_state:
        st.session_state.welcomed = True
        welcome()
    with st.sidebar:
        st.toggle("Show tips", value=True, key="show_tips")
        if st.button("Show welcome guide"):
            welcome()
        st.subheader("Help assistant")
        key = secret("GEMINI_API_KEY")
        if not key:
            st.caption("The assistant is not set up yet (no API key).")
            return
        st.caption("AI can make mistakes. Do not type personal or financial details.")
        history = st.session_state.setdefault("chat", [])
        with st.form("ask", clear_on_submit=True):
            question = st.text_input("Ask about this dashboard", max_chars=300)
            sent = st.form_submit_button("Ask")
        if sent and question.strip():
            if len(history) >= LIMIT * 2:
                st.warning("Question limit reached for this visit.")
            else:
                try:
                    turn = ("user", question.strip())
                    with st.spinner("Thinking..."):
                        answer = ask_gemini(history[-6:] + [turn], key)
                    history += [turn, ("model", answer)]
                except requests.HTTPError as e:  # Google refused the request
                    st.error(f"Gemini error {e.response.status_code}: {e.response.text[:200]}")
                except requests.RequestException:
                    st.error("Gemini took too long or could not be reached. Try again.")
                except (KeyError, IndexError, ValueError):
                    st.error("Gemini sent back an empty answer. Try rewording the question.")
        # Newest question and answer first
        for i in range(len(history) - 2, -1, -2):
            st.markdown(f"**You:** {history[i][1]}")
            st.markdown(history[i + 1][1])
