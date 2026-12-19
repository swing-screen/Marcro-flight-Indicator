import streamlit as st
import pandas as pd

# ---------------------------------------------------------------------------
# 1. 15-STAPLE UNIVERSE, CONTRACT CYCLES, POINT MULTIPLIERS & GUARDRAILS
# ---------------------------------------------------------------------------
STAPLES_UNIVERSE = [
    # ENERGY (Front Monthly Cycle)
    {
        "bucket": "Energy",
        "root": "/CL",
        "active_contract": "/CLH7",
        "cycle_rule": "Monthly (front active)",
        "name": "WTI Crude Oil",
        "point_value": 1000.0,
        "max_width_pts": 0.50,
        "max_risk_cap": 500,
        "proxy_fallback": "/MCL or USO",
        "driver": "EIA Crude Inventories, OPEC+ Supply, Front-to-Back Curve",
        "primary_catalyst": "EIA Petroleum (Wed 10:30 AM ET)",
        "trend_bias": "Bullish / Squeeze Watch",
        "mtf_score": 68,
        "backwardation": True,
        "near_catalyst": False,
        "default_dte": 35,
    },
    {
        "bucket": "Energy",
        "root": "/NG",
        "active_contract": "/NGG7",
        "cycle_rule": "Monthly (front active)",
        "name": "Henry Hub Natural Gas",
        "point_value": 10000.0,
        "max_width_pts": 0.05,
        "max_risk_cap": 500,
        "proxy_fallback": "UNG",
        "driver": "EIA Storage vs. 5-Yr Avg, Weather HDD/CDD, LNG Exports",
        "primary_catalyst": "EIA Nat Gas Storage (Thu 10:30 AM ET)",
        "trend_bias": "Volatile / Mean-Revert",
        "mtf_score": 52,
        "backwardation": False,
        "near_catalyst": True,
        "default_dte": 35,
    },
    # METALS (Active Bi-Monthly / Front Cycle)
    {
        "bucket": "Metals",
        "root": "/GC",
        "active_contract": "/GCG7",
        "cycle_rule": "Bi-Monthly (Feb/Apr/Jun...)",
        "name": "Gold",
        "point_value": 100.0,
        "max_width_pts": 5.00,
        "max_risk_cap": 500,
        "proxy_fallback": "/MGC or GLD",
        "driver": "10Y TIPS Real Yield, US Dollar (DXY), Central Bank Demand",
        "primary_catalyst": "FOMC / CPI / NFP",
        "trend_bias": "Bullish",
        "mtf_score": 76,
        "backwardation": False,
        "near_catalyst": False,
        "default_dte": 38,
    },
    {
        "bucket": "Metals",
        "root": "/SI",
        "active_contract": "/SIH7",
        "cycle_rule": "Active Cycle (Mar/May/Jul...)",
        "name": "Silver",
        "point_value": 5000.0,
        "max_width_pts": 0.10,
        "max_risk_cap": 500,
        "proxy_fallback": "/SIL or SLV",
        "driver": "Real Yields, DXY, Industrial / Solar Demand",
        "primary_catalyst": "CPI / NFP / FOMC",
        "trend_bias": "Bullish",
        "mtf_score": 74,
        "backwardation": False,
        "near_catalyst": False,
        "default_dte": 38,
    },
    # GRAINS (Quarterly Crop Cycle — H7 = March 2027)
    {
        "bucket": "Grains",
        "root": "/ZC",
        "active_contract": "/ZCH7",
        "cycle_rule": "Crop / Quarterly (H7)",
        "name": "Corn",
        "point_value": 50.0,
        "max_width_pts": 10.00,
        "max_risk_cap": 500,
        "proxy_fallback": "CORN / ETF proxy",
        "driver": "USDA Ending Stocks-to-Use, US/SA Weather, Export Sales",
        "primary_catalyst": "USDA WASDE / Export Sales",
        "trend_bias": "Range / Neutral",
        "mtf_score": 48,
        "backwardation": False,
        "near_catalyst": False,
        "default_dte": 35,
    },
    {
        "bucket": "Grains",
        "root": "/ZS",
        "active_contract": "/ZSH7",
        "cycle_rule": "Crop / Quarterly (H7)",
        "name": "Soybeans",
        "point_value": 50.0,
        "max_width_pts": 10.00,
        "max_risk_cap": 500,
        "proxy_fallback": "SOYB / ETF proxy",
        "driver": "Brazil/Argentina Crop Progress, China Crush/Imports, Stocks",
        "primary_catalyst": "USDA WASDE / Crop Progress",
        "trend_bias": "Bearish / Pressure",
        "mtf_score": 34,
        "backwardation": False,
        "near_catalyst": False,
        "default_dte": 35,
    },
    {
        "bucket": "Grains",
        "root": "/ZW",
        "active_contract": "/ZWH7",
        "cycle_rule": "Crop / Quarterly (H7)",
        "name": "SRW Wheat",
        "point_value": 50.0,
        "max_width_pts": 10.00,
        "max_risk_cap": 500,
        "proxy_fallback": "WEAT / ETF proxy",
        "driver": "Global Export Flows, Winter Crop Condition, Black Sea/Plains",
        "primary_catalyst": "USDA WASDE / Weekly Exports",
        "trend_bias": "Bullish Bounce",
        "mtf_score": 63,
        "backwardation": False,
        "near_catalyst": False,
        "default_dte": 35,
    },
    # RATES / TREASURIES (Quarterly Cycle — H7 = March 2027)
    {
        "bucket": "Rates",
        "root": "/ZB",
        "active_contract": "/ZBH7",
        "cycle_rule": "Quarterly (H/M/U/Z — H7)",
        "name": "30-Year T-Bond",
        "point_value": 1000.0,
        "max_width_pts": 0.50,
        "max_risk_cap": 500,
        "proxy_fallback": "TLT",
        "driver": "Long-End Inflation Expectations, Fiscal Supply, Fed Path",
        "primary_catalyst": "CPI / NFP / FOMC / 30Y Auction",
        "trend_bias": "Neutral / Sideways",
        "mtf_score": 50,
        "backwardation": False,
        "near_catalyst": False,
        "default_dte": 40,
    },
    {
        "bucket": "Rates",
        "root": "/ZN",
        "active_contract": "/ZNH7",
        "cycle_rule": "Quarterly (H/M/U/Z — H7)",
        "name": "10-Year T-Note",
        "point_value": 1000.0,
        "max_width_pts": 0.50,
        "max_risk_cap": 500,
        "proxy_fallback": "IEF",
        "driver": "Growth vs. Inflation Impulse, Real Yields, Fed Policy",
        "primary_catalyst": "CPI / PCE / NFP / FOMC",
        "trend_bias": "Neutral / Sideways",
        "mtf_score": 51,
        "backwardation": False,
        "near_catalyst": False,
        "default_dte": 40,
    },
    {
        "bucket": "Rates",
        "root": "/ZF",
        "active_contract": "/ZFH7",
        "cycle_rule": "Quarterly (H/M/U/Z — H7)",
        "name": "5-Year T-Note",
        "point_value": 1000.0,
        "max_width_pts": 0.50,
        "max_risk_cap": 500,
        "proxy_fallback": "IEI",
        "driver": "Intermediate Rate Expectations & Fed Cut/Hike Pricing",
        "primary_catalyst": "CPI / NFP / FOMC",
        "trend_bias": "Neutral / Sideways",
        "mtf_score": 53,
        "backwardation": False,
        "near_catalyst": False,
        "default_dte": 40,
    },
    # FX / CURRENCIES (Quarterly Cycle — H7 = March 2027)
    {
        "bucket": "FX",
        "root": "/6E",
        "active_contract": "/6EH7",
        "cycle_rule": "Quarterly (H/M/U/Z — H7)",
        "name": "Euro FX",
        "point_value": 125000.0,
        "max_width_pts": 0.0040,
        "max_risk_cap": 500,
        "proxy_fallback": "FXE or /M6E",
        "driver": "ECB vs. Fed Rate Spread, Eurozone Growth & Inflation",
        "primary_catalyst": "ECB Rate Decision / US CPI & NFP",
        "trend_bias": "Bullish",
        "mtf_score": 66,
        "backwardation": False,
        "near_catalyst": False,
        "default_dte": 38,
    },
    {
        "bucket": "FX",
        "root": "/6J",
        "active_contract": "/6JH7",
        "cycle_rule": "Quarterly (H/M/U/Z — H7)",
        "name": "Japanese Yen",
        "point_value": 12500000.0,
        "max_width_pts": 0.000040,
        "max_risk_cap": 500,
        "proxy_fallback": "FXY",
        "driver": "US-Japan Yield Spread, BoJ Policy Shift, Risk Sentiment",
        "primary_catalyst": "BoJ Decision / US Yields & NFP",
        "trend_bias": "Range / Chop",
        "mtf_score": 47,
        "backwardation": False,
        "near_catalyst": False,
        "default_dte": 38,
    },
    {
        "bucket": "FX",
        "root": "/6B",
        "active_contract": "/6BH7",
        "cycle_rule": "Quarterly (H/M/U/Z — H7)",
        "name": "British Pound",
        "point_value": 62500.0,
        "max_width_pts": 0.0080,
        "max_risk_cap": 500,
        "proxy_fallback": "FXB",
        "driver": "BoE vs. Fed Rate Differential, UK Inflation & Wages",
        "primary_catalyst": "BoE Decision / UK CPI / US NFP",
        "trend_bias": "Neutral / Sideways",
        "mtf_score": 50,
        "backwardation": False,
        "near_catalyst": False,
        "default_dte": 38,
    },
    {
        "bucket": "FX",
        "root": "/6A",
        "active_contract": "/6AH7",
        "cycle_rule": "Quarterly (H/M/U/Z — H7)",
        "name": "Australian Dollar",
        "point_value": 100000.0,
        "max_width_pts": 0.0050,
        "max_risk_cap": 500,
        "proxy_fallback": "FXA or /M6A",
        "driver": "RBA Policy, China Commodity/Industrial Demand, Risk Appetite",
        "primary_catalyst": "RBA Decision / China Data / US NFP",
        "trend_bias": "Bearish / Pressure",
        "mtf_score": 38,
        "backwardation": False,
        "near_catalyst": False,
        "default_dte": 38,
    },
    {
        "bucket": "FX",
        "root": "/6C",
        "active_contract": "/6CH7",
        "cycle_rule": "Quarterly (H/M/U/Z — H7)",
        "name": "Canadian Dollar",
        "point_value": 100000.0,
        "max_width_pts": 0.0050,
        "max_risk_cap": 500,
        "proxy_fallback": "FXC",
        "driver": "BoC vs. Fed Spread, Crude Oil (/CL) Impulse, NA Trade",
        "primary_catalyst": "BoC Decision / Crude & US NFP",
        "trend_bias": "Neutral / Sideways",
        "mtf_score": 49,
        "backwardation": False,
        "near_catalyst": False,
        "default_dte": 38,
    },
]

# ---------------------------------------------------------------------------
# 2. STRATEGY ROUTER & GUARDRAIL ENGINE
# ---------------------------------------------------------------------------
def route_spread_strategy(
    flight_regime: str,
    mtf_score: int,
    backwardation: bool,
    near_catalyst: bool,
    block_catalyst_credits: bool,
) -> tuple[str, str, str]:
    if near_catalyst and block_catalyst_credits:
        return (
            "QVBCS (Stand Aside on Credits)",
            "CAUTION",
            "Binary macro release window active — avoid selling naked-style credit spreads into event spike; use defined-risk debit spread or wait post-release.",
        )
    if flight_regime == "HMR":
        if mtf_score >= 65:
            return (
                "QVBCS",
                "ALIGNED",
                "High-momentum regime + strong bullish MTF alignment — quick vertical call/bullish debit breakout setup.",
            )
        if mtf_score <= 35:
            if backwardation:
                return (
                    "OS-BPVS (No BCVS)",
                    "GUARDRAIL",
                    "Bearish score in HMR, but front-month backwardation / squeeze risk blocks BCVS call spreads; favor put/oversold structure.",
                )
            return (
                "BCVS",
                "ALIGNED",
                "High-momentum regime + bearish MTF alignment — vertical bear call spread above resistance.",
            )
        return (
            "OS-BPVS",
            "SELECTIVE",
            "Oversold/flush reaction inside HMR — look for controlled bounce/reversal structure.",
        )
    if flight_regime == "Transitional":
        if backwardation and mtf_score >= 55:
            return (
                "BPVS",
                "ALIGNED",
                "Transitional regime with backwardation support — bull put vertical spread below structural support.",
            )
        if mtf_score <= 38 and not backwardation:
            return (
                "BCVS",
                "SELECTIVE",
                "Transitional regime with soft MTF bias and no backwardation — bear call vertical spread.",
            )
        return (
            "OS-BPVS",
            "SELECTIVE",
            "Transitional chop — keep width strictly <= $500 and wait for confirmation.",
        )
    if mtf_score < 42 and not backwardation:
        return (
            "BCVS",
            "RANGE",
            "Low-momentum range with overhead resistance — bear call vertical spread.",
        )
    return (
        "BPVS",
        "RANGE",
        "Low-momentum range — bull put vertical spread below support (30-45 DTE).",
    )


def build_scan_df(
    flight_regime: str,
    bucket_filter: str,
    min_score: int,
    block_catalyst_credits: bool,
    enforce_500_cap: bool,
) -> pd.DataFrame:
    rows = []
    for item in STAPLES_UNIVERSE:
        if bucket_filter != "All" and item["bucket"] != bucket_filter:
            continue
        if item["mtf_score"] < min_score:
            continue
        strategy, status, note = route_spread_strategy(
            flight_regime=flight_regime,
            mtf_score=item["mtf_score"],
            backwardation=item["backwardation"],
            near_catalyst=item["near_catalyst"],
            block_catalyst_credits=block_catalyst_credits,
        )
        effective_cap = 500 if enforce_500_cap else item["max_risk_cap"]
        rows.append(
            {
                "Bucket": item["bucket"],
                "Contract": item["active_contract"],
                "Root": item["root"],
                "Cycle": item["cycle_rule"],
                "Market": item["name"],
                "MTF Score": item["mtf_score"],
                "Strategy": strategy,
                "Max Width (Pts)": item["max_width_pts"],
                "Risk Cap ($)": f"${effective_cap}",
                "Proxy / Micro": item["proxy_fallback"],
                "Backw.": "YES" if item["backwardation"] else "No",
                "Catalyst Soon": "YES" if item["near_catalyst"] else "No",
                "Primary Driver": item["driver"],
                "Catalyst": item["primary_catalyst"],
                "Routing Note": note,
            }
        )
    return pd.DataFrame(rows)


def _regime_from_master_score(master_score: float) -> str:
    if master_score >= 71.0:
        return "HMR"
    if master_score >= 40.0:
        return "Transitional"
    return "LMR"


# ---------------------------------------------------------------------------
# 3. STREAMLIT PAGE RENDERER
# ---------------------------------------------------------------------------
def render_macro_staples_page(live_regime: str | None = None, master_score: float | None = None) -> None:
    st.subheader("15-Staple Macro Regime Scanner & Spread Router")
    st.caption(
        "Energy, Metals, Grains, Rates & FX routed via Flight Indicator regime, "
        "multi-timeframe alignment, and ~$500 max spread-width guardrails."
    )

    auto_regime = live_regime or (
        _regime_from_master_score(master_score) if master_score is not None else "HMR"
    )

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        manual_override = st.checkbox("Manual Regime Override", value=False, key="staples_manual_override")
        options = ["HMR", "Transitional", "LMR"]
        default_idx = options.index(auto_regime) if auto_regime in options else 0
        if manual_override:
            flight_regime = st.selectbox(
                "Flight Indicator Regime (Manual)",
                options=options,
                index=default_idx,
                key="staples_flight_regime_manual",
            )
        else:
            flight_regime = auto_regime
            st.metric("Synced Regime (from Master)", flight_regime)
    with col2:
        bucket_filter = st.selectbox(
            "Asset Bucket",
            options=["All", "Energy", "Metals", "Grains", "Rates", "FX"],
            index=0,
            key="staples_bucket_filter",
        )
    with col3:
        min_score = st.slider(
            "Min MTF Alignment Score",
            min_value=0,
            max_value=90,
            value=0,
            step=5,
            key="staples_min_score",
        )
    with col4:
        block_catalyst_credits = st.toggle(
            "Guard Binary Releases (EIA/FOMC/CPI/NFP/WASDE)",
            value=True,
            key="staples_catalyst_guard",
        )

    enforce_500_cap = st.checkbox(
        "Enforce ~$500 Max Spread-Width Guardrail (use Micro/ETF proxy if strikes exceed cap)",
        value=True,
        key="staples_500_cap",
    )

    df = build_scan_df(
        flight_regime=flight_regime,
        bucket_filter=bucket_filter,
        min_score=min_score,
        block_catalyst_credits=block_catalyst_credits,
        enforce_500_cap=enforce_500_cap,
    )

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Active Regime", flight_regime)
    k2.metric("Filtered Staples", len(df))
    k3.metric("Backwardation Alerts", int((df["Backw."] == "YES").sum()) if not df.empty else 0)
    k4.metric("Near Catalyst Alerts", int((df["Catalyst Soon"] == "YES").sum()) if not df.empty else 0)

    st.divider()
    if df.empty:
        st.info("No staples match the current filter criteria. Lower the MTF score slider or switch bucket to All.")
    else:
        st.dataframe(
            df[
                [
                    "Bucket",
                    "Contract",
                    "Cycle",
                    "Market",
                    "MTF Score",
                    "Strategy",
                    "Max Width (Pts)",
                    "Risk Cap ($)",
                    "Proxy / Micro",
                    "Backw.",
                    "Catalyst Soon",
                    "Catalyst",
                ]
            ],
            use_container_width=True,
            hide_index=True,
        )

    st.markdown("#### Ticket Guardrail & Macro Driver Inspector")
    if not df.empty:
        selected_contract = st.selectbox(
            "Select Contract for Setup Details",
            options=df["Contract"].tolist(),
            key="staples_selected_contract",
        )
        match = next(item for item in STAPLES_UNIVERSE if item["active_contract"] == selected_contract)
        strategy, _, note = route_spread_strategy(
            flight_regime=flight_regime,
            mtf_score=match["mtf_score"],
            backwardation=match["backwardation"],
            near_catalyst=match["near_catalyst"],
            block_catalyst_credits=block_catalyst_credits,
        )
        c_left, c_right = st.columns([1.2, 1])
        with c_left:
            st.markdown(f"**{match['active_contract']} — {match['name']} ({match['bucket']})**")
            st.write(f"**Contract Cycle:** {match['cycle_rule']}")
            st.write(f"**Primary Driver:** {match['driver']}")
            st.write(f"**Scheduled Catalyst:** {match['primary_catalyst']}")
            st.write(f"**Routing Guidance:** {note}")
        with c_right:
            st.metric("Routed Strategy", strategy)
            st.write(f"**Max Spread Width:** `{match['max_width_pts']}` pts (`${match['max_risk_cap']}` max risk)")
            st.write(f"**Point Multiplier:** `${match['point_value']:,.0f}` / pt")
            st.write(f"**Target DTE Window:** `~{match['default_dte']}` DTE")
            st.write(f"**Micro / ETF Fallback:** `{match['proxy_fallback']}`")


if __name__ == "__main__":
    st.set_page_config(page_title="Flight Indicator — 15 Staples", layout="wide")
    render_macro_staples_page()
