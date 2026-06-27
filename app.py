import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(
    page_title="HPRS Hydrogen Production Simulator",
    page_icon="⚡",
    layout="wide"
)

st.markdown("""
<style>
:root{--ink:#0b1724;--muted:#587084;--cyan:#0ea5d8;--green:#49a52e;--line:#d8e5ee;}
.block-container{padding-top:2rem;padding-bottom:3rem;max-width:1320px;}
.hprs-hero{padding:34px 38px;border-radius:26px;background:linear-gradient(90deg,#ffffff 0%,#eef9ff 55%,#f4fbef 100%);border:1px solid #d8e5ee;box-shadow:0 22px 60px rgba(15,55,85,.08);}
.hprs-kicker{color:#49a52e;font-weight:900;letter-spacing:2px;text-transform:uppercase;font-size:12px;margin-bottom:10px;}
.hprs-title{font-size:48px;line-height:1.05;font-weight:900;color:#0b1724;text-transform:uppercase;margin:0;}
.hprs-title span{color:#0ea5d8;}
.hprs-lead{font-size:17px;line-height:1.65;color:#587084;max-width:920px;margin-top:18px;}
.hprs-card{padding:22px;border-radius:18px;background:#ffffff;border:1px solid #d8e5ee;box-shadow:0 12px 34px rgba(15,55,85,.06);height:100%;}
.hprs-card small{display:block;color:#7a8fa0;text-transform:uppercase;letter-spacing:1px;font-weight:900;margin-bottom:8px;}
.hprs-card strong{font-size:22px;color:#49a52e;display:block;line-height:1.25;}
.hprs-note{padding:18px 20px;border-radius:16px;background:#fff7ed;border:1px solid rgba(243,107,25,.22);color:#5c6f7f;line-height:1.6;}
.hprs-footer{font-size:13px;color:#587084;line-height:1.6;margin-top:18px;}
</style>
""", unsafe_allow_html=True)

TECH = [
    {"Technology":"Electrolysis", "Energy_kWh_kg":52.0, "Type":"grid", "Opex":1.15, "Readiness":"Mature", "ResearchScore":7, "CarbonBase":0.0, "OxygenBase":8.0},
    {"Technology":"Steam Methane Reforming", "Energy_kWh_kg":6.0, "Type":"fixed", "FixedCO2":9.5, "Opex":1.00, "Readiness":"Mature", "ResearchScore":4, "CarbonBase":0.0, "OxygenBase":0.0},
    {"Technology":"Argon-Steam Plasma Hydrogen", "Energy_kWh_kg":38.0, "Type":"plasma", "ResidualCO2":1.8, "Opex":1.38, "Readiness":"Research", "ResearchScore":9, "CarbonBase":2.2, "OxygenBase":3.6},
    {"Technology":"Hybrid Plasma-Geothermal", "Energy_kWh_kg":28.0, "Type":"plasma", "ResidualCO2":1.2, "Opex":1.25, "Readiness":"Concept", "ResearchScore":10, "CarbonBase":2.6, "OxygenBase":4.2},
]

SCENARIOS = {
    "Industrial baseline": {"price":0.10, "co2":0.35, "target":1000, "hours":4000, "recovery":90},
    "Clean electricity": {"price":0.08, "co2":0.05, "target":1000, "hours":5000, "recovery":90},
    "Advanced plasma recovery": {"price":0.06, "co2":0.03, "target":1500, "hours":7000, "recovery":96},
}


def compute(price: float, grid_co2: float, recovery_pct: float) -> pd.DataFrame:
    recovery = recovery_pct / 100
    rows = []
    for t in TECH:
        gross_co2 = 0.0
        solid_carbon = 0.0
        oxygen_credit = 0.0
        if t["Type"] == "fixed":
            gross_co2 = t["FixedCO2"]
        elif t["Type"] == "grid":
            gross_co2 = t["Energy_kWh_kg"] * grid_co2
            oxygen_credit = t["OxygenBase"]
        else:
            gross_co2 = t["ResidualCO2"]
            solid_carbon = t["CarbonBase"] * recovery
            oxygen_credit = t["OxygenBase"] * recovery
        net_co2 = gross_co2 * (1 - recovery) if t["Type"] == "plasma" else gross_co2
        cost = t["Energy_kWh_kg"] * price * t["Opex"]
        rows.append({
            "Technology": t["Technology"],
            "Energy (kWh/kg H2)": t["Energy_kWh_kg"],
            "Estimated cost ($/kg H2)": cost,
            "Net CO2 (kg/kg H2)": net_co2,
            "Solid C (kg/kg H2)": solid_carbon,
            "O2 credit (kg/kg H2)": oxygen_credit,
            "Readiness": t["Readiness"],
            "Research score": t["ResearchScore"],
        })
    return pd.DataFrame(rows)


def signals(df: pd.DataFrame, price: float, grid_co2: float, recovery: float):
    best_cost = df.loc[df["Estimated cost ($/kg H2)"].idxmin()]
    best_co2 = df.loc[df["Net CO2 (kg/kg H2)"].idxmin()]
    electrolysis = df[df["Technology"] == "Electrolysis"].iloc[0]
    plasma_rows = df[df["Technology"].str.contains("Plasma|Hybrid", regex=True)]
    best_plasma_cost = plasma_rows.loc[plasma_rows["Estimated cost ($/kg H2)"].idxmin()]

    if best_plasma_cost["Estimated cost ($/kg H2)"] <= electrolysis["Estimated cost ($/kg H2)"] * 0.90:
        cost_signal = "Plasma becomes cost-promising"
    elif best_plasma_cost["Estimated cost ($/kg H2)"] <= electrolysis["Estimated cost ($/kg H2)"] * 1.15:
        cost_signal = "Plasma approaches electrolysis"
    else:
        cost_signal = "Energy cost remains critical"

    if ("Plasma" in best_co2["Technology"]) or ("Hybrid" in best_co2["Technology"]):
        co2_signal = "Strong low-CO₂ signal"
    else:
        co2_signal = "Low-CO₂ signal depends on assumptions"

    if recovery >= 95 and grid_co2 <= 0.08 and price <= 0.08:
        research_signal = "Research interest: high"
    elif recovery >= 90 and grid_co2 <= 0.15:
        research_signal = "Research interest: promising"
    else:
        research_signal = "Research interest: medium"

    interpretation = (
        f"Under the selected assumptions, {best_cost['Technology']} is the lowest-cost pathway, "
        f"while {best_co2['Technology']} shows the lowest net CO₂. The key question is whether "
        "plasma performance can be validated through modelling, laboratory data and partner review."
    )
    return best_cost, best_co2, cost_signal, co2_signal, research_signal, interpretation

st.markdown("""
<div class="hprs-hero">
  <div class="hprs-kicker">HydrogenOrg Plasma Research Simulator</div>
  <h1 class="hprs-title">HPRS Hydrogen Production <span>Comparison Model</span></h1>
  <div class="hprs-lead">Compare hydrogen production pathways under transparent research assumptions. This simulator is exploratory and does not make industrial performance claims.</div>
</div>
""", unsafe_allow_html=True)

st.sidebar.header("Scenario presets")
scenario_name = st.sidebar.radio("Select preset", list(SCENARIOS.keys()), index=0)
scenario = SCENARIOS[scenario_name]

st.sidebar.header("Input assumptions")
price = st.sidebar.slider("Electricity price ($/kWh)", 0.03, 0.30, scenario["price"], 0.01)
grid_co2 = st.sidebar.slider("Grid CO₂ factor (kg/kWh)", 0.02, 0.80, scenario["co2"], 0.01)
target = st.sidebar.slider("Target production (kg/day)", 100, 5000, scenario["target"], 100)
hours = st.sidebar.slider("Operating hours (h/year)", 1000, 8500, scenario["hours"], 250)
recovery = st.sidebar.slider("Plasma carbon recovery (%)", 40, 98, scenario["recovery"], 1)

st.sidebar.markdown("---")
st.sidebar.caption("Public model V1. Advanced parameter libraries should remain in member / partner access.")

df = compute(price, grid_co2, recovery)
best_cost, best_co2, cost_signal, co2_signal, research_signal, interpretation = signals(df, price, grid_co2, recovery)

st.markdown("### Live interpretation")
st.info(interpretation)

c1, c2, c3, c4 = st.columns(4)
with c1:
    st.markdown(f"<div class='hprs-card'><small>Lowest cost</small><strong>{best_cost['Technology']}</strong><div class='hprs-footer'>${best_cost['Estimated cost ($/kg H2)']:.2f}/kg H₂</div></div>", unsafe_allow_html=True)
with c2:
    st.markdown(f"<div class='hprs-card'><small>Lowest net CO₂</small><strong>{best_co2['Technology']}</strong><div class='hprs-footer'>{best_co2['Net CO2 (kg/kg H2)']:.2f} kg/kg H₂</div></div>", unsafe_allow_html=True)
with c3:
    st.markdown(f"<div class='hprs-card'><small>Research signal</small><strong>{research_signal}</strong><div class='hprs-footer'>{co2_signal}</div></div>", unsafe_allow_html=True)
with c4:
    annual = target * 365
    st.markdown(f"<div class='hprs-card'><small>Selected target</small><strong>{target:,} kg/day</strong><div class='hprs-footer'>{annual:,} kg/year theoretical</div></div>", unsafe_allow_html=True)

st.markdown("### Results table")
show = df.copy()
for col in ["Estimated cost ($/kg H2)", "Net CO2 (kg/kg H2)", "Solid C (kg/kg H2)", "O2 credit (kg/kg H2)"]:
    show[col] = show[col].map(lambda x: f"{x:.2f}")
st.dataframe(show, use_container_width=True, hide_index=True)

left, right = st.columns(2)
with left:
    st.markdown("### Estimated cost comparison")
    fig_cost = px.bar(df, x="Technology", y="Estimated cost ($/kg H2)", text_auto=".2f")
    fig_cost.update_layout(height=420, xaxis_title="", yaxis_title="$/kg H₂", margin=dict(l=10,r=10,t=20,b=10))
    st.plotly_chart(fig_cost, use_container_width=True)
with right:
    st.markdown("### Net CO₂ comparison")
    fig_co2 = px.bar(df, x="Technology", y="Net CO2 (kg/kg H2)", text_auto=".2f")
    fig_co2.update_layout(height=420, xaxis_title="", yaxis_title="kg CO₂/kg H₂", margin=dict(l=10,r=10,t=20,b=10))
    st.plotly_chart(fig_co2, use_container_width=True)

st.markdown("### Research pathway")
st.markdown("""
<div class="hprs-note">
<strong>Important:</strong> Plasma and hybrid plasma-geothermal scenarios are research-stage assumptions. The purpose of HPRS is to make assumptions visible, compare pathways, and guide serious visitors toward validation, laboratory data, proof-of-concept work and partner review.
</div>
""", unsafe_allow_html=True)

st.markdown("""
<div class="hprs-footer">
HydrogenOrg / HPRS public simulator V1 — research model, not industrial performance guarantee.
</div>
""", unsafe_allow_html=True)
