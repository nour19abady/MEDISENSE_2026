"""MEDISENSE - Pharmacy Supplier Decision Support System.

Run: streamlit run app.py
UI only. All calculations live in core/ (testable, no Streamlit code there).
"""
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from core import ahp as A
from core import criteria as C
from core import data as D
from core import evaluation as E
from core import inventory as I
from core import offers as O
from core import simulation as S

st.set_page_config(page_title="MEDISENSE", page_icon="💊", layout="wide")

st.markdown("""
<style>
.stApp {background-color:#F4F7FA; color:#172B3A;}
.block-container {padding-top:2rem; padding-bottom:3rem; max-width:1450px;}
[data-testid="stSidebar"] {background-color:#102A43;}
[data-testid="stSidebar"] * {color:#FFFFFF;}
[data-testid="stSidebar"] [data-baseweb="select"] * {color:#172B3A;}
h1,h2,h3 {color:#102A43 !important; font-weight:700 !important;}
h1 {font-size:2.1rem !important;} h2 {font-size:1.45rem !important;}
[data-testid="stMetric"] {background:#FFF; padding:16px; border-radius:12px; border:1px solid #E1E8EF;
    box-shadow:0 2px 8px rgba(16,42,67,.05);}
[data-testid="stMetricLabel"] {color:#627D98 !important;}
[data-testid="stMetricValue"] {color:#087E8B !important; font-weight:700;}
.stButton > button {background-color:#087E8B; color:#fff; border:none; border-radius:8px; font-weight:600;}
.stButton > button:hover {background-color:#06636D; color:#fff; border:none;}
[data-testid="stExpander"] {background:#FFF; border:1px solid #E1E8EF; border-radius:10px;}
.reco {background:linear-gradient(120deg,#102A43,#087E8B); border-radius:16px; padding:22px 26px; margin:8px 0 14px 0;}
.reco h2 {color:#fff !important; margin:0;} .reco p {color:#D9F3F4; margin:6px 0 0 0;}
.pill {display:inline-block; padding:2px 10px; border-radius:20px; font-size:12px; font-weight:700; margin-left:8px;}
.hero h1 {color:#FFFFFF !important;}
[data-testid="stSidebar"] [data-testid="stDateInput"] *,
[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] * {color:#000000;}
[data-testid="stSidebar"] [data-testid="stDateInput"] [data-testid="stWidgetLabel"] * {color:#FFFFFF;}
</style>
""", unsafe_allow_html=True)

STATUS_COLORS = {"Critical": "#ffd6d6", "Reorder": "#fff1c9", "OK": "#d9f2e0", "Overstock": "#dbe8ff"}
STATUS_ORDER = ["Critical", "Reorder", "OK", "Overstock"]
PENALTY_BY_CRITICALITY = {"High": 3.0, "Medium": 2.0, "Low": 1.0}
DEFAULT_RATING = {"Effective_Cost": 3, "Lead_Time": 5, "Credit_Days": 2, "Shelf_Life_Months": 2, "MOQ": 1}
NEW_SUPPLIER_DEFAULTS = {"Effective_Cost": 0.0, "Lead_Time": 3.0, "Credit_Days": 30.0, "Shelf_Life_Months": 12.0, "MOQ": 10.0}
TEAL, NAVY, AMBER, RED, GREEN = "#087E8B", "#102A43", "#F0A202", "#D64545", "#2E9E5B"


# ----------------------------------------------------------------------------------------
# small helpers
# ----------------------------------------------------------------------------------------
@st.cache_data(show_spinner=False)
def load(file_bytes=None):
    import io
    data = D.load_workbook(io.BytesIO(file_bytes) if file_bytes else D.DATA_FILE)
    return data, I.medicine_status(data)


def label(c):
    return f"{c['name']} ({c['unit']})" if c["unit"] else c["name"]


def style_status(df, col="Status"):
    return df.style.map(lambda v: f"background-color: {STATUS_COLORS.get(v, '')}", subset=[col])


def init_state():
    ss = st.session_state
    ss.setdefault("criteria", C.default_criteria())
    ss.setdefault("custom_default", {})
    ss.setdefault("new_sup", {})
    ss.setdefault("page", "Dashboard")


def go_eval(mid):
    st.session_state["sel_med"] = mid
    st.session_state["page"] = "Supplier Evaluation"


# ----------------------------------------------------------------------------------------
# PAGE 1 - DASHBOARD
# ----------------------------------------------------------------------------------------
def page_dashboard(data, status):
    st.markdown("""
    <div class="hero" style="background:linear-gradient(120deg,#102A43,#087E8B); padding:26px; border-radius:16px; margin-bottom:18px;">
      <h1 style="color:white !important; margin:0;">💊 MEDISENSE</h1>
      <p style="color:#D9F3F4; margin:6px 0 0 0;">What is running out, what is expiring, and who should we order from?</p>
    </div>""", unsafe_allow_html=True)

    f1, f2, f3 = st.columns(3)
    cat = f1.multiselect("Category", sorted(status["Category"].unique()), placeholder="All categories")
    cri = f2.multiselect("Criticality", ["High", "Medium", "Low"], placeholder="All")
    sta = f3.multiselect("Status", STATUS_ORDER, placeholder="All")
    view = status.copy()
    if cat:
        view = view[view["Category"].isin(cat)]
    if cri:
        view = view[view["Criticality"].isin(cri)]
    if sta:
        view = view[view["Status"].isin(sta)]
    if view.empty:
        st.info("No medicine matches these filters.")
        return

    asof = st.session_state.get("decision_date", D.DECISION_DATE)
    horizon = 90
    expiring = I.expiring_batches(data, asof, horizon)
    expiring = expiring[expiring["Medicine_ID"].isin(view["Medicine_ID"])]

    k = st.columns(5)
    k[0].metric("💊 Medicines", len(view))
    k[1].metric("🏢 Suppliers", data["Suppliers"]["Supplier_ID"].nunique())
    k[2].metric("🔴 Will run out before delivery", int((view["Status"] == "Critical").sum()))
    k[3].metric("🟡 Time to reorder", int((view["Status"] == "Reorder").sum()))
    k[4].metric("⏳ Batches expiring ≤ 90 d", len(expiring))

    t1, t2, t3 = st.tabs(["🚨 Stock risk", "📈 Demand", "⏳ Expiry"])

    # ---- stock risk
    with t1:
        risk = view[view["Status"].isin(["Critical", "Reorder"])].copy()
        risk["Coverage_Days"] = risk["Coverage_Days"].replace(np.inf, np.nan)
        risk = risk.sort_values(["Coverage_Days"])
        left, right = st.columns([3, 2])
        with left:
            mode = st.radio("Chart", ["Days of stock left vs delivery time", "Stock vs reorder level"],
                            horizontal=True, label_visibility="collapsed")
            top = risk.head(15)
            if top.empty:
                st.success("Nothing critical in this selection. 👍")
            else:
                fig = go.Figure()
                if mode.startswith("Days"):
                    fig.add_bar(x=top["Medicine_Name"], y=top["Coverage_Days"], name="Days of stock left", marker_color=TEAL)
                    fig.add_bar(x=top["Medicine_Name"], y=top["Lead_Time"], name="Typical delivery time (days)", marker_color=AMBER)
                else:
                    fig.add_bar(x=top["Medicine_Name"], y=top["Current_Stock"], name="Current stock", marker_color=TEAL)
                    fig.add_bar(x=top["Medicine_Name"], y=top["Reorder_Point"].round(0), name="Reorder level", marker_color=AMBER)
                fig.update_layout(barmode="group", height=380, xaxis_tickangle=-35, legend_orientation="h",
                                  margin=dict(t=20, b=10), template="plotly_white")
                st.plotly_chart(fig, width="stretch")
        with right:
            cnt = view["Status"].value_counts().reindex(STATUS_ORDER).fillna(0).reset_index()
            cnt.columns = ["Status", "Medicines"]
            fig = px.pie(cnt, names="Status", values="Medicines", hole=.55, color="Status",
                         color_discrete_map={"Critical": RED, "Reorder": AMBER, "OK": GREEN, "Overstock": "#5B8DEF"})
            fig.update_layout(height=380, margin=dict(t=20, b=10), template="plotly_white", legend_orientation="h")
            st.plotly_chart(fig, width="stretch")

        st.markdown("#### 🔎 Look closer at one medicine")
        pool = view.assign(_o=view["Status"].map({s: i for i, s in enumerate(STATUS_ORDER)})).sort_values(["_o", "Coverage_Days"])
        ids = pool["Medicine_ID"].tolist()
        names = dict(zip(pool["Medicine_ID"], pool["Medicine_Name"] + " — " + pool["Status"]))
        mid = st.selectbox("Medicine", ids, format_func=names.get, key="dash_med")
        m = pool.set_index("Medicine_ID").loc[mid]
        c = st.columns(5)
        c[0].metric("Stock", f"{m.Current_Stock:.0f}")
        c[1].metric("Daily demand", f"{m.Avg_Daily_Demand:.2f}")
        c[2].metric("Days left", "∞" if not np.isfinite(m.Coverage_Days) else f"{m.Coverage_Days:.1f}")
        c[3].metric("Delivery time", f"{m.Lead_Time} d")
        c[4].metric("Status", m.Status)
        days = st.slider("Show last … days of sales", 7, 90, 30, key="dash_days")
        s = data["Sales"].query("Medicine_ID == @mid").sort_values("Sale_Date").tail(days).copy()
        s["7-day average"] = s["Quantity_Sold"].rolling(7, min_periods=1).mean()
        fig = px.bar(s, x="Sale_Date", y="Quantity_Sold", labels={"Quantity_Sold": "Units sold", "Sale_Date": ""})
        fig.update_traces(marker_color="#9FD8DD")
        fig.add_scatter(x=s["Sale_Date"], y=s["7-day average"], mode="lines", name="7-day average", line=dict(color=NAVY, width=3))
        fig.update_layout(height=300, margin=dict(t=10, b=10), template="plotly_white", showlegend=False)
        st.plotly_chart(fig, width="stretch")
        st.button("➡️ Find the best supplier for this medicine", on_click=go_eval, args=(mid,))

    # ---- demand
    with t2:
        opts = ["All medicines in the filters above"] + view["Medicine_Name"].tolist()
        pick = st.selectbox("Show sales for", opts, key="dem_pick")
        ids = view["Medicine_ID"] if pick == opts[0] else view.loc[view["Medicine_Name"] == pick, "Medicine_ID"]
        sales = data["Sales"][data["Sales"]["Medicine_ID"].isin(ids)]
        daily = sales.groupby("Sale_Date")["Quantity_Sold"].sum().reset_index()
        a, b = st.columns([3, 2])
        fig = px.area(daily, x="Sale_Date", y="Quantity_Sold", labels={"Quantity_Sold": "Units sold", "Sale_Date": ""})
        fig.update_traces(line_color=TEAL, fillcolor="rgba(8,126,139,.15)")
        fig.update_layout(height=340, margin=dict(t=10, b=10), template="plotly_white")
        a.plotly_chart(fig, width="stretch")
        top = (data["Sales"][data["Sales"]["Medicine_ID"].isin(view["Medicine_ID"])]
               .groupby("Medicine_ID")["Quantity_Sold"].sum().nlargest(8).reset_index()
               .merge(view[["Medicine_ID", "Medicine_Name"]]))
        fig = px.bar(top.sort_values("Quantity_Sold"), x="Quantity_Sold", y="Medicine_Name", orientation="h",
                     labels={"Quantity_Sold": "Units sold (period)", "Medicine_Name": ""}, title="Best sellers")
        fig.update_traces(marker_color=TEAL)
        fig.update_layout(height=340, margin=dict(t=40, b=10), template="plotly_white")
        b.plotly_chart(fig, width="stretch")

    # ---- expiry
    with t3:
        win = st.slider("Look ahead (days)", 30, 180, 90, 15, key="exp_days")
        ex = I.expiring_batches(data, asof, win)
        ex = ex[ex["Medicine_ID"].isin(view["Medicine_ID"])].merge(
            view[["Medicine_ID", "Medicine_Name", "Avg_Daily_Demand"]], on="Medicine_ID")
        if ex.empty:
            st.success(f"No batches expire in the next {win} days.")
        else:
            ex["Expected_Sales"] = (ex["Avg_Daily_Demand"] * ex["Days_To_Expiry"]).round(0)
            ex["At_Risk_Units"] = (ex["Current_Stock"] - ex["Expected_Sales"]).clip(lower=0)
            fig = px.bar(ex.sort_values("Days_To_Expiry"), x="Medicine_Name", y=["Expected_Sales", "At_Risk_Units"],
                         labels={"value": "Units", "Medicine_Name": "", "variable": ""}, barmode="stack",
                         color_discrete_map={"Expected_Sales": TEAL, "At_Risk_Units": RED})
            fig.update_layout(height=330, margin=dict(t=10, b=10), template="plotly_white", legend_orientation="h")
            st.plotly_chart(fig, width="stretch")
            show = ex[["Medicine_Name", "Batch_ID", "Current_Stock", "Expiry_Date", "Days_To_Expiry", "At_Risk_Units"]]
            show.columns = ["Medicine", "Batch", "Stock", "Expires", "Days left", "Units likely to expire unsold"]
            st.dataframe(show, width="stretch", hide_index=True)
            st.caption("An estimate from average demand, not a guaranteed loss.")


