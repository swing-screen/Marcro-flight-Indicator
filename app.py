import streamlit as st
import pandas as pd
import numpy as np
import yfinance as yf
import streamlit.components.v1 as components
from datetime import datetime
import streamlit as st
import pandas as pd
import numpy as np
import yfinance as yf
import streamlit.components.v1 as components
from datetime import datetime

# PASTE CHECK_PASSWORD FUNCTION HERE
def check_password():
    def password_entered():
        correct_password = st.secrets.get("PASSWORD", "mysecretpassword123")
        if st.session_state["password"] == correct_password:
            st.session_state["password_correct"] = True
            del st.session_state["password"]
        else:
            st.session_state["password_correct"] = False

    if "password_correct" not in st.session_state:
        st.subheader("🔒 Locked Cockpit // Macro-Flight-Indicator")
        st.text_input("Enter Access Password", type="password", on_change=password_entered, key="password")
        return False
    elif not st.session_state["password_correct"]:
        st.subheader("🔒 Locked Cockpit // Macro-Flight-Indicator")
        st.text_input("Enter Access Password", type="password", on_change=password_entered, key="password")
        st.error("😕 Password incorrect")
        return False
    else:
        return True

# THEN YOUR CONFIG AND REST OF CODE STARTS HERE...
st.set_page_config(
    page_title="Flight Indicator // Macro-Micro Cockpit",
    page_icon="✈️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# =============================================================================
# 1. UNIFIED BATCH DATA WRAPPER (ALL 6 SCREENS SHARE THIS SNAPSHOT)
# =============================================================================
TICKER_MAP = {
    # Core US Pillars & Technicals
    "SPX": "^GSPC",
    "QQQ": "QQQ",
    "VIX": "^VIX",
    "US10Y": "^TNX",
    "DXY": "DX-Y.NYB",
    # Energy & Industrial Commodities
    "WTI": "CL=F",
    "BRENT": "BZ=F",
    "ULSD": "HO=F",
    "COPPER": "HG=F",
    "GOLD": "GC=F",
    # Americas & Europe Nations
    "EURUSD": "EURUSD=X",
    "GBPUSD": "GBPUSD=X",
    "USDCAD": "CAD=X",
    "USDMXN": "MXN=X",
    "STOXX50": "^STOXX50E",
    "FTSE": "^FTSE",
    "TSX": "^GSPTSE",
    "IPC_MX": "^MXX",
    # Asia-Pacific & BRICS Nations
    "USDJPY": "JPY=X",
    "USDCNY": "CNY=X",
    "USDINR": "INR=X",
    "USDBRL": "BRL=X",
    "USDVND": "VND=X",
    "NIKKEI": "^N225",
    "SHANGHAI": "000001.SS",
    "SENSEX": "^BSESN",
    "IBOV": "^BVSP",
}


def compute_rsi(series: pd.Series, period: int = 14) -> float:
    if len(series) < period + 1:
        return 50.0
    delta = series.diff()
    gain = delta.clip(lower=0).ewm(alpha=1 / period, adjust=False).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1 / period, adjust=False).mean()
    rs = gain / loss.replace(0, np.nan)
    rsi = 100 - (100 / (1 + rs))
    return round(float(rsi.iloc[-1]), 1) if not pd.isna(rsi.iloc[-1]) else 50.0


