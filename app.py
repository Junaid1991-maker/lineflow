"""LineFlow: the page. All the maths is in balancing.py."""
import altair as alt
import pandas as pd
import streamlit as st

from balancing import analyse, clean_line, sample_line, suggest, suggestion_text

BLUE, RED, INK = "#7d97ee", "#d9480f", "#10131a"

st.set_page_config(page_title="LineFlow", page_icon=":material/bar_chart:", layout="wide")


def load(line, before=None):
    """Put a line in the table. A new version number makes the table redraw."""
    st.session_state.line = line
    st.session_state.before = before
    st.session_state.version = st.session_state.get("version", 0) + 1


if "line" not in st.session_state:
    load(sample_line())

st.title("LineFlow")
st.write("Find the bottleneck on a sewing line, and see which operator move would balance it better.")
st.info("Demo uses simulated data. Cycle times are assumed, not a time study.", icon=":material/info:")

a, b, c = st.columns([1, 1, 1], vertical_alignment="bottom")
shift_min = a.number_input("Shift time available (minutes)", min_value=1, value=480, step=30)
target = b.number_input("Target daily output (pieces, 0 for none)", min_value=0, value=800, step=50)
c.button("Reset to sample line", on_click=lambda: load(sample_line()), width="stretch")

results = st.container()  # filled in below, once the table has been read
left, right = st.columns([5, 6], gap="large")

with left:
    st.subheader("Operations")
    st.caption("Click a cell to change it. Add a row at the bottom; tick a row to delete it.")
    table = st.data_editor(
        st.session_state.line,
        key=f"table_{st.session_state.version}",
        num_rows="dynamic",
        hide_index=True,
        width="stretch",
        height=670,
        column_config={
            "operation": st.column_config.TextColumn("Operation", width="medium"),
            "cycle_sec": st.column_config.NumberColumn("Cycle time (s)", min_value=0.1, format="%g"),
            "operators": st.column_config.NumberColumn("Operators", min_value=1, step=1),
        },
    )

line, problems = clean_line(table)
if line.empty:
    problems = ["Add at least one operation to the table."]
if problems:
    results.warning("Please fix these rows:\n\n" + "\n".join(f"- {p}" for p in problems))
    st.stop()

now = analyse(line, shift_min, target)
advice = suggest(line, shift_min, target)
before_line = st.session_state.before
before = None if before_line is None else analyse(before_line, shift_min, target)


def change(key, digits, unit=""):
    """Difference from the line as it was before the first applied move."""
    if before is None:
        return None
    return f"{now[key] - before[key]:+,.{digits}f}{unit} vs before"


with results:
    m = st.columns(5)
    m[0].metric("Line efficiency", f"{now['efficiency']:.1f}%", change("efficiency", 1, " pts"))
    m[1].metric("Daily output", f"{now['output']:,} pcs", change("output", 0, " pcs"))
    m[2].metric("Bottleneck time", f"{now['bottleneck_sec']:.1f} s",
                change("bottleneck_sec", 1, " s"), delta_color="inverse")
    m[3].metric("Balance delay", f"{now['balance_delay']:.1f}%",
                change("balance_delay", 1, " pts"), delta_color="inverse")
    m[4].metric("Takt time", f"{now['takt_sec']:.1f} s" if now["takt_sec"] else "No target")

    names = ", ".join(line["operation"][i] for i in now["bottlenecks"])
    facts = f"**Bottleneck: {names}.** {len(line)} operations, {now['operators']} operators, {now['work_sec']:g} s of work per piece."
    if now["takt_sec"]:
        gap = now["output"] - target
        facts += f" The line {'meets' if gap >= 0 else 'misses'} the target of {target:,}" + (
            "." if gap >= 0 else f" by {-gap:,} pieces.")
        facts += f" In theory, at least {now['min_operators']} operators are needed for that target."
    st.markdown(facts)

    with st.container(border=True):
        st.markdown("**Rebalance suggestion**")
        st.write(suggestion_text(line, advice))
        if advice["kind"] == "move":
            st.caption("Check machine type and operator skill before moving anyone. The engineer decides.")
            st.button("Try this move", type="primary", on_click=load, args=(advice["line"], line if before_line is None else before_line))

with right:
    st.subheader("Effective cycle time per operation")
    st.caption("Cycle time ÷ operators, in seconds. The longest bar sets the pace of the line.")
    chart_data = pd.DataFrame({
        "Operation": [f"{i + 1}. {n}" for i, n in enumerate(line["operation"])],
        "Effective time (s)": now["times"],
        "Cycle time (s)": line["cycle_sec"],
        "Operators": line["operators"],
        "Bottleneck": [i in now["bottlenecks"] for i in line.index],
    })
    base = alt.Chart(chart_data).encode(
        y=alt.Y("Operation:N", sort=None, title=None, axis=alt.Axis(labelLimit=230, ticks=False, domain=False)),
        x=alt.X("Effective time (s):Q", title="Seconds per piece",
                scale=alt.Scale(domainMin=0, domainMax=max(now["bottleneck_sec"], now["takt_sec"] or 0) * 1.12)),
    )
    bars = base.mark_bar(cornerRadiusEnd=4, height={"band": 0.7}).encode(
        color=alt.condition("datum.Bottleneck", alt.value(RED), alt.value(BLUE)),
        tooltip=["Operation", alt.Tooltip("Effective time (s):Q", format=".1f"), "Cycle time (s)", "Operators"],
    )
    labels = base.mark_text(align="right", dx=-6).encode(
        text=alt.Text("Effective time (s):Q", format=".1f"),
        color=alt.condition("datum.Bottleneck", alt.value("white"), alt.value(INK)),
    )
    layers = bars + labels
    key = ":red[■] Bottleneck"
    if now["takt_sec"]:
        rule = alt.Chart(pd.DataFrame({"x": [now["takt_sec"]]})).mark_rule(
            color=INK, strokeWidth=2, strokeDash=[6, 4]).encode(x="x:Q")
        layers = bars + labels + rule
        key += f" · ┆ Takt time, {now['takt_sec']:.1f} s. Bars past this line are too slow for the target."
    st.altair_chart(layers.properties(height=max(200, 34 * len(line))), width="stretch")
    st.caption(key)

with st.expander("How the numbers are calculated"):
    st.markdown("""
| Result | Formula |
|---|---|
| Effective cycle time | cycle time ÷ operators |
| Bottleneck | the operation with the highest effective cycle time |
| Daily output | shift seconds ÷ bottleneck time, rounded down |
| Takt time | shift seconds ÷ target output |
| Line efficiency | total cycle time ÷ (total operators × bottleneck time) × 100 |
| Balance delay | 100 − line efficiency |
| Minimum operators | total cycle time ÷ takt time, rounded up |

Not modelled: machine types, operator skill, absence, breakdowns and rework.
""")