# ----------------------------------------------------------------------------------------
# SUPPLIER EVALUATION - building blocks
# ----------------------------------------------------------------------------------------
def clean_offers(edited: pd.DataFrame, crit: list):
    """Validate the quotation table. Returns (clean df, error message)."""
    df = edited.copy()
    df = df[df["Supplier"].notna() & (df["Supplier"].astype(str).str.strip() != "")]
    if len(df) < 2:
        return None, "Select at least two suppliers to compare."
    cols = [c["col"] for c in crit]
    for col in cols:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    if df[cols].isna().any().any():
        return None, "Please fill every value for every supplier."
    for c in crit:
        if c["custom"]:
            if (df[c["col"]] < 0).any():
                return None, f"{c['name']} cannot be negative."
        elif c["col"] == "Credit_Days":
            if (df[c["col"]] < 0).any():
                return None, "Payment credit cannot be negative."
        elif (df[c["col"]] <= 0).any():
            return None, f"{c['name']} must be greater than zero."
    return df[["Supplier"] + cols].reset_index(drop=True), None


def criteria_manager():
    ss = st.session_state
    crit = ss["criteria"]
    with st.expander("⚙️ Change the criteria (optional)"):
        st.caption("Tick the criteria you care about. Price and Delivery time are always used. "
                   "You can also add your own, e.g. “Return policy”.")
        n_active = sum(c["active"] for c in crit)
        for c in list(crit):
            a, b = st.columns([5, 1])
            val = a.checkbox(f"**{c['name']}** — {C.direction_text(c)}" + (f"  ·  {c['unit']}" if c["unit"] else ""),
                             value=c["active"], key=f"use_{c['col']}", disabled=c["required"], help=c["hint"])
            if not c["required"]:
                if val and not c["active"] and n_active >= C.MAX_ACTIVE:
                    st.warning(f"Up to {C.MAX_ACTIVE} criteria — untick another first.")
                else:
                    c["active"] = val
            if c["custom"] and b.button("🗑", key=f"del_{c['col']}", help="Remove this criterion"):
                ss["criteria"] = [x for x in crit if x["col"] != c["col"]]
                st.rerun()
        st.markdown("**Add a criterion**")
        with st.form("add_crit", clear_on_submit=True):
            f1, f2, f3, f4 = st.columns([3, 2, 2, 2])
            name = f1.text_input("Name")
            direction = f2.selectbox("Better when it is", ["Higher", "Lower"])
            unit = f3.text_input("Unit (optional)")
            start = f4.number_input("Starting value for all suppliers", value=0.0)
            if st.form_submit_button("Add criterion"):
                if not name.strip():
                    st.warning("Give the criterion a name.")
                elif any(x["name"].lower() == name.strip().lower() for x in crit):
                    st.warning("A criterion with this name already exists.")
                elif sum(c["active"] for c in crit) >= C.MAX_ACTIVE:
                    st.warning(f"Up to {C.MAX_ACTIVE} criteria.")
                else:
                    new = C.make_custom(name, direction == "Higher", unit)
                    crit.append(new)
                    ss["custom_default"][new["col"]] = float(start)
                    st.rerun()


def supplier_section(data, mid, qty, asof, crit):
    """Pick registered suppliers, add new ones, tweak values. Returns the clean table or None."""
    ss = st.session_state
    active = C.active(crit)
    reg = O.offers_table(data, mid, qty, asof)
    for c in active:
        if c["col"] not in reg.columns:
            reg[c["col"]] = ss["custom_default"].get(c["col"], 0.0)
    new_rows = ss["new_sup"].setdefault(mid, [])
    new = pd.DataFrame(new_rows) if new_rows else pd.DataFrame(columns=["Supplier"])
    for c in active:
        if c["col"] not in new.columns:
            new[c["col"]] = ss["custom_default"].get(c["col"], 0.0)
    if len(new):
        new["Offer_Note"] = "Added by you"
    pool = pd.concat([reg, new], ignore_index=True) if len(new) else reg

    names = pool["Supplier"].tolist()
    chosen = st.multiselect("Suppliers to compare", names, default=names,
                            help="Registered suppliers for this medicine, plus any you add below.")

    with st.expander("➕ Add a new supplier quotation"):
        st.caption("No history needed — just what the supplier quoted you. Enter the **final price per unit** "
                   "for the order quantity above (after any discount).")
        with st.form(f"add_sup_{mid}", clear_on_submit=True):
            n = st.text_input("Supplier name")
            cols = st.columns(len(active))
            vals = {}
            for col, c in zip(cols, active):
                start = ss["custom_default"].get(c["col"], 0.0) if c["custom"] else NEW_SUPPLIER_DEFAULTS.get(c["col"], 0.0)
                vals[c["col"]] = col.number_input(label(c), min_value=0.0, value=float(start), key=f"ns_{mid}_{c['col']}")
            if st.form_submit_button("Add supplier"):
                if not n.strip():
                    st.warning("Give the supplier a name.")
                elif n.strip() in names:
                    st.warning("This name already exists.")
                elif vals["Effective_Cost"] <= 0 or vals["Lead_Time"] <= 0:
                    st.warning("Price and delivery time must be above zero.")
                else:
                    ss["new_sup"][mid].append({"Supplier": n.strip(), **vals})
                    st.rerun()
        if new_rows and st.button("Remove the suppliers I added", key=f"clr_{mid}"):
            ss["new_sup"][mid] = []
            st.rerun()

    sel = pool[pool["Supplier"].isin(chosen)].reset_index(drop=True)
    if len(sel) < 2:
        st.warning("Select at least two suppliers to compare.")
        return None
    cols = ["Supplier"] + [c["col"] for c in active] + (["Offer_Note"] if "Offer_Note" in sel.columns else [])
    cfg = {"Supplier": st.column_config.TextColumn("Supplier", disabled=True),
           "Offer_Note": st.column_config.TextColumn("Offer applied", disabled=True)}
    for c in active:
        cfg[c["col"]] = st.column_config.NumberColumn(label(c), help=c["hint"])
    st.caption("Values are editable — correct a quotation here and everything updates.")
    key = f"ed_{mid}_{qty}_{'|'.join(chosen)}_{'|'.join(c['col'] for c in active)}"
    edited = st.data_editor(sel[cols], hide_index=True, width="stretch", column_config=cfg, key=key)
    clean, err = clean_offers(edited, active)
    if err:
        st.error(err)
        return None
    return clean


def importance_section(crit):
    """Returns (weights, matrix, ahp_result) or None if the answers contradict each other."""
    ss = st.session_state
    act = C.active(crit)
    n = len(act)
    mode = st.radio("How would you like to set priorities?",
                    ["⚡ Quick — rate each criterion", "⚖️ Detailed — compare two at a time"],
                    horizontal=True, key="ahp_mode")
    if mode.startswith("⚡"):
        st.caption("1 = hardly matters · 3 = matters · 5 = decisive")
        cols = st.columns(min(n, 5))
        ratings = []
        for k, c in enumerate(act):
            ss.setdefault(f"imp_{c['col']}", DEFAULT_RATING.get(c["col"], 3))
            with cols[k % len(cols)]:
                ratings.append(st.select_slider(c["name"], [1, 2, 3, 4, 5], key=f"imp_{c['col']}", help=c["hint"]))
        M = A.quick_matrix(ratings)
    else:
        st.caption("For each pair, slide towards the one that matters more. Middle = equally important.")
        default_cols = [d["col"] for d in C.DEFAULT_CRITERIA]
        preset = dict(zip([(default_cols[i], default_cols[j]) for i, j in A.pair_indices(5)],
                          A.PRESETS["Critical medicine (Lead Time first)"]))

        def reset(values=None):
            for i, j in A.pair_indices(n):
                key = f"ahp_{act[i]['col']}__{act[j]['col']}"
                ss[key] = (values or {}).get((act[i]["col"], act[j]["col"]), 0)

        b1, b2 = st.columns(2)
        b1.button("Reset: all equal", on_click=reset, width="stretch")
        b2.button("Example: delivery speed first", on_click=reset, args=(preset,), width="stretch",
                  help="Delivery time ≻ Price ≻ Shelf life / Payment credit ≻ Minimum order")
        cols = st.columns(2)
        judg = {}
        for k, (i, j) in enumerate(A.pair_indices(n)):
            key = f"ahp_{act[i]['col']}__{act[j]['col']}"
            ss.setdefault(key, preset.get((act[i]["col"], act[j]["col"]), 0))
            with cols[k % 2]:
                s = st.slider(f"{act[i]['name']}  ⟷  {act[j]['name']}", -8, 8, key=key)
                judg[(i, j)] = A.slider_to_ratio(s)
                if s == 0:
                    st.caption("Equally important")
                else:
                    st.caption(f"**{act[i]['name'] if s > 0 else act[j]['name']}** is {A.level_text(s)}")
        M = A.build_matrix(n, judg)

    res = A.ahp(M)
    w = res["weights"]
    c1, c2 = st.columns([3, 2])
    with c1:
        order = np.argsort(w)
        fig = go.Figure(go.Bar(x=w[order], y=[act[i]["name"] for i in order], orientation="h",
                               text=[f"{w[i]:.0%}" for i in order], marker_color=TEAL))
        fig.update_layout(title="Your priorities", height=60 + 42 * n, margin=dict(t=40, b=5, l=5, r=5),
                          template="plotly_white", xaxis=dict(visible=False))
        st.plotly_chart(fig, width="stretch")
    with c2:
        if res["consistent"]:
            st.success("✅ Your answers are consistent.")
        else:
            i, j = A.most_inconsistent_pair(M, w)
            st.error(f"Your answers contradict each other. Please re-check **{act[i]['name']} vs {act[j]['name']}** first.")
    return (w, M, res) if res["consistent"] else None


# ----------------------------------------------------------------------------------------
# SUPPLIER EVALUATION - results
# ----------------------------------------------------------------------------------------
def fmt_list(items):
    items = [i.lower() for i in items]
    return ", ".join(items[:-1]) + " and " + items[-1] if len(items) > 1 else (items[0] if items else "")


def recommendation(base, tbl, crit, weights, m):
    ex = E.explain(tbl, crit, weights)
    tw, rw = base["topsis_winner"], base["risk_winner"]
    r = tbl.set_index("Supplier").loc[tw]
    agree = tw == rw
    strength = "Strong choice" if agree and not ex.get("close_call") else ("Close call" if ex.get("close_call") else "Trade-off")
    color = {"Strong choice": GREEN, "Close call": AMBER, "Trade-off": AMBER}[strength]
    st.markdown(
        f"""<div class="reco"><h2>🏆 Recommended: {tw}
        <span class="pill" style="background:{color};color:#fff;">{strength}</span></h2>
        <p>Price EGP {r.Effective_Cost:,.2f} · delivery {r.Lead_Time:g} days · chance of running out before delivery
        {r.P_Stockout:.0%} · order {int(r.Order_Qty)} units (≈ EGP {r.Purchase_Cost:,.0f})</p></div>""",
        unsafe_allow_html=True)

    why = []
    if ex["leads"]:
        why.append(f"Best offer on {fmt_list(ex['leads'])}.")
    tc = ex["top_criteria"]
    why.append(f"You said {tc[0][0].lower()} ({tc[0][1]:.0%}) and {tc[1][0].lower()} ({tc[1][1]:.0%}) matter most.")
    if ex["weak"]:
        why.append(f"Watch out: it is the weakest on {fmt_list(ex['weak'])}.")
    if "runner_up" in ex:
        why.append(f"Next best is **{ex['runner_up']}** (score gap {ex['gap']:.3f})."
                   + (" The two are very close — the choice is yours." if ex["close_call"] else ""))
    for t in why:
        st.markdown(f"- {t}")

    if agree:
        st.success(f"Both the ranking and the stock-out risk simulation point to **{tw}**.")
    else:
        msg = (f"The ranking prefers **{tw}**, but the simulation finds **{rw}** cheaper once the cost of running out "
               f"is counted (EGP {base['penalty_per_unit']:.0f} per lost unit).")
        if base["break_even_per_unit"]:
            be = base["break_even_per_unit"]
            msg += (f" **{tw}** becomes the cheaper choice if a lost unit costs more than **EGP {be:,.0f}** "
                    f"(≈ {be / m.Unit_Margin:.1f}× the unit margin). For a {m.Criticality.lower()}-criticality medicine, "
                    "decide how costly a stock-out really is.")
        st.warning(msg)
    st.caption("This is decision support — the final purchasing decision stays with the pharmacy manager.")


def style_best_worst(df, crit):
    labels = {label(c): c for c in crit}

    def f(col):
        c = labels.get(col.name)
        if c is None:
            return [""] * len(col)
        best, worst = (col.max(), col.min()) if c["benefit"] else (col.min(), col.max())
        return ["background-color:#d9f2e0;font-weight:700" if v == best and best != worst else
                "background-color:#ffd6d6" if v == worst and best != worst else "" for v in col]
    return df.style.apply(f)


def tab_ranking(tbl, crit):
    t = tbl.sort_values("TOPSIS_Rank")
    c1, c2 = st.columns([2, 3])
    with c1:
        fig = go.Figure(go.Bar(x=t["TOPSIS_Score"][::-1], y=t["Supplier"][::-1], orientation="h",
                               text=t["TOPSIS_Score"][::-1].round(3),
                               marker_color=[TEAL if r == 1 else "#9FD8DD" for r in t["TOPSIS_Rank"][::-1]]))
        fig.update_layout(title="Overall suitability (0–1, higher is better)", height=120 + 60 * len(t),
                          margin=dict(t=45, b=5), template="plotly_white", xaxis=dict(range=[0, 1]))
        st.plotly_chart(fig, width="stretch")
    with c2:
        show = t[["TOPSIS_Rank", "Supplier"] + [c["col"] for c in crit] + ["TOPSIS_Score"]].copy()
        show.columns = ["Rank", "Supplier"] + [label(c) for c in crit] + ["Score"]
        st.dataframe(style_best_worst(show, crit).format({"Score": "{:.3f}"}), width="stretch", hide_index=True)
        st.caption("🟩 best offer on that criterion · 🟥 worst offer")


def tab_compare(tbl, crit, weights):
    perf = E.performance_scores(tbl, crit)
    theta = [c["name"] for c in crit]
    fig = go.Figure()
    for _, r in perf.iterrows():
        fig.add_trace(go.Scatterpolar(r=[r[n] for n in theta] + [r[theta[0]]], theta=theta + [theta[0]],
                                      fill="toself", opacity=.45, name=r["Supplier"]))
    fig.update_layout(height=430, template="plotly_white", margin=dict(t=30, b=20),
                      polar=dict(radialaxis=dict(range=[0, 100], showticklabels=False)),
                      title="How each supplier performs (outer edge = best offer)")
    a, b = st.columns([3, 2])
    a.plotly_chart(fig, width="stretch")
    hm = perf.set_index("Supplier")
    fig2 = px.imshow(hm, text_auto=".0f", color_continuous_scale=["#ffd6d6", "#fff7d6", "#d9f2e0"], aspect="auto",
                     zmin=0, zmax=100, title="Score per criterion (0 worst – 100 best)")
    fig2.update_layout(height=430, margin=dict(t=45, b=10), coloraxis_showscale=False)
    b.plotly_chart(fig2, width="stretch")


def tab_risk(tbl, base, m, n_sims):
    t = tbl.sort_values("Risk_Rank")
    a, b = st.columns(2)
    fig = go.Figure()
    fig.add_bar(x=t["Supplier"], y=t["Purchase_Cost"], name="Purchase cost", marker_color=TEAL)
    fig.add_bar(x=t["Supplier"], y=t["Expected_Loss"], name="Expected loss if we run out", marker_color=RED)
    fig.update_layout(barmode="stack", title="Total expected cost (EGP)", height=340, template="plotly_white",
                      legend_orientation="h", margin=dict(t=45, b=10))
    a.plotly_chart(fig, width="stretch")
    fig = go.Figure(go.Bar(x=t["Supplier"], y=t["P_Stockout"] * 100, marker_color=[RED if p > .5 else AMBER if p > .2 else GREEN for p in t["P_Stockout"]],
                           text=(t["P_Stockout"] * 100).round(0).astype(int).astype(str) + "%"))
    fig.update_layout(title="Chance of running out before delivery", height=340, template="plotly_white",
                      yaxis=dict(range=[0, 100], title="%"), margin=dict(t=45, b=10))
    b.plotly_chart(fig, width="stretch")
    st.caption(f"Based on {n_sims:,} simulated deliveries using the last 90 days of sales. You have {m.Current_Stock:.0f} units now.")
    show = t[["Supplier", "Lead_Time", "Order_Qty", "Expected_Demand_in_LT", "P_Stockout", "Expected_Shortage",
              "Purchase_Cost", "Expected_Loss", "Total_Risk_Cost"]].copy()
    show["P_Stockout"] = (show["P_Stockout"] * 100).round(0)
    show.columns = ["Supplier", "Delivery (days)", "Order qty", "Expected demand until delivery", "Run-out chance %",
                    "Expected units short", "Purchase cost", "Expected loss", "Total cost"]
    st.dataframe(show.round(1), width="stretch", hide_index=True)


def tab_whatif(clean, crit, weights, qty, m, daily, pen, n_sims, seed, base):
    tbl = base["table"]
    tw = base["topsis_winner"]
    # 1. equal importance
    st.markdown("#### If every criterion were equally important")
    eq = E.evaluate(clean, np.ones(len(crit)) / len(crit), qty, m.Current_Stock, daily, m.Unit_Margin, pen, n_sims, seed,
                    criteria=crit)
    ew = eq["topsis_winner"]
    cmp_ = pd.DataFrame({"Supplier": tbl["Supplier"], "Your priorities": tbl["TOPSIS_Score"],
                         "Equal importance": eq["table"].set_index("Supplier").loc[tbl["Supplier"], "TOPSIS_Score"].values})
    fig = px.bar(cmp_.melt("Supplier", var_name="Weights", value_name="Score"), x="Supplier", y="Score", color="Weights",
                 barmode="group", color_discrete_sequence=[TEAL, "#9FD8DD"])
    fig.update_layout(height=300, template="plotly_white", margin=dict(t=10, b=10), legend_orientation="h")
    st.plotly_chart(fig, width="stretch")
    if ew == tw:
        st.success(f"**{tw}** stays first — the recommendation does not depend on your exact priorities.")
    else:
        names = [c["name"] for c in crit]
        top = names[int(np.argmax(weights))]
        st.warning(f"First place moves from **{tw}** to **{ew}**. Your priorities put {max(weights):.0%} on "
                   f"**{top.lower()}**; with equal importance that falls to {1 / len(crit):.0%}, so suppliers that are "
                   f"strong on the other criteria gain ground. The recommendation depends on what you value most.")

    # 2. slide one priority
    st.markdown("#### What if one priority changes?")
    names = [c["name"] for c in crit]
    pick = st.selectbox("Criterion", names, key="sweep_pick")
    k = names.index(pick)
    sw = E.weight_sweep(clean, crit, weights, k)
    fig = px.line(sw, x="Weight", y="Score", color="Supplier")
    fig.add_vline(x=float(weights[k]), line_dash="dot", line_color=NAVY, annotation_text="your setting")
    fig.update_layout(height=320, template="plotly_white", margin=dict(t=20, b=10), xaxis_tickformat=".0%",
                      xaxis_title=f"Weight given to {pick.lower()}", yaxis_title="Suitability score")
    st.plotly_chart(fig, width="stretch")
    pts = E.switch_points(sw)
    if pts:
        st.info(" · ".join(f"Around {x:.0%} on {pick.lower()}, the best supplier changes from {a} to {b}." for x, a, b in pts))
    else:
        st.success(f"{tw} stays the best however much weight you give to {pick.lower()}.")

    # 3. scenarios
    st.markdown("#### What if something goes wrong?")
    w1, w2, w3, w4 = st.columns(4)
    dem = w1.slider("Demand change (%)", -50, 100, 20, 5)
    dsup = w2.selectbox("Supplier delayed", ["None"] + tbl["Supplier"].tolist())
    ddays = w3.slider("Extra delay (days)", 0, 7, 2)
    excl = w4.multiselect("Supplier unavailable", tbl["Supplier"].tolist())
    delay = {dsup: ddays} if dsup != "None" and ddays > 0 else {}
    try:
        scn = E.evaluate(clean, weights, qty, m.Current_Stock, daily, m.Unit_Margin, pen, n_sims, seed,
                         demand_mult=1 + dem / 100, delay=delay, exclude=excl, criteria=crit)
    except ValueError as e:
        st.error(str(e))
        return
    b, s = tbl.set_index("Supplier"), scn["table"].set_index("Supplier")
    out = pd.DataFrame({"Rank now": b["TOPSIS_Rank"], "Rank in scenario": s["TOPSIS_Rank"],
                        "Run-out chance now %": (b["P_Stockout"] * 100).round(0),
                        "Run-out chance in scenario %": (s["P_Stockout"] * 100).round(0),
                        "Total cost now": b["Total_Risk_Cost"].round(0),
                        "Total cost in scenario": s["Total_Risk_Cost"].round(0)})
    out["Cost change"] = out["Total cost in scenario"] - out["Total cost now"]
    st.dataframe(out, width="stretch")
    if scn["topsis_winner"] != tw or scn["risk_winner"] != base["risk_winner"]:
        st.warning(f"This scenario changes the recommendation (now **{scn['topsis_winner']}**). Review before ordering.")
    else:
        st.success("The recommendation holds in this scenario.")


def tab_details(clean, crit, tbl, base, ahp_res, M, weights, daily, m):
    """Academic view: every calculation step (hidden unless the sidebar switch is on)."""
    names = [c["name"] for c in crit]
    tp = base["topsis"]
    st.markdown("### AHP")
    st.markdown("**Pairwise comparison matrix**")
    st.dataframe(pd.DataFrame(M, index=names, columns=names).round(3), width="stretch")
    st.write("Column sums:", dict(zip(names, ahp_res["col_sum"].round(3))))
    norm = pd.DataFrame(ahp_res["normalized"], index=names, columns=names).round(3)
    norm["Weight"] = ahp_res["weights"].round(3)
    st.dataframe(norm, width="stretch")
    st.latex(r"\lambda_{max}=" + f"{ahp_res['lambda_max']:.3f}" + r",\;CI=" + f"{ahp_res['CI']:.4f}" +
             r",\;RI=" + f"{ahp_res['RI']}" + r",\;CR=" + f"{ahp_res['CR']:.3f}")
    st.markdown("### TOPSIS")
    sup = tbl["Supplier"].tolist()
    fr = lambda a: pd.DataFrame(a, index=sup, columns=names).round(4)
    st.markdown("**Decision matrix**")
    st.dataframe(tbl.set_index("Supplier")[[c["col"] for c in crit]].set_axis(names, axis=1), width="stretch")
    st.markdown("**Normalized (vector)**"); st.dataframe(fr(tp["normalized"]), width="stretch")
    st.markdown("**Weighted normalized**"); st.dataframe(fr(tp["weighted"]), width="stretch")
    st.markdown("**A⁺ / A⁻**")
    st.dataframe(pd.DataFrame([tp["ideal_best"], tp["ideal_worst"]], index=["A⁺", "A⁻"], columns=names).round(4), width="stretch")
    st.markdown("**Distances, closeness, rank**")
    st.dataframe(pd.DataFrame({"D⁺": tp["d_plus"], "D⁻": tp["d_minus"], "C": tp["closeness"], "Rank": tp["rank"]},
                              index=sup).round(3), width="stretch")
    st.markdown("### Simulation by hand (one run)")
    table = S.demand_table(daily)
    st.dataframe(table[["Demand", "Days", "Probability", "Cumulative", "Interval"]], width="stretch", hide_index=True)
    mx = int(tbl["Lead_Time"].max())
    txt = st.text_input(f"Random numbers (1–100), at least {mx}", "52, 37, 82, 69, 98, 96, 33")
    try:
        rns = [int(x) for x in txt.replace(";", ",").split(",") if x.strip()]
        assert all(1 <= r <= 100 for r in rns) and len(rns) >= mx
        days, res = S.manual_run(table, rns, dict(zip(tbl["Supplier"], tbl["Lead_Time"])), m.Current_Stock, m.Unit_Margin)
        c1, c2 = st.columns([1, 2])
        c1.dataframe(days, width="stretch", hide_index=True)
        c2.dataframe(res, width="stretch", hide_index=True)
    except AssertionError:
        st.warning(f"Enter at least {mx} integers between 1 and 100.")