@st.cache_data(ttl=300, show_spinner="Pulling synchronized global market & FRED data...")
def fetch_all_macro_and_global_data() -> dict:
    symbols = list(TICKER_MAP.values())
    market_data = {}

    try:
        raw = yf.download(symbols, period="2y", interval="1d", group_by="ticker", progress=False, threads=True)
        for key, sym in TICKER_MAP.items():
            try:
                df = raw[sym].dropna(subset=["Close"]) if len(symbols) > 1 else raw.dropna(subset=["Close"])
                if df.empty:
                    market_data[key] = {"price": None, "chg_1d": 0.0, "chg_5d": 0.0, "rsi_d": 50.0, "ema20": None, "ema50": None}
                    continue
                close = df["Close"]
                curr = float(close.iloc[-1])
                prev_1d = float(close.iloc[-2]) if len(close) >= 2 else curr
                prev_5d = float(close.iloc[-6]) if len(close) >= 6 else curr
                ema20 = float(close.ewm(span=20, adjust=False).mean().iloc[-1])
                ema50 = float(close.ewm(span=50, adjust=False).mean().iloc[-1])
                market_data[key] = {
                    "price": round(curr, 4 if curr < 10 else 2),
                    "chg_1d": round(((curr - prev_1d) / prev_1d) * 100, 2) if prev_1d else 0.0,
                    "chg_5d": round(((curr - prev_5d) / prev_5d) * 100, 2) if prev_5d else 0.0,
                    "rsi_d": compute_rsi(close, 14),
                    "ema20": round(ema20, 2),
                    "ema50": round(ema50, 2),
                }
            except Exception:
                market_data[key] = {"price": None, "chg_1d": 0.0, "chg_5d": 0.0, "rsi_d": 50.0, "ema20": None, "ema50": None}
    except Exception:
        for key in TICKER_MAP:
            market_data[key] = {"price": None, "chg_1d": 0.0, "chg_5d": 0.0, "rsi_d": 50.0, "ema20": None, "ema50": None}

    fred_specs = {
        "CORE_PCE_YOY": ("PCEPILFE", "yoy"),
        "CORE_CPI_MOM": ("CPILFESL", "mom"),
        "PPI_YOY": ("PPIFIS", "yoy"),
        "UNEMP": ("UNRATE", "latest"),
        "JOLTS_M": ("JTSJOL", "thousands_to_m"),
    }
    fred_data = {}
    for k, (series_id, mode) in fred_specs.items():
        try:
            url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}"
            df = pd.read_csv(url).dropna()
            df.columns = ["DATE", "VAL"]
            df["VAL"] = pd.to_numeric(df["VAL"], errors="coerce")
            df = df.dropna()
            if mode == "yoy" and len(df) >= 13:
                val = ((df["VAL"].iloc[-1] - df["VAL"].iloc[-13]) / df["VAL"].iloc[-13]) * 100
            elif mode == "mom" and len(df) >= 2:
                val = ((df["VAL"].iloc[-1] - df["VAL"].iloc[-2]) / df["VAL"].iloc[-2]) * 100
            elif mode == "thousands_to_m":
                val = df["VAL"].iloc[-1] / 1000.0
            else:
                val = df["VAL"].iloc[-1]
            fred_data[k] = round(float(val), 2)
        except Exception:
            fred_data[k] = None

    return {
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S ET"),
        "market": market_data,
        "fred": fred_data,
    }


# =============================================================================
# 2. COCKPIT AUDIO & ALARM SYSTEM
# =============================================================================
def play_cockpit_tone(tone_type: str = "warning"):
    if tone_type == "warning":
        notes_js, dur = "[880, 620, 880, 620]", 0.14
    elif tone_type == "caution":
        notes_js, dur = "[740, 740]", 0.16
    else:
        notes_js, dur = "[587.33, 880]", 0.15

    components.html(
        f"""
        <script>
        (function() {{
            const AudioCtx = window.AudioContext || window.webkitAudioContext;
            if (!AudioCtx) return;
            const ctx = new AudioCtx();
            const notes = {notes_js};
            const dur = {dur};
            notes.forEach((freq, i) => {{
                const osc = ctx.createOscillator();
                const gain = ctx.createGain();
                osc.type = 'triangle';
                osc.frequency.setValueAtTime(freq, ctx.currentTime + i * (dur + 0.05));
                gain.gain.setValueAtTime(0.25, ctx.currentTime + i * (dur + 0.05));
                gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + i * (dur + 0.05) + dur);
                osc.connect(gain);
                gain.connect(ctx.destination);
                osc.start(ctx.currentTime + i * (dur + 0.05));
                osc.stop(ctx.currentTime + i * (dur + 0.05) + dur);
            }});
        }})();
        </script>
        """,
        height=0,
        width=0,
    )


