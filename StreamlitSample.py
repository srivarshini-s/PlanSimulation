import streamlit as st
from io import StringIO

st.set_page_config(page_title="Plan Simulation", layout="centered")

st.title("Plan Simulation")

# --- 1) Who are you simulating? ---
st.header("1) Who are you simulating?")
col1, col2, col3 = st.columns(3)
with col1:
    carrier = st.selectbox("Carrier", ["Sun Life", "Manulife", "Canada Life", "Green Shield Canada", "Desjardins"])
with col2:
    group = st.text_input("Group", placeholder="e.g., ABC Manufacturing")
with col3:
    subgroup = st.text_input("Subgroup", placeholder="e.g., Ontario Staff")

# --- 2) Plan & Formulary ---
st.header("2) Plan & Formulary")
drug_program = st.radio(
    "Drug Program / Formulary",
    ["Open Formulary", "Managed Formulary (DTF)", "Custom (upload mapping)"],
    help="Choose how drugs are tiered for coverage"
)

custom_map_file = None
if drug_program == "Custom (upload mapping)":
    st.info("Upload a CSV/XLSX with columns: DIN (or DrugCode), Tier (Preferred/Non-Preferred/Not Covered)")
    custom_map_file = st.file_uploader("Upload formulary mapping", type=["csv", "xlsx"])

# --- 3) Plan Design (Coverage Rules) ---
st.header("3) Plan Design (Coverage Rules)")
c1, c2 = st.columns(2)
with c1:
    preferred_pct = st.number_input("Preferred Coinsurance (%)", min_value=0, max_value=100, value=80, step=1)
with c2:
    nonpreferred_pct = st.number_input("Non-Preferred Coinsurance (%)", min_value=0, max_value=100, value=60, step=1)

d1, d2 = st.columns(2)
with d1:
    deductible = st.number_input("Deductible (optional)", min_value=0, value=0, step=1, help="Currency units")
with d2:
    oop_max = st.number_input("Out-of-Pocket Max (optional)", min_value=0, value=0, step=1, help="Currency units")

if preferred_pct < nonpreferred_pct:
    st.warning("Preferred coinsurance should be greater than or equal to Non-Preferred.")

# --- 4) Claims Inclusion Rules ---
st.header("4) Claims Inclusion Rules")
colA, colB, colC = st.columns(3)
with colA:
    include_rejected = st.toggle("Include Rejected Claims?", value=False)
with colB:
    include_cob = st.toggle("Include COB Claims?", value=False)
with colC:
    include_reversed = st.toggle("Include Reversed/Void Claims?", value=False, disabled=True)
    st.caption("Reversed/void claims are excluded by default.")

# --- 5) Assumptions (Optional) ---
st.header("5) Assumptions (Optional)")
a1, a2, a3 = st.columns(3)
with a1:
    infl_generic = st.number_input("Drug inflation (generic) %", min_value=0.0, max_value=50.0, value=2.0, step=0.5)
with a2:
    infl_specialty = st.number_input("Drug inflation (specialty) %", min_value=0.0, max_value=50.0, value=4.0, step=0.5)
with a3:
    switch_rate = st.number_input("Member switching rate %", min_value=0.0, max_value=100.0, value=20.0, step=1.0)

# --- 6) Benefit Booklet/Contract Upload (Optional) ---
st.header("6) Benefit Booklet/Contract Upload (Optional)")
auto_read = st.checkbox("Auto-read plan design from uploaded documents")
docs = st.file_uploader("Upload PDFs/DOCs", type=["pdf", "docx"], accept_multiple_files=True)

if auto_read and docs:
    st.caption("Note: In a production system, an OCR/LLM pipeline would extract deductible/coinsurance. You can still override above.")

# --- 7) Run Simulation ---
st.header("7) Run Simulation")
scenario_name = st.text_input("Scenario name", value="DTF_80_60_Default")
run = st.button("Run Scenario")

# --- Validation & Payload Preview ---
def validate_inputs():
    msgs = []
    if not group.strip():
        msgs.append("Please provide a Group.")
    if not subgroup.strip():
        msgs.append("Please provide a Subgroup.")
    if preferred_pct < nonpreferred_pct:
        msgs.append("Preferred coinsurance must be ≥ Non-Preferred.")
    return msgs

if run:
    errors = validate_inputs()
    if errors:
        for e in errors:
            st.error(e)
    else:
        payload = {
            "scenario_name": scenario_name,
            "carrier": carrier,
            "group": group,
            "subgroup": subgroup,
            "drug_program": drug_program,
            "plan_design": {
                "preferred_coinsurance_pct": preferred_pct,
                "nonpreferred_coinsurance_pct": nonpreferred_pct,
                "deductible": deductible,
                "out_of_pocket_max": oop_max
            },
            "claims_inclusion": {
                "include_rejected": include_rejected,
                "include_cob": include_cob,
                "include_reversed": False  # fixed off in this prototype
            },
            "assumptions": {
                "inflation_generic_pct": infl_generic,
                "inflation_specialty_pct": infl_specialty,
                "switching_rate_pct": switch_rate
            },
            "attachments": {
                "formulary_custom_map": bool(custom_map_file),
                "booklets_uploaded": len(docs) if docs else 0,
                "auto_read_enabled": auto_read
            }
        }
        st.success("Inputs look good. Scenario submitted.")
        st.subheader("Request Payload (to API)")
        import json
        st.code(json.dumps(payload, indent=2), language="json")
        st.info("Next step: POST this payload to /simulate and show results on the Results tab.")