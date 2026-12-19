import math
from datetime import date, datetime
import numpy as np
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components
import yfinance as yf
from macro_staples_page import render_macro_staples_page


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


st.set_page_config(
    page_title="Flight Indicator // Macro-Micro Cockpit",
    page_icon="✈️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# =============================================================================
# 1. UNIFIED BATCH DATA WRAPPER (ALL SCREENS & 8 REGIONS SHARE THIS SNAPSHOT)
# =============================================================================
TICKER_MAP = {
    # Core US Pillars & Technicals
    "SPX": "^GSPC",
    "QQQ": "QQQ",
    "IWM": "IWM",
    "VIX": "^VIX",
    "US10Y": "^TNX",
    "US2Y": "^IRX",
    "DXY": "DX-Y.NYB",
    "HYG": "HYG",
    "IEF": "IEF",
    # Energy, Metals & Ag Commodities
    "WTI": "CL=F",
    "BRENT": "BZ=F",
    "NATGAS": "NG=F",
    "ULSD": "HO=F",
    "COPPER": "HG=F",
    "GOLD": "GC=F",
    "SOYBEANS": "ZS=F",
    "CORN": "ZC=F",
    "WHEAT": "ZW=F",
    "COFFEE": "KC=F",
    # Americas & Europe
    "EURUSD": "EURUSD=X",
    "GBPUSD": "GBPUSD=X",
    "USDCAD": "CAD=X",
    "USDMXN": "MXN=X",
    "USDBRL": "BRL=X",
    "USDCLP": "CLP=X",
    "STOXX50": "^STOXX50E",
    "FTSE": "^FTSE",
    "TSX": "^GSPTSE",
    "IPC_MX": "^MXX",
    "EWW": "EWW",
    "EWZ": "EWZ",
    "ECH": "ECH",
    "EUFN": "EUFN",
    # Asia-Pacific, Middle East, Eurasia & Africa
    "USDJPY": "JPY=X",
    "USDCNY": "CNY=X",
    "USDINR": "INR=X",
    "USDVND": "VND=X",
    "USDRUB": "RUB=X",
    "USDZAR": "ZAR=X",
    "NIKKEI": "^N225",
    "SHANGHAI": "000001.SS",
    "FXI": "FXI",
    "EWJ": "EWJ",
    "SENSEX": "^BSESN",
    "IBOV": "^BVSP",
    "KSA": "KSA",
    "UAE": "UAE",
    "EMB": "EMB",
    "XLE": "XLE",
    "TUR": "TUR",
    "AFK": "AFK",
    "EZA": "EZA",
}

# =============================================================================
# 2. SCHEDULED CATALYST CALENDAR (HARD POLICY DATES + ENERGY/MACRO SPILLOVERS)
# =============================================================================
CATALYST_CALENDAR = {
    "UNITED STATES": {
        "dates": ["2027-01-27", "2027-03-17", "2027-04-28", "2027-06-09", "2027-07-28"],
        "event": "FOMC Rate Decision",
        "energy_impact": "USD liquidity, Treasury curve & WTI/Gold volatility",
        "window_days": 7,
    },
    "MEXICO": {
        "dates": ["2027-02-11", "2027-03-25", "2027-05-12", "2027-06-23"],
        "event": "Banxico Policy Decision",
        "energy_impact": "Peso carry, cross-border freight & USMCA industrial flows",
        "window_days": 7,
    },
    "SOUTH AMERICA": {
        "dates": ["2027-01-27", "2027-03-17", "2027-05-05", "2027-06-16"],
        "event": "BCB Copom / BCCh Rate Gate",
        "energy_impact": "Global Copper, Soybeans, Coffee & offshore Brent exports",
        "window_days": 7,
    },
    "ASIA (JP / CN)": {
        "dates": ["2027-01-20", "2027-01-22", "2027-03-18", "2027-04-28"],
        "event": "PBOC LPR / BoJ Policy & Outlook",
        "energy_impact": "Yen carry unwinds, Asian LNG/Crude imports & Copper demand",
        "window_days": 7,
    },
    "EUROPE (ECB / BOE)": {
        "dates": ["2027-02-04", "2027-03-18", "2027-04-29", "2027-06-10"],
        "event": "ECB & BoE Rate Decisions",
        "energy_impact": "European gas/power margins, EUR/DXY & Brent refining spreads",
        "window_days": 7,
    },
    "MIDDLE EAST": {
        "dates": ["2027-02-01", "2027-04-01", "2027-06-01"],
        "event": "OPEC+ JMMC Output Review Window",
        "energy_impact": "Brent/WTI supply quotas, Hormuz transit & Gulf fiscal breakevens",
        "window_days": 10,
    },
    "RUSSIA / EURASIA": {
        "dates": ["2027-02-12", "2027-03-19", "2027-04-23"],
        "event": "CBR Rate & Sanctions Export Review",
        "energy_impact": "Urals/Brent discount, NatGas flows & Black Sea Wheat supply",
        "window_days": 10,
    },
    "AFRICA": {
        "dates": ["2027-01-28", "2027-03-18", "2027-05-27"],
        "event": "SARB MPC Rate Decision",
        "energy_impact": "Critical minerals (Copper/Gold), Rand beta & frontier fuel imports",
        "window_days": 7,
    },
}


def get_next_catalyst(region_name: str) -> dict:
    spec = CATALYST_CALENDAR[region_name]
    today = date.today()
    upcoming = []
    for d_str in spec["dates"]:
        dt = datetime.strptime(d_str, "%Y-%m-%d").date()
        if dt >= today:
            upcoming.append((dt, (dt - today).days))
    if upcoming:
        next_dt, days_out = min(upcoming, key=lambda x: x[1])
        return {
            "date_str": next_dt.strftime("%b %d, %Y"),
            "days_out": days_out,
            "in_window": days_out <= spec["window_days"],
            "event": spec["event"],
            "energy_impact": spec["energy_impact"],
        }
    return {
        "date_str": "Rolling Window",
        "days_out": 99,
        "in_window": False,
        "event": spec["event"],
        "energy_impact": spec["energy_impact"],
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
# 3. 8-REGION 4-DIAL ENGINE & CAPITAL FLOW COMPASS
# =============================================================================
def _clamp(val: float) -> float:
    return round(max(0.0, min(100.0, val)), 1)


def _dial_from_chg(chg_5d: float, mult: float = 10.0, invert: bool = False) -> float:
    delta = -chg_5d if invert else chg_5d
    return _clamp(50.0 + delta * mult)


def compute_8_regional_engines(market: dict, g: dict) -> list[dict]:
    """
    Each region computes 4 standardized 0-100 stress/heat dials:
      1. FX Valve (Currency Stress)
      2. Equity Pulse (Local Equity Stress/Momentum)
      3. Rate / Credit (Sovereign / Yield Pressure)
      4. Energy / Resource (Commodity Spillover)
    Score >= 71 = REDLINE / PIVOT PRESSURE | 40-70 = NEUTRAL | < 40 = COOL / EASING
    """
    m = market
    specs = [
        {
            "region": "UNITED STATES",
            "hemisphere": "WEST",
            "dials": [
                ("FX Valve (DXY)", _dial_from_chg(m["DXY"]["chg_5d"], 14.0), f"DXY {m['DXY']['price']} ({m['DXY']['chg_5d']:+.1f}%)"),
                ("Equities (SPX/IWM)", _dial_from_chg((m["SPX"]["chg_5d"] + m["IWM"]["chg_5d"]) / 2, 8.0), f"SPX {m['SPX']['chg_5d']:+.1f}% | IWM {m['IWM']['chg_5d']:+.1f}%"),
                ("Rates/Credit (10Y)", _dial_from_chg(m["US10Y"]["chg_5d"], 6.0), f"10Y {m['US10Y']['price']}% | HYG {m['HYG']['chg_5d']:+.1f}%"),
                ("Energy/WTI", _clamp(g["s_eng"]), f"WTI ${m['WTI']['price']} ({m['WTI']['chg_5d']:+.1f}%)"),
            ],
            "flow_5d": (m["SPX"]["chg_5d"] + m["IWM"]["chg_5d"]) / 2 - m["DXY"]["chg_5d"],
        },
        {
            "region": "MEXICO",
            "hemisphere": "WEST",
            "dials": [
                ("FX Valve (USD/MXN)", _dial_from_chg(m["USDMXN"]["chg_5d"], 12.0), f"MXN {m['USDMXN']['price']} ({m['USDMXN']['chg_5d']:+.1f}%)"),
                ("Equities (IPC/EWW)", _dial_from_chg((m["IPC_MX"]["chg_5d"] + m["EWW"]["chg_5d"]) / 2, 8.0), f"IPC {m['IPC_MX']['chg_5d']:+.1f}% | EWW {m['EWW']['chg_5d']:+.1f}%"),
                ("Rate/EM Credit", _dial_from_chg(m["EMB"]["chg_5d"], 12.0, invert=True), f"EMB {m['EMB']['price']} ({m['EMB']['chg_5d']:+.1f}%)"),
                ("Nearshore/WTI", _dial_from_chg((m["WTI"]["chg_5d"] + m["CORN"]["chg_5d"]) / 2, 7.0), f"WTI {m['WTI']['chg_5d']:+.1f}% | Corn {m['CORN']['chg_5d']:+.1f}%"),
            ],
            "flow_5d": m["EWW"]["chg_5d"] - m["USDMXN"]["chg_5d"],
        },
        {
            "region": "SOUTH AMERICA",
            "hemisphere": "WEST",
            "dials": [
                ("FX Valve (BRL/CLP)", _dial_from_chg((m["USDBRL"]["chg_5d"] + m["USDCLP"]["chg_5d"]) / 2, 11.0), f"BRL {m['USDBRL']['price']} | CLP {m['USDCLP']['price']}"),
                ("Equities (EWZ/ECH)", _dial_from_chg((m["EWZ"]["chg_5d"] + m["ECH"]["chg_5d"]) / 2, 8.0), f"EWZ {m['EWZ']['chg_5d']:+.1f}% | ECH {m['ECH']['chg_5d']:+.1f}%"),
                ("LatAm Credit (EMB)", _dial_from_chg(m["EMB"]["chg_5d"], 12.0, invert=True), f"EMB {m['EMB']['chg_5d']:+.1f}% | IBOV {m['IBOV']['chg_5d']:+.1f}%"),
                ("Metals/Ags Export", _dial_from_chg((m["COPPER"]["chg_5d"] + m["SOYBEANS"]["chg_5d"] + m["COFFEE"]["chg_5d"]) / 3, 8.0), f"HG {m['COPPER']['chg_5d']:+.1f}% | ZS {m['SOYBEANS']['chg_5d']:+.1f}%"),
            ],
            "flow_5d": (m["EWZ"]["chg_5d"] + m["COPPER"]["chg_5d"]) / 2 - m["USDBRL"]["chg_5d"],
        },
        {
            "region": "ASIA (JP / CN)",
            "hemisphere": "EAST",
            "dials": [
                ("FX Valve (JPY/CNY)", _dial_from_chg((m["USDJPY"]["chg_5d"] + m["USDCNY"]["chg_5d"]) / 2, 14.0), f"JPY {m['USDJPY']['price']} | CNY {m['USDCNY']['price']}"),
                ("Equities (N225/FXI)", _dial_from_chg((m["NIKKEI"]["chg_5d"] + m["FXI"]["chg_5d"]) / 2, 8.0), f"N225 {m['NIKKEI']['chg_5d']:+.1f}% | FXI {m['FXI']['chg_5d']:+.1f}%"),
                ("BoJ/Rates (EWJ)", _dial_from_chg(m["EWJ"]["chg_5d"], 9.0, invert=True), f"EWJ {m['EWJ']['chg_5d']:+.1f}% | VND {m['USDVND']['chg_5d']:+.1f}%"),
                ("Industrial Copper", _dial_from_chg(m["COPPER"]["chg_5d"], 9.0), f"Copper ${m['COPPER']['price']} ({m['COPPER']['chg_5d']:+.1f}%)"),
            ],
            "flow_5d": (m["NIKKEI"]["chg_5d"] + m["FXI"]["chg_5d"]) / 2 - m["USDJPY"]["chg_5d"],
        },
        {
            "region": "EUROPE (ECB / BOE)",
            "hemisphere": "EAST",
            "dials": [
                ("FX Valve (EUR/GBP)", _dial_from_chg((m["EURUSD"]["chg_5d"] + m["GBPUSD"]["chg_5d"]) / 2, 14.0, invert=True), f"EUR {m['EURUSD']['price']} | GBP {m['GBPUSD']['price']}"),
                ("Equities (STOXX/FTSE)", _dial_from_chg((m["STOXX50"]["chg_5d"] + m["FTSE"]["chg_5d"]) / 2, 8.0), f"SX5E {m['STOXX50']['chg_5d']:+.1f}% | FTSE {m['FTSE']['chg_5d']:+.1f}%"),
                ("EU Banks (EUFN)", _dial_from_chg(m["EUFN"]["chg_5d"], 9.0), f"EUFN {m['EUFN']['price']} ({m['EUFN']['chg_5d']:+.1f}%)"),
                ("Brent/ULSD Stress", _dial_from_chg((m["BRENT"]["chg_5d"] + m["ULSD"]["chg_5d"]) / 2, 7.0), f"Brent ${m['BRENT']['price']} | ULSD {m['ULSD']['chg_5d']:+.1f}%"),
            ],
            "flow_5d": (m["STOXX50"]["chg_5d"] + m["EURUSD"]["chg_5d"]) / 2,
        },
        {
            "region": "MIDDLE EAST",
            "hemisphere": "EAST",
            "dials": [
                ("Gulf Equities (KSA)", _dial_from_chg(m["KSA"]["chg_5d"], 10.0), f"KSA {m['KSA']['price']} ({m['KSA']['chg_5d']:+.1f}%)"),
                ("UAE / Hub Flow", _dial_from_chg(m["UAE"]["chg_5d"], 10.0), f"UAE {m['UAE']['price']} ({m['UAE']['chg_5d']:+.1f}%)"),
                ("Sovereign Debt (EMB)", _dial_from_chg(m["EMB"]["chg_5d"], 12.0, invert=True), f"EMB {m['EMB']['price']} ({m['EMB']['chg_5d']:+.1f}%)"),
                ("Brent & LNG Pulse", _dial_from_chg((m["BRENT"]["chg_5d"] + m["NATGAS"]["chg_5d"]) / 2, 6.0), f"Brent ${m['BRENT']['price']} | NG {m['NATGAS']['chg_5d']:+.1f}%"),
            ],
            "flow_5d": (m["KSA"]["chg_5d"] + m["UAE"]["chg_5d"] + m["BRENT"]["chg_5d"]) / 3,
        },
        {
            "region": "RUSSIA / EURASIA",
            "hemisphere": "EAST",
            "dials": [
                ("FX Valve (USD/RUB)", _dial_from_chg(m["USDRUB"]["chg_5d"], 8.0), f"RUB {m['USDRUB']['price']} ({m['USDRUB']['chg_5d']:+.1f}%)"),
                ("Eurasia Spill (TUR)", _dial_from_chg(m["TUR"]["chg_5d"], 8.0), f"TUR {m['TUR']['price']} ({m['TUR']['chg_5d']:+.1f}%)"),
                ("Energy Supply (XLE)", _dial_from_chg(m["XLE"]["chg_5d"], 8.0), f"XLE {m['XLE']['price']} ({m['XLE']['chg_5d']:+.1f}%)"),
                ("Brent/Gas/Wheat", _dial_from_chg((m["BRENT"]["chg_5d"] + m["NATGAS"]["chg_5d"] + m["WHEAT"]["chg_5d"]) / 3, 7.0), f"NG {m['NATGAS']['chg_5d']:+.1f}% | ZW {m['WHEAT']['chg_5d']:+.1f}%"),
            ],
            "flow_5d": (m["XLE"]["chg_5d"] + m["WHEAT"]["chg_5d"]) / 2 - m["USDRUB"]["chg_5d"] * 0.5,
        },
        {
            "region": "AFRICA",
            "hemisphere": "EAST",
            "dials": [
                ("FX Valve (USD/ZAR)", _dial_from_chg(m["USDZAR"]["chg_5d"], 11.0), f"ZAR {m['USDZAR']['price']} ({m['USDZAR']['chg_5d']:+.1f}%)"),
                ("Equities (AFK/EZA)", _dial_from_chg((m["AFK"]["chg_5d"] + m["EZA"]["chg_5d"]) / 2, 8.0), f"AFK {m['AFK']['chg_5d']:+.1f}% | EZA {m['EZA']['chg_5d']:+.1f}%"),
                ("Frontier Credit (EMB)", _dial_from_chg(m["EMB"]["chg_5d"], 12.0, invert=True), f"EMB {m['EMB']['price']} ({m['EMB']['chg_5d']:+.1f}%)"),
                ("Gold & Copper Belt", _dial_from_chg((m["GOLD"]["chg_5d"] + m["COPPER"]["chg_5d"]) / 2, 9.0), f"GC {m['GOLD']['chg_5d']:+.1f}% | HG {m['COPPER']['chg_5d']:+.1f}%"),
            ],
            "flow_5d": (m["AFK"]["chg_5d"] + m["GOLD"]["chg_5d"]) / 2 - m["USDZAR"]["chg_5d"],
        },
    ]

    results = []
    for sp in specs:
        scores = [d[1] for d in sp["dials"]]
        redlines = sum(1 for sc in scores if sc >= 71.0)
        avg_score = round(float(np.mean(scores)), 1)
        cat = get_next_catalyst(sp["region"])
        pivot_alert = (redlines >= 3) and cat["in_window"]
        results.append({
            "region": sp["region"],
            "hemisphere": sp["hemisphere"],
            "dials": sp["dials"],
            "score": avg_score,
            "redlines": redlines,
            "flow_5d": round(float(sp["flow_5d"]), 2),
            "catalyst": cat,
            "pivot_alert": pivot_alert,
        })
    return results


def compute_capital_flow_compass(regions: list[dict], market: dict) -> dict:
    """
    Computes a 0-360° Capital Flow Vector:
      - North (0°): Risk-On / Equity & Commodity Expansion ("Up")
      - South (180°): Defensive / USD & Safety Drain ("Down")
      - East (90°): Capital rotating into Asia/Europe/ME/Eurasia/Africa ("Right")
      - West (270°): Capital rotating into US/Mexico/South America ("Left")
    """
    west_flows = [r["flow_5d"] for r in regions if r["hemisphere"] == "WEST"]
    east_flows = [r["flow_5d"] for r in regions if r["hemisphere"] == "EAST"]

    # Horizontal X (+ = East, - = West)
    x_vec = float(np.mean(east_flows) - np.mean(west_flows))

    # Vertical Y (+ = North / Risk-On, - = South / Defensive USD/Gold/VIX)
    risk_on_pulse = (market["SPX"]["chg_5d"] + market["COPPER"]["chg_5d"] + market["WTI"]["chg_5d"]) / 3.0
    defensive_pulse = (market["DXY"]["chg_5d"] + market["GOLD"]["chg_5d"] + market["VIX"]["chg_5d"] * 0.25) / 3.0
    y_vec = float(risk_on_pulse - defensive_pulse)

    # Navigation bearing: 0° = North (+Y), 90° = East (+X), 180° = South (-Y), 270° = West (-X)
    angle_deg = (math.degrees(math.atan2(x_vec, y_vec)) + 360.0) % 360.0
    magnitude = min(100.0, round(math.hypot(x_vec, y_vec) * 22.0, 1))

    dirs = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
    idx = int((angle_deg + 22.5) // 45) % 8
    heading = dirs[idx]

    descriptions = {
        "N": "Broad Global Risk-On Expansion (Equities & Cyclicals Leading)",
        "NE": "Capital Rotating East into Asia/Europe/ME/Africa Risk & Minerals",
        "E": "Horizontal Rotation East — USD Softening, Non-US Markets Outperforming",
        "SE": "Eastern Supply/Policy Shock — Defensive Tilt Driven by Asia/EU/ME",
        "S": "Broad Risk-Off / Defensive Drain into USD, Bonds & Cash (HMR/LMR Caution)",
        "SW": "Flight to Safety into US Dollar & North American Shelter",
        "W": "Horizontal Rotation West — Capital Returning to US, Mexico & South America",
        "NW": "Risk-On Led by US Growth, Mexican Nearshoring & South American Resources",
    }

    sorted_regions = sorted(regions, key=lambda r: r["flow_5d"], reverse=True)
    return {
        "angle": round(angle_deg, 1),
        "heading": heading,
        "strength": magnitude,
        "summary": descriptions[heading],
        "leader": sorted_regions[0]["region"],
        "laggard": sorted_regions[-1]["region"],
    }


def render_compass_svg(angle: float, heading: str, strength: float) -> str:
    return f"""
    <div style="border:2px solid #3B82F6; border-radius:12px; padding:14px; background-color:#0D1017; text-align:center;">
        <div style="font-size:12px; color:#93C5FD; font-weight:800; letter-spacing:0.8px;">🧭 CAPITAL FLOW COMPASS</div>
        <svg width="170" height="170" viewBox="0 0 180 180" style="margin:6px auto; display:block;">
            <circle cx="90" cy="90" r="76" fill="#111827" stroke="#334155" stroke-width="2"/>
            <circle cx="90" cy="90" r="52" fill="none" stroke="#1E293B" stroke-width="1" stroke-dasharray="3,3"/>
            <line x1="90" y1="16" x2="90" y2="164" stroke="#1E293B" stroke-width="1"/>
            <line x1="16" y1="90" x2="164" y2="90" stroke="#1E293B" stroke-width="1"/>
            <text x="90" y="28" fill="#22C55E" font-size="11" font-weight="900" text-anchor="middle">N (RISK-ON)</text>
            <text x="90" y="160" fill="#EF4444" font-size="11" font-weight="900" text-anchor="middle">S (DEFENSE)</text>
            <text x="155" y="94" fill="#38BDF8" font-size="11" font-weight="900" text-anchor="middle">E</text>
            <text x="25" y="94" fill="#F59E0B" font-size="11" font-weight="900" text-anchor="middle">W</text>
            <g transform="rotate({angle} 90 90)">
                <polygon points="90,26 83,90 97,90" fill="#EF4444"/>
                <polygon points="90,154 83,90 97,90" fill="#64748B"/>
                <circle cx="90" cy="90" r="6" fill="#F8FAFC"/>
            </g>
        </svg>
        <div style="font-size:22px; font-weight:900; color:#FFFFFF;">{heading} · {angle:.0f}°</div>
        <div style="font-size:12px; color:#94A3B8;">Flow Momentum Strength: <b>{strength:.0f}%</b></div>
    </div>
    """


# =============================================================================
# 4. COCKPIT AUDIO & ALARM SYSTEM (UPGRADED WITH REGIONAL PIVOT CONFLUENCE)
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


def evaluate_alarms(g: dict, market: dict, regions: list[dict]) -> list[dict]:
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

    # Regional 4-Dial Redline + Catalyst Gate Alarms
    for r in regions:
        if r["pivot_alert"]:
            cat = r["catalyst"]
            alarms.append({
                "id": f"REGION_PIVOT_{r['region']}",
                "level": "warning",
                "color": "#D32F2F",
                "title": f"REGIONAL PIVOT GATE // {r['region']} ({r['redlines']}/4 DIALS REDLINE)",
                "msg": f"{cat['event']} on {cat['date_str']} (T-{cat['days_out']}D). Watch spillover: {cat['energy_impact']}.",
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


def run_cockpit_alarms(g: dict, market: dict, regions: list[dict]):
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
        st.caption("Audio chimes fire when Master instruments, 8-Region Catalyst Gates, or D-RSI spread triggers trip.")

    active_alarms = evaluate_alarms(g, market, regions)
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
# 5. BLENDER ENGINE & GAUGE RENDERERS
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
        "s_inf": s_inf,
        "s_lab": s_lab,
        "s_eng": s_eng,
        "s_fin": s_fin,
        "s_gro": s_gro,
        "master": master,
        "surprise_bbl": surprise_bbl,
        "bottleneck": bottleneck,
    }


# =============================================================================
# 6. THE DEDICATED COCKPIT SCREENS (INCLUDING 8-REGION BAY & FLOW COMPASS)
# =============================================================================
def screen_1_master_command(g: dict, compass: dict):
    st.subheader("SCREEN 1 // MASTER BLENDER, CAPITAL FLOW COMPASS & FOMC COMMAND CLUSTER")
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

    left_banner, right_compass = st.columns([2.2, 1.0])
    with left_banner:
        st.markdown(
            f"""
            <div style="border:3px solid {color}; border-radius:12px; padding:20px; background-color:#0D1017; margin-top:4px;">
                <div style="font-size:13px; color:#A0A8B8; font-weight:700;">COMPOSITE RECIPE SCORE</div>
                <div style="font-size:38px; font-weight:900; color:#FFFFFF;">{master:.1f} / 100 — <span style="color:{color};">{state}</span></div>
                <div style="margin-top:12px; padding-top:12px; border-top:1px solid #1E293B;">
                    <div style="font-size:18px; font-weight:800; color:#FFFFFF;">{regime}</div>
                    <div style="font-size:14px; color:#CBD5E1; margin-top:4px;">Spread: <b>{spread}</b></div>
                    <div style="font-size:14px; color:#CBD5E1;">Execution: <b>{sizing}</b></div>
                </div>
                <div style="margin-top:14px; padding:10px 12px; border-radius:8px; background-color:#111827; border-left:4px solid #3B82F6;">
                    <div style="font-size:12px; font-weight:800; color:#93C5FD;">FLOW VECTOR ({compass['heading']} · {compass['angle']:.0f}°)</div>
                    <div style="font-size:13px; color:#F8FAFC;">{compass['summary']}</div>
                    <div style="font-size:12px; color:#94A3B8; margin-top:4px;">
                        Capital Rotating IN: <b style="color:#22C55E;">{compass['leader']}</b> &nbsp;|&nbsp;
                        Draining FROM: <b style="color:#EF4444;">{compass['laggard']}</b>
                    </div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with right_compass:
        st.markdown(render_compass_svg(compass["angle"], compass["heading"], compass["strength"]), unsafe_allow_html=True)


def screen_8_regional_engine_bay(regions: list[dict]):
    st.subheader("8-REGION ECONOMY ENGINE BAY (4-DIAL CONFLUENCE + SCHEDULED CATALYST GATES)")
    st.caption(
        "Tracks horizontal (West ↔ East) and vertical (Risk-On ↑ / Defensive ↓) capital rotation across all 8 global engines. "
        "Cards illuminate when 3+ of 4 dials redline into a scheduled policy or energy gate."
    )
    for row_start in range(0, 8, 4):
        cols = st.columns(4)
        for col, reg in zip(cols, regions[row_start : row_start + 4]):
            score = reg["score"]
            redlines = reg["redlines"]
            cat = reg["catalyst"]
            flow = reg["flow_5d"]

            if reg["pivot_alert"]:
                border_col, badge_bg, status_txt = "#EF4444", "#DC2626", f"🚨 PIVOT ALERT ({redlines}/4 RED)"
            elif score >= 71.0 or redlines >= 3:
                border_col, badge_bg, status_txt = "#F97316", "#EA580C", f"🔥 HMR HEAT ({redlines}/4 RED)"
            elif score >= 40.0:
                border_col, badge_bg, status_txt = "#F59E0B", "#D97706", f"⚖️ TRANSITIONAL ({redlines}/4 RED)"
            else:
                border_col, badge_bg, status_txt = "#22C55E", "#16A34A", f"❄️ LMR / COOL ({redlines}/4 RED)"

            flow_arrow = "↗ INFLOW" if flow > 0.3 else ("↘ OUTFLOW" if flow < -0.3 else "→ FLAT")
            flow_color = "#22C55E" if flow > 0.3 else ("#EF4444" if flow < -0.3 else "#94A3B8")
            t_minus = f"T-{cat['days_out']}D" if cat["days_out"] < 99 else "ROLLING"

            dial_rows_html = ""
            for d_name, d_score, d_note in reg["dials"]:
                d_col = "#EF4444" if d_score >= 71.0 else ("#F59E0B" if d_score >= 40.0 else "#22C55E")
                dial_rows_html += f"""
                <div style="display:flex; justify-content:space-between; align-items:center; font-size:11px; padding:3px 0; border-bottom:1px solid #1E293B;">
                    <span style="color:#CBD5E1; font-weight:600;">{d_name}</span>
                    <span style="color:{d_col}; font-weight:800;">{d_score:.0f} <span style="color:#64748B; font-weight:400;">({d_note})</span></span>
                </div>
                """

            with col:
                st.markdown(
                    f"""
                    <div style="border:2px solid {border_col}; border-radius:10px; padding:12px; background-color:#0F131C; margin-bottom:12px;">
                        <div style="display:flex; justify-content:space-between; align-items:center;">
                            <span style="font-size:13px; font-weight:900; color:#FFFFFF;">{reg['region']}</span>
                            <span style="font-size:11px; font-weight:800; color:{flow_color};">{flow_arrow} ({flow:+.1f}%)</span>
                        </div>
                        <div style="display:flex; justify-content:space-between; align-items:baseline; margin:6px 0;">
                            <span style="font-size:26px; font-weight:900; color:#FFFFFF;">{score:.1f}</span>
                            <span style="background-color:{badge_bg}; color:#FFFFFF; font-size:10px; font-weight:800; padding:3px 7px; border-radius:5px;">{status_txt}</span>
                        </div>
                        <div style="margin:6px 0;">{dial_rows_html}</div>
                        <div style="margin-top:8px; padding:6px 8px; border-radius:6px; background-color:#161C2A; font-size:11px;">
                            <div style="color:#93C5FD; font-weight:800;">📅 {cat['event']} · {cat['date_str']} ({t_minus})</div>
                            <div style="color:#94A3B8; margin-top:2px;">{cat['energy_impact']}</div>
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
# 7. MAIN ROUTER
# =============================================================================
def main():
    data = fetch_all_macro_and_global_data()
    init_shared_state(data)
    g = calculate_all_gauges()
    regions = compute_8_regional_engines(data["market"], g)
    compass = compute_capital_flow_compass(regions, data["market"])

    # Cockpit Alarms (Runs across all screens; chimes/banners fire on triggers)
    run_cockpit_alarms(g, data["market"], regions)

    qp = st.query_params
    active_screen = int(qp.get("screen", 1))
    st.caption(f"Synchronized Cockpit Data Snapshot: **{data['timestamp']}** | Open `?screen=1` through `?screen=7` across your monitors.")

    nav_cols = st.columns(7)
    screen_names = [
        "1: Master & Compass",
        "2: 8-Region Engines",
        "3: US Inf & Labor",
        "4: Crude & EIA",
        "5: Americas/EU",
        "6: Asia/BRICS",
        "7: Spread Triggers",
    ]
    for idx, (col, label) in enumerate(zip(nav_cols, screen_names), start=1):
        btn_type = "primary" if active_screen == idx else "secondary"
        if col.button(label, key=f"nav_{idx}", use_container_width=True, type=btn_type):
            st.query_params["screen"] = str(idx)
            st.rerun()

    st.divider()
    screen_1_master_command(g, compass)
    st.divider()
    screen_8_regional_engine_bay(regions)
    st.divider()
    screen_2_us_inflation_labor(g)
    st.divider()
    screen_3_crude_inventory_engine(data, g)
    st.divider()
    screen_4_americas_europe(data, g)
    st.divider()
    screen_5_asia_brics(data)
    st.divider()
    screen_6_liquidity_playbook_triggers(data, g)
    st.divider()
    render_macro_staples_page()


if __name__ == "__main__":
    if check_password():
        main()