def page_evaluation(data, status):
    ss = st.session_state
    asof = ss.get("decision_date", D.DECISION_DATE)
    st.title("Find the best supplier")
    st.caption("Four quick steps: medicine → suppliers → what matters to you → recommendation.")

    # 1 ---------------------------------------------------------------- medicine & quantity
    st.subheader("1 · Medicine and quantity")
    order = {s: i for i, s in enumerate(STATUS_ORDER)}
    ms = status.assign(_o=status["Status"].map(order)).sort_values(["_o", "Coverage_Days"])
    ids = ms["Medicine_ID"].tolist()
    labels = {r.Medicine_ID: f"{r.Medicine_Name} — {r.Status}, " + ("no sales" if not np.isfinite(r.Coverage_Days) else f"{r.Coverage_Days:.1f} days left")
              for r in ms.itertuples()}
    if ss.get("sel_med") not in ids:
        ss["sel_med"] = "MED005" if "MED005" in ids else ids[0]
    mid = st.selectbox("Medicine", ids, format_func=labels.get, key="sel_med")
    m = status.set_index("Medicine_ID").loc[mid]
    c = st.columns(5)
    c[0].metric("Current stock", f"{m.Current_Stock:.0f}")
    c[1].metric("Daily demand", f"{m.Avg_Daily_Demand:.2f}")
    c[2].metric("Days of stock left", "∞" if not np.isfinite(m.Coverage_Days) else f"{m.Coverage_Days:.1f}",
                f"usual delivery {m.Lead_Time} d", delta_color="off")
    c[3].metric("Criticality", m.Criticality)
    c[4].metric("Profit per unit (EGP)", f"{m.Unit_Margin:.0f}")
    q1, q2 = st.columns(2)
    target = q1.number_input("How many days of stock do you want to have?", 5, 120, 30, 5, key=f"td_{mid}")
    suggested = I.suggested_order_qty(m.Avg_Daily_Demand, m.Current_Stock, m.Safety_Stock, target)
    qty = int(q2.number_input("Order quantity (units)", 1, 100000, max(1, suggested), 1, key=f"qty_{mid}_{target}",
                              help="Suggested = daily demand × target days + safety stock − current stock"))
    st.caption(f"Suggested: {m.Avg_Daily_Demand:.2f} × {target} + {m.Safety_Stock} safety − {m.Current_Stock:.0f} in stock = **{suggested}** units.")

    # 2 ---------------------------------------------------------------- suppliers
    st.subheader("2 · Suppliers")
    criteria_manager()
    crit = C.active(ss["criteria"])
    clean = supplier_section(data, mid, qty, asof, ss["criteria"])
    if clean is None:
        return

    # 3 ---------------------------------------------------------------- priorities
    st.subheader("3 · What matters to you?")
    got = importance_section(ss["criteria"])
    if got is None:
        return
    weights, M, ahp_res = got

    with st.expander("⚙️ Risk settings (optional)"):
        s1, s2, s3 = st.columns(3)
        pen = s1.slider("How costly is running out? (× profit per unit)", 1.0, 10.0,
                        PENALTY_BY_CRITICALITY.get(m.Criticality, 1.0), 0.5, key=f"pen_{mid}",
                        help="1 = only the lost profit. Preset by criticality: High 3×, Medium 2×, Low 1×.")
        n_sims = s2.select_slider("Simulation runs", [1000, 5000, 10000, 50000], value=10000)
        seed = int(s3.number_input("Random seed", 0, 99999, 42))

    daily = data["Sales"].query("Medicine_ID == @mid")["Quantity_Sold"].to_numpy()
    if len(daily) == 0:
        st.error("This medicine has no sales history, so the risk simulation cannot run.")
        return
    base = E.evaluate(clean, weights, qty, m.Current_Stock, daily, m.Unit_Margin, pen, n_sims, seed, criteria=crit)
    tbl = base["table"]

    # 4 ---------------------------------------------------------------- results
    st.subheader("4 · Recommendation")
    recommendation(base, tbl, crit, weights, m)
    tabs = ["🏆 Ranking", "📊 Side by side", "⚠️ Run-out risk & cost", "🔁 What if?"]
    if ss.get("academic"):
        tabs.append("🧮 Calculation details")
    tt = st.tabs(tabs)
    with tt[0]:
        tab_ranking(tbl, crit)
    with tt[1]:
        tab_compare(tbl, crit, weights)
    with tt[2]:
        tab_risk(tbl, base, m, n_sims)
    with tt[3]:
        tab_whatif(clean, crit, weights, qty, m, daily, pen, n_sims, seed, base)
    if ss.get("academic"):
        with tt[4]:
            tab_details(clean, crit, tbl, base, ahp_res, M, weights, daily, m)

    export = tbl.sort_values("TOPSIS_Rank")
    st.download_button("⬇️ Download the comparison (CSV)", export.to_csv(index=False).encode("utf-8-sig"),
                       file_name=f"supplier_comparison_{mid}.csv", mime="text/csv")


# ----------------------------------------------------------------------------------------
# ABOUT PAGE
# ----------------------------------------------------------------------------------------
def page_about(data, status):
    st.title("About MEDISENSE")
    st.markdown("""
**What it does.** Tells the pharmacy manager *which supplier to order from* when a medicine is about to run out.

**How it decides**
1. **Your priorities** — you say what matters (price, delivery speed, payment credit, shelf life, minimum order, or criteria you add). The system checks your answers do not contradict each other (AHP).
2. **Ranking** — suppliers are scored by how close they are to the ideal offer on your priorities (TOPSIS).
3. **Risk** — thousands of simulated deliveries estimate the chance of running out before each supplier delivers, and what that costs (Monte Carlo).
4. **Recommendation** — both views are compared. The final decision stays with you.

**Good to know**
- Everything can be changed: criteria, importance, suppliers and quotation values. New suppliers need only a quotation.
- Demand comes from past sales (no trend or seasonality). Delivery times are the quoted values.
- Cost of a lost sale = profit per unit × a factor you choose (preset by how critical the medicine is).
- The sample data is synthetic. If your workbook lacks credit days / shelf life, neutral defaults (30 days / 12 months) are used until you edit them.
- Switch on **Show calculation details** in the sidebar to see every step (for reports and teaching).
""")
    st.subheader("Data in use")
    d1, d2, d3, d4 = st.columns(4)
    d1.metric("Medicines", len(data["Medicines"]))
    d2.metric("Supplier quotations", len(data["Suppliers"]))
    d3.metric("Sales records", len(data["Sales"]))
    d4.metric("Stock batches", len(data["Inventory"]))
    if data.get("_filled_defaults"):
        st.warning(f"Columns {data['_filled_defaults']} were missing in this workbook — default values were filled in.")


# ----------------------------------------------------------------------------------------
# NAVIGATION
# ----------------------------------------------------------------------------------------
init_state()
st.sidebar.markdown("# 💊 MEDISENSE")
st.sidebar.caption("PHARMACY DECISION SUPPORT")
up = st.sidebar.file_uploader("Use your own data (Excel)", type=["xlsx"],
                              help="Sheets: Medicines, Inventory, Sales, Suppliers. Leave empty to use the sample data.")
try:
    data, status = load(up.getvalue() if up else None)
except Exception as e:  # bad upload -> fall back to sample data
    st.sidebar.error(f"Could not use this file: {e}")
    data, status = load(None)
_d = st.sidebar.date_input("Decision date", D.DECISION_DATE.date(), key="decision_date_input")
st.session_state["decision_date"] = pd.Timestamp(_d)
st.sidebar.divider()
st.sidebar.radio("MENU", ["Dashboard", "Supplier Evaluation", "About"], key="page")
st.sidebar.toggle("Show calculation details", key="academic", help="For reports and teaching: shows every AHP / TOPSIS / simulation step.")
st.sidebar.divider()
st.sidebar.caption("MEDISENSE – DSS project")

{"Dashboard": page_dashboard, "Supplier Evaluation": page_evaluation, "About": page_about}[st.session_state["page"]](data, status)