def evaluate_alarms(g: dict, market: dict) -> list[dict]:
    s = st.session_state
    alarms = []

    if s.unemp >= 4.5:
        alarms.append({
            "id": "LABOR_STALL",
            "level": "warning",
            "color": "#2E7D32",
            "title": "MASTER WARNING // LABOR STALL (U-3 >= 4.5%)",
            "msg": f"Unemployment hit {s.unemp:.1f}%. FOMC Dovish Cut Pivot triggered — switch to LMR / BPVS.",
        })
    elif s.core_pce > 2.8 and s.unemp <= 4.1:
        alarms.append({
            "id": "HAWKISH_LOCK",
            "level": "warning",
            "color": "#D32F2F",
            "title": "MASTER WARNING // HAWKISH LOCK (Core PCE > 2.8% & U-3 <= 4.1%)",
            "msg": f"Core PCE {s.core_pce:.1f}% + U-3 {s.unemp:.1f}%. Rate hikes locked — favor BCVS on rallies.",
        })

    if g["bottleneck"] or abs(g["surprise_bbl"]) > 2.0:
        alarms.append({
            "id": "CRUDE_BOTTLENECK",
            "level": "caution",
            "color": "#F57C00",
            "title": "ENGINE CAUTION // CRUDE & REFINING SHOCK",
            "msg": f"Refinery Util {s.refinery_util:.1f}% | Net EIA Surprise {g['surprise_bbl']:+.2f} Mbbl. Upstream PPI pressure active.",
        })

    if s.us10y > 5.35 or s.dxy > 107.0:
        alarms.append({
            "id": "CREDIT_BREAKER",
            "level": "warning",
            "color": "#D32F2F",
            "title": "BANK ANGLE // CREDIT CIRCUIT BREAKER BREACHED",
            "msg": f"US 10Y at {s.us10y:.2f}% / DXY at {s.dxy:.1f}. Liquidity stress forcing FOMC pause.",
        })

    for sym in ["SPX", "QQQ", "WTI"]:
        rsi = market[sym]["rsi_d"]
        if g["master"] >= 71 and rsi > 60:
            alarms.append({
                "id": f"BCVS_{sym}",
                "level": "target",
                "color": "#D32F2F",
                "title": f"TARGET LOCK // {sym} BCVS TRIGGER (D-RSI {rsi})",
                "msg": f"{sym} D-RSI is {rsi} (>60) in HMR. Look for $5.00 Bear Call Vertical Spread entry.",
            })
        elif g["master"] >= 71 and 25 <= rsi <= 40:
            alarms.append({
                "id": f"OS_BPVS_{sym}",
                "level": "target",
                "color": "#2E7D32",
                "title": f"TARGET LOCK // {sym} OS-BPVS TRIGGER (D-RSI {rsi})",
                "msg": f"{sym} D-RSI is {rsi} (25-40 oversold) in HMR. Look for $5.00 Oversold Bull Put entry.",
            })

    return alarms


def run_cockpit_alarms(g: dict, market: dict):
    if "audio_armed" not in st.session_state:
        st.session_state.audio_armed = False
    if "prev_alarm_ids" not in st.session_state:
        st.session_state.prev_alarm_ids = set()

    c1, c2, c3 = st.columns([1.4, 1.2, 3.4])
    with c1:
        st.session_state.audio_armed = st.toggle("🔊 ARM COCKPIT AUDIO", value=st.session_state.audio_armed)
    with c2:
        if st.button("🔔 Test Tone", use_container_width=True):
            play_cockpit_tone("warning")
    with c3:
        st.caption("Audio chimes fire when Big Three flight instruments or D-RSI spread triggers trip.")

    active_alarms = evaluate_alarms(g, market)
    current_ids = {a["id"] for a in active_alarms}
    newly_triggered = [a for a in active_alarms if a["id"] not in st.session_state.prev_alarm_ids]

    if newly_triggered:
        for alarm in newly_triggered:
            st.toast(f"{alarm['title']}: {alarm['msg']}", icon="🚨", duration="infinite")
        if st.session_state.audio_armed:
            levels = [a["level"] for a in newly_triggered]
            top_level = "warning" if "warning" in levels else ("caution" if "caution" in levels else "target")
            play_cockpit_tone(top_level)

    st.session_state.prev_alarm_ids = current_ids

    if active_alarms:
        st.markdown(
            """
            <style>
            @keyframes cockpitPulse {
                0% { opacity: 1.0; transform: scale(1.0); }
                50% { opacity: 0.65; transform: scale(0.998); }
                100% { opacity: 1.0; transform: scale(1.0); }
            }
            .cockpit-alarm-box {
                animation: cockpitPulse 1.4s infinite;
                border-radius: 8px;
                padding: 10px 14px;
                margin-bottom: 8px;
                color: #FFFFFF;
                font-family: sans-serif;
            }
            </style>
            """,
            unsafe_allow_html=True,
        )
        for a in active_alarms:
            st.markdown(
                f"""
                <div class="cockpit-alarm-box" style="background-color:{a['color']}33; border:2px solid {a['color']};">
                    <div style="font-weight:900; font-size:13px; letter-spacing:0.6px;">🚨 {a['title']}</div>
                    <div style="font-size:12px; color:#F1F5F9; margin-top:2px;">{a['msg']}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )


# =============================================================================
# 3. BLENDER ENGINE & GAUGE RENDERERS
# =============================================================================
def classify_gauge(score: float, labels=("INCREASE", "NEUTRAL", "REDUCE")) -> tuple[str, str]:
    if score >= 71.0:
        return labels[0], "#D32F2F"
    elif score >= 40.0:
        return labels[1], "#F57C00"
    else:
        return labels[2], "#2E7D32"


def render_gauge_card(col, title: str, subtitle: str, score: float, detail: str, labels=("INCREASE", "NEUTRAL", "REDUCE")):
    state, color = classify_gauge(score, labels)
    with col:
        st.markdown(
            f"""
            <div style="border:2px solid {color}; border-radius:10px; padding:12px; background-color:#11141C; text-align:center; margin-bottom:10px;">
                <div style="font-size:12px; color:#A0A8B8; font-weight:700;">{title}</div>
                <div style="font-size:11px; color:#7F8899;">{subtitle}</div>
                <div style="font-size:24px; font-weight:900; color:#FFFFFF; margin:4px 0;">{score:.1f}</div>
                <div style="background-color:{color}; color:#FFFFFF; font-weight:800; font-size:12px; padding:4px 8px; border-radius:6px; letter-spacing:0.6px;">
                    ● {state}
                </div>
                <div style="font-size:11px; color:#CBD5E1; margin-top:8px; min-height:34px;">{detail}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )


def init_shared_state(data: dict):
    fred, mkt = data["fred"], data["market"]
    defaults = {
        "core_pce": fred["CORE_PCE_YOY"] or 3.30,
        "core_cpi_mom": fred["CORE_CPI_MOM"] or 0.30,
        "nfp_k": 165.0,
        "unemp": fred["UNEMP"] or 4.10,
        "jolts": fred["JOLTS_M"] or 7.70,
        "wti": mkt["WTI"]["price"] or 85.0,
        "ppi": fred["PPI_YOY"] or 6.50,
        "refinery_util": 97.5,
        "eia_c_est": 0.95,
        "eia_c_act": 0.95,
        "eia_d_est": 1.50,
        "eia_d_act": 1.50,
        "geopol_active": True,
        "spr_return": False,
        "us10y": mkt["US10Y"]["price"] or 5.00,
        "dxy": mkt["DXY"]["price"] or 104.73,
        "ism": 55.4,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


def calculate_all_gauges() -> dict:
    s = st.session_state
    s_inf = 50.0 + ((s.core_pce - 2.6) * 10.0 * 30.0) + (10.0 if s.core_cpi_mom >= 0.3 else (-10.0 if s.core_cpi_mom <= 0.1 else 0.0))
    s_inf = max(0.0, min(100.0, s_inf))

    s_lab = 50.0 + ((s.nfp_k - 100.0) / 25.0) * 10.0
    s_lab += 15.0 if s.unemp <= 4.1 else (-20.0 if s.unemp >= 4.5 else 0.0)
    s_lab += 10.0 if s.jolts > 7.5 else 0.0
    s_lab = max(0.0, min(100.0, s_lab))

    s_eng = 50.0 + (s.wti - 75.0) * 2.0 + (15.0 if s.ppi > 4.0 else (-15.0 if s.ppi < 2.0 else 0.0))
    surprise_bbl = (s.eia_c_est - s.eia_c_act) + (s.eia_d_est - s.eia_d_act)
    if surprise_bbl > 2.0:
        s_eng += 20.0
    elif surprise_bbl >= 0.5:
        s_eng += 10.0
    elif surprise_bbl <= -2.0:
        s_eng -= 20.0
    elif surprise_bbl <= -0.5:
        s_eng -= 10.0

    bottleneck = (s.refinery_util > 95.0) and (s.eia_d_act < -0.5)
    if bottleneck:
        s_eng = max(s_eng, 80.0)
    if s.geopol_active:
        s_eng += 10.0
    if s.spr_return:
        s_eng -= 10.0
    s_eng = max(0.0, min(100.0, s_eng))

    if s.us10y > 5.35 or s.dxy > 107.0:
        s_fin = 25.0
    elif 4.50 <= s.us10y <= 5.15 and 103.0 <= s.dxy <= 105.5:
        s_fin = 75.0
    elif s.us10y < 4.00 and s.dxy < 100.0:
        s_fin = 85.0
    else:
        s_fin = 50.0

    s_gro = max(0.0, min(100.0, 50.0 + (s.ism - 50.0) * 8.0))
    master = round(0.35 * s_inf + 0.30 * s_lab + 0.15 * s_eng + 0.12 * s_fin + 0.08 * s_gro, 1)

    return {
        "s_inf": s_inf, "s_lab": s_lab, "s_eng": s_eng, "s_fin": s_fin, "s_gro": s_gro,
        "master": master, "surprise_bbl": surprise_bbl, "bottleneck": bottleneck
    }


# =============================================================================
# 4. THE 6 DEDICATED SCREENS
# =============================================================================
def screen_1_master_command(g: dict):
    st.subheader("SCREEN 1 // MASTER BLENDER & FOMC COMMAND CLUSTER")
    c1, c2, c3, c4, c5 = st.columns(5)
    render_gauge_card(c1, "1. INFLATION", "35% Weight", g["s_inf"], f"Core PCE {st.session_state.core_pce:.1f}%")
    render_gauge_card(c2, "2. LABOR", "30% Weight", g["s_lab"], f"NFP {st.session_state.nfp_k:.0f}k | U-3 {st.session_state.unemp:.1f}%")
    render_gauge_card(c3, "3. CRUDE & EIA", "15% Weight", g["s_eng"], f"WTI ${st.session_state.wti:.1f} | Surp {g['surprise_bbl']:+.2f}M")
    render_gauge_card(c4, "4. FIN COND", "12% Weight", g["s_fin"], f"10Y {st.session_state.us10y:.2f}% | DXY {st.session_state.dxy:.1f}")
    render_gauge_card(c5, "5. GROWTH", "8% Weight", g["s_gro"], f"ISM PMI {st.session_state.ism:.1f}")

    master = g["master"]
    state, color = classify_gauge(master, ("INCREASE (+25/+50 BPS)", "NEUTRAL (0 BPS HOLD)", "REDUCE (-25 BPS CUT)"))
    if master >= 85:
        regime, spread, sizing = "LOCKED HMR (Hawkish Shock)", "BCVS on rallies (D-RSI > 60) | OS-BPVS only at D-RSI 25–32", "10–12 Lots ($5.00 Wide) | 50% GTC TP"
    elif master >= 71:
        regime, spread, sizing = "STANDARD HMR (Tightening Bias)", "BCVS (D-RSI > 60) | OS-BPVS (D-RSI 25–40)", "12–15 Lots ($5.00 Wide) | 50% GTC TP"
    elif master >= 40:
        regime, spread, sizing = "TRANSITIONAL (Hold Regime)", "Range Extremes: BCVS (D-RSI > 65) / BPVS (D-RSI < 40)", "10 Lots ($5.00 Wide) | 50% GTC TP"
    else:
        regime, spread, sizing = "LMR (Dovish Pivot)", "BPVS on pullbacks (D-RSI 35–45) | No BCVS", "12–15 Lots ($5.00 Wide) | 50% GTC TP"

    st.markdown(
        f"""
        <div style="border:3px solid {color}; border-radius:12px; padding:20px; background-color:#0D1017; margin-top:10px;">
            <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap;">
                <div>
                    <div style="font-size:13px; color:#A0A8B8; font-weight:700;">COMPOSITE RECIPE SCORE</div>
                    <div style="font-size:38px; font-weight:900; color:#FFFFFF;">{master:.1f} / 100 — <span style="color:{color};">{state}</span></div>
                </div>
                <div style="text-align:right;">
                    <div style="font-size:18px; font-weight:800; color:#FFFFFF;">{regime}</div>
                    <div style="font-size:14px; color:#CBD5E1;">Spread: <b>{spread}</b></div>
                    <div style="font-size:14px; color:#CBD5E1;">Execution: <b>{sizing}</b></div>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def screen_2_us_inflation_labor(g: dict):
    st.subheader("SCREEN 2 // US INFLATION & LABOR ENGINE (65% FOMC WEIGHT)")
    col_in, col_out = st.columns([1.2, 1.8])
    with col_in:
        st.session_state.core_pce = st.number_input("Core PCE YoY (%)", value=float(st.session_state.core_pce), step=0.1)
        st.session_state.core_cpi_mom = st.number_input("Core CPI MoM (%)", value=float(st.session_state.core_cpi_mom), step=0.05)
        st.session_state.nfp_k = st.number_input("Non-Farm Payrolls (k)", value=float(st.session_state.nfp_k), step=5.0)
        st.session_state.unemp = st.number_input("Unemployment U-3 (%)", value=float(st.session_state.unemp), step=0.1)
        st.session_state.jolts = st.number_input("JOLTS Openings (M)", value=float(st.session_state.jolts), step=0.1)
    with col_out:
        g1, g2 = st.columns(2)
        render_gauge_card(g1, "INFLATION CYLINDER", "35% Weight", g["s_inf"], "Anchor: 2.6% Core PCE | >2.8% = INCREASE")
        render_gauge_card(g2, "LABOR CYLINDER", "30% Weight", g["s_lab"], "Anchor: 100k NFP / 4.2% U-3 | >7.5M JOLTS = +10")
        st.info("**Cockpit Note:** When `U-3 <= 4.1%` and `Core PCE > 2.8%`, rate hikes remain locked. If `U-3 >= 4.5%`, Labor overrides Inflation and triggers immediate cuts.")


def screen_3_crude_inventory_engine(data: dict, g: dict):
    st.subheader("SCREEN 3 // CRUDE OIL, REFINING & PHYSICAL INVENTORY ENGINE (15% WEIGHT)")
    mkt = data["market"]
    c_in, c_gauges = st.columns([1.1, 2.2])
    with c_in:
        st.session_state.wti = st.number_input("WTI Crude Spot ($/bbl)", value=float(st.session_state.wti), step=0.5)
        st.session_state.ppi = st.number_input("Wholesale PPI YoY (%)", value=float(st.session_state.ppi), step=0.1)
        st.session_state.refinery_util = st.number_input("US Refinery Utilization (%)", value=float(st.session_state.refinery_util), step=0.5)
        st.session_state.eia_c_est = st.number_input("EIA Crude Forecast (Mbbl)", value=float(st.session_state.eia_c_est), step=0.1)
        st.session_state.eia_c_act = st.number_input("EIA Crude Actual (Mbbl)", value=float(st.session_state.eia_c_act), step=0.1)
        st.session_state.eia_d_est = st.number_input("EIA Distillate Forecast (Mbbl)", value=float(st.session_state.eia_d_est), step=0.1)
        st.session_state.eia_d_act = st.number_input("EIA Distillate Actual (Mbbl)", value=float(st.session_state.eia_d_act), step=0.1)
        st.session_state.geopol_active = st.checkbox("Hormuz / Weather Supply Disruption (+10 pts)", value=st.session_state.geopol_active)
        st.session_state.spr_return = st.checkbox("SPR Release / 2027 Return Flood (-10 pts)", value=st.session_state.spr_return)

    with c_gauges:
        sub1, sub2, sub3, sub4, sub5 = st.columns(5)
        s_spot = max(0.0, min(100.0, 50.0 + (st.session_state.wti - 75.0) * 2.5))
        s_eia = max(0.0, min(100.0, 50.0 + g["surprise_bbl"] * 12.0))
        s_ref = max(0.0, min(100.0, 50.0 + (st.session_state.refinery_util - 91.0) * 7.0))
        s_geo = 85.0 if st.session_state.geopol_active else 45.0
        s_spr = 25.0 if st.session_state.spr_return else 75.0

        render_gauge_card(sub1, "1. WTI SPOT", "Price Curve", s_spot, f"WTI ${st.session_state.wti:.2f}")
        render_gauge_card(sub2, "2. EIA SURPRISE", "Crude+Dist", s_eia, f"Surp: {g['surprise_bbl']:+.2f} Mbbl")
        render_gauge_card(sub3, "3. REFINING", "Crack/Util", s_ref, f"Util {st.session_state.refinery_util:.1f}%")
        render_gauge_card(sub4, "4. GEOPOL/WX", "Chokepoints", s_geo, "Hormuz Risk" if st.session_state.geopol_active else "Clear")
        render_gauge_card(sub5, "5. SPR BUFFER", "Policy Reserve", s_spr, "273.5M Low" if not st.session_state.spr_return else "Inflow")

        render_gauge_card(st.container(), "MASTER CRUDE & INVENTORY ENGINE OUTPUT", "Feeds 15% into FOMC Blender", g["s_eng"], "REFINERY BOTTLENECK ACTIVE" if g["bottleneck"] else "Normal Flow")


def score_nation(fx_chg_5d: float, eq_chg_5d: float, invert_fx: bool = False) -> float:
    fx_pressure = -fx_chg_5d if invert_fx else fx_chg_5d
    score = 50.0 + (fx_pressure * 12.0) + (eq_chg_5d * 4.0)
    return max(0.0, min(100.0, score))


def screen_4_americas_europe(data: dict, g: dict):
    st.subheader("SCREEN 4 // GLOBAL NATIONS: AMERICAS & EUROPE PULSE")
    m = data["market"]
    nations = [
        ("UNITED STATES (FED)", f"SPX {m['SPX']['price']} ({m['SPX']['chg_5d']:+.1f}% 5d)", g["master"], f"10Y {st.session_state.us10y:.2f}% | DXY {st.session_state.dxy:.1f}"),
        ("EUROZONE (ECB)", f"STOXX50 {m['STOXX50']['price']} ({m['STOXX50']['chg_5d']:+.1f}% 5d)", score_nation(m["EURUSD"]["chg_5d"], m["STOXX50"]["chg_5d"], invert_fx=True), f"EUR/USD {m['EURUSD']['price']}"),
        ("UNITED KINGDOM (BOE)", f"FTSE {m['FTSE']['price']} ({m['FTSE']['chg_5d']:+.1f}% 5d)", score_nation(m["GBPUSD"]["chg_5d"], m["FTSE"]["chg_5d"], invert_fx=True), f"GBP/USD {m['GBPUSD']['price']}"),
        ("CANADA (BOC)", f"TSX {m['TSX']['price']} ({m['TSX']['chg_5d']:+.1f}% 5d)", score_nation(m["USDCAD"]["chg_5d"], m["TSX"]["chg_5d"], invert_fx=False), f"USD/CAD {m['USDCAD']['price']}"),
        ("MEXICO (BANXICO)", f"IPC {m['IPC_MX']['price']} ({m['IPC_MX']['chg_5d']:+.1f}% 5d)", score_nation(m["USDMXN"]["chg_5d"], m["IPC_MX"]["chg_5d"], invert_fx=False), f"USD/MXN {m['USDMXN']['price']}"),
    ]
    cols = st.columns(5)
    for col, (name, sub, sc, det) in zip(cols, nations):
        render_gauge_card(col, name, sub, sc, det, labels=("TIGHTENING / HOT", "NEUTRAL / HOLD", "EASING / COOL"))


def screen_5_asia_brics(data: dict):
    st.subheader("SCREEN 5 // GLOBAL NATIONS: ASIA-PACIFIC, BRICS & INDUSTRIAL METALS")
    m = data["market"]
    nations = [
        ("CHINA (PBOC)", f"Shanghai {m['SHANGHAI']['price']} ({m['SHANGHAI']['chg_5d']:+.1f}% 5d)", score_nation(m["USDCNY"]["chg_5d"], m["SHANGHAI"]["chg_5d"], invert_fx=False), f"USD/CNY {m['USDCNY']['price']}"),
        ("JAPAN (BOJ)", f"Nikkei {m['NIKKEI']['price']} ({m['NIKKEI']['chg_5d']:+.1f}% 5d)", score_nation(m["USDJPY"]["chg_5d"], m["NIKKEI"]["chg_5d"], invert_fx=False), f"USD/JPY {m['USDJPY']['price']}"),
        ("INDIA (RBI)", f"Sensex {m['SENSEX']['price']} ({m['SENSEX']['chg_5d']:+.1f}% 5d)", score_nation(m["USDINR"]["chg_5d"], m["SENSEX"]["chg_5d"], invert_fx=False), f"USD/INR {m['USDINR']['price']}"),
        ("BRAZIL (BCB)", f"Ibovespa {m['IBOV']['price']} ({m['IBOV']['chg_5d']:+.1f}% 5d)", score_nation(m["USDBRL"]["chg_5d"], m["IBOV"]["chg_5d"], invert_fx=False), f"USD/BRL {m['USDBRL']['price']}"),
        ("VIETNAM / ASEAN", f"Copper ${m['COPPER']['price']} ({m['COPPER']['chg_5d']:+.1f}% 5d)", score_nation(m["USDVND"]["chg_5d"], m["COPPER"]["chg_5d"], invert_fx=False), f"USD/VND {m['USDVND']['price']}"),
    ]
    cols = st.columns(5)
    for col, (name, sub, sc, det) in zip(cols, nations):
        render_gauge_card(col, name, sub, sc, det, labels=("TIGHTENING / HOT", "NEUTRAL / HOLD", "EASING / COOL"))


def screen_6_liquidity_playbook_triggers(data: dict, g: dict):
    st.subheader("SCREEN 6 // LIQUIDITY PILLARS & LIVE $5.00 SPREAD TRIGGER SCANNER")
    m = data["market"]
    p1, p2, p3, p4 = st.columns(4)
    p1.metric("US 10Y Treasury", f"{m['US10Y']['price']}%", f"{m['US10Y']['chg_1d']:+.2f}% (1D)")
    p2.metric("US Dollar (DXY)", f"{m['DXY']['price']}", f"{m['DXY']['chg_1d']:+.2f}% (1D)")
    p3.metric("Volatility (VIX)", f"{m['VIX']['price']}", f"{m['VIX']['chg_1d']:+.2f}% (1D)")
    p4.metric("Gold (GC=F)", f"${m['GOLD']['price']}", f"{m['GOLD']['chg_1d']:+.2f}% (1D)")

    st.divider()
    st.markdown("### Live Vertical Spread Trigger Board (D-RSI 14 + EMAs)")
    rows = []
    for sym in ["SPX", "QQQ", "WTI"]:
        d = m[sym]
        rsi = d["rsi_d"]
        if g["master"] >= 71:
            if rsi > 60:
                signal = "🔴 FIRE BCVS (Bear Call Vertical — Overbought Rally)"
            elif 25 <= rsi <= 40:
                signal = "🟢 FIRE OS-BPVS (Oversold Bull Put Vertical)"
            else:
                signal = "⏳ WAIT (Neutral Zone)"
        else:
            if rsi < 40:
                signal = "🟢 FIRE BPVS (Pullback Support)"
            elif rsi > 65:
                signal = "🔴 FIRE BCVS (Range Top)"
            else:
                signal = "⏳ WAIT"
        rows.append({
            "Instrument": sym,
            "Last Price": d["price"],
            "14D RSI": rsi,
            "20-Day EMA": d["ema20"],
            "50-Day EMA": d["ema50"],
            "Playbook Action": signal,
        })
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)


# =============================================================================
# 5. MAIN ROUTER
# =============================================================================
def main():
    data = fetch_all_macro_and_global_data()
    init_shared_state(data)
    g = calculate_all_gauges()

    # Cockpit Alarms (Runs across all screens; chimes/banners fire on triggers)
    run_cockpit_alarms(g, data["market"])

    qp = st.query_params
    active_screen = int(qp.get("screen", 1))

    st.caption(f"Synchronized Cockpit Data Snapshot: **{data['timestamp']}** | Open `?screen=1` through `?screen=6` across your monitors.")
    nav_cols = st.columns(6)
    screen_names = [
        "1: Master Blender",
        "2: US Inf & Labor",
        "3: Crude & EIA",
        "4: Americas/EU",
        "5: Asia/BRICS",
        "6: Spread Triggers",
    ]
    for idx, (col, label) in enumerate(zip(nav_cols, screen_names), start=1):
        btn_type = "primary" if active_screen == idx else "secondary"
        if col.button(label, key=f"nav_{idx}", use_container_width=True, type=btn_type):
            st.query_params["screen"] = str(idx)
            st.rerun()

    st.divider()

    if active_screen == 1:
        screen_1_master_command(g)
    elif active_screen == 2:
        screen_2_us_inflation_labor(g)
    elif active_screen == 3:
        screen_3_crude_inventory_engine(data, g)
    elif active_screen == 4:
        screen_4_americas_europe(data, g)
    elif active_screen == 5:
        screen_5_asia_brics(data)
    elif active_screen == 6:
        screen_6_liquidity_playbook_triggers(data, g)


if __name__ == "__main__":
    if check_password():
        main()
