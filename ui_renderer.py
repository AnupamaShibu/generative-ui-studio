"""
ui_renderer.py
Maps each JSON component spec → Streamlit widgets.
Called after the LLM response is fully parsed.
"""

from __future__ import annotations
from typing import List, Dict, Any

import streamlit as st


def render_components(components: List[Dict[str, Any]]) -> None:
    """Top-level renderer — iterates over component list."""
    st.markdown("---")
    for comp in components:
        _render_one(comp)


# ── dispatcher ────────────────────────────────────────────────────────────────

def _render_one(c: Dict[str, Any]) -> None:
    t = c.get("type", "unknown")
    dispatch = {
        "heading":       _heading,
        "text":          _text,
        "metric":        _metric,
        "metrics_row":   _metrics_row,
        "bar_chart":     _bar_chart,
        "line_chart":    _line_chart,
        "pie_chart":     _pie_chart,
        "table":         _table,
        "alert":         _alert,
        "code_block":    _code_block,
        "progress_bars": _progress_bars,
        "image_analysis":_image_analysis,
        "form":          _form,
        "divider":       _divider,
        "error":         _error,
    }
    fn = dispatch.get(t, _unknown)
    fn(c)


# ── individual renderers ──────────────────────────────────────────────────────

def _heading(c: dict) -> None:
    level = int(c.get("level", 2))
    text  = c.get("text", "")
    hashes = "#" * max(1, min(level, 6))
    st.markdown(f"{hashes} {text}")


def _text(c: dict) -> None:
    content = c.get("content", "")
    # Convert literal \n to real newlines
    content = content.replace("\\n", "\n")
    st.markdown(
        f'<div class="component-card"><p style="margin:0;line-height:1.7">{content}</p></div>',
        unsafe_allow_html=True,
    )


def _metric(c: dict) -> None:
    label = c.get("label", "")
    value = str(c.get("value", ""))
    delta = c.get("delta")
    col   = st.columns(1)[0]
    with col:
        st.metric(label=label, value=value, delta=delta)


def _metrics_row(c: dict) -> None:
    items = c.get("items", [])
    if not items:
        return
    cols = st.columns(len(items))
    for col, item in zip(cols, items):
        with col:
            st.metric(
                label=item.get("label", ""),
                value=str(item.get("value", "")),
                delta=item.get("delta"),
            )


def _bar_chart(c: dict) -> None:
    import plotly.graph_objects as go

    data   = c.get("data", [])
    title  = c.get("title", "")
    x_lbl  = c.get("x_label", "")
    y_lbl  = c.get("y_label", "")

    labels = [d.get("label", "") for d in data]
    values = [_to_num(d.get("value", 0)) for d in data]

    fig = go.Figure(go.Bar(
        x=labels, y=values,
        marker_color="#ff5c00",
        marker_line_color="#0d0d0d",
        marker_line_width=1.5,
    ))
    fig.update_layout(
        title=title,
        xaxis_title=x_lbl,
        yaxis_title=y_lbl,
        plot_bgcolor="#f5f4f0",
        paper_bgcolor="#ffffff",
        font=dict(family="DM Sans"),
        title_font=dict(family="Space Mono", size=14),
        margin=dict(l=40, r=20, t=50, b=40),
    )
    st.plotly_chart(fig, use_container_width=True)


def _line_chart(c: dict) -> None:
    import plotly.graph_objects as go

    series = c.get("series", [])
    title  = c.get("title", "")
    x_lbl  = c.get("x_label", "")
    y_lbl  = c.get("y_label", "")

    COLORS = ["#ff5c00", "#0d0d0d", "#6c63ff", "#00bcd4", "#e91e63"]
    fig    = go.Figure()

    for i, s in enumerate(series):
        pts = s.get("points", [])
        fig.add_trace(go.Scatter(
            x=[p.get("x") for p in pts],
            y=[_to_num(p.get("y", 0)) for p in pts],
            mode="lines+markers",
            name=s.get("name", f"Series {i+1}"),
            line=dict(color=COLORS[i % len(COLORS)], width=2.5),
            marker=dict(size=7),
        ))

    fig.update_layout(
        title=title,
        xaxis_title=x_lbl,
        yaxis_title=y_lbl,
        plot_bgcolor="#f5f4f0",
        paper_bgcolor="#ffffff",
        font=dict(family="DM Sans"),
        title_font=dict(family="Space Mono", size=14),
        legend=dict(bgcolor="rgba(0,0,0,0)"),
        margin=dict(l=40, r=20, t=50, b=40),
    )
    st.plotly_chart(fig, use_container_width=True)


def _pie_chart(c: dict) -> None:
    import plotly.graph_objects as go

    data  = c.get("data", [])
    title = c.get("title", "")
    labels = [d.get("label", "") for d in data]
    values = [_to_num(d.get("value", 0)) for d in data]

    PALETTE = ["#ff5c00","#0d0d0d","#6c63ff","#00bcd4","#e91e63","#8bc34a","#ffc107"]

    fig = go.Figure(go.Pie(
        labels=labels,
        values=values,
        hole=0.38,
        marker=dict(colors=PALETTE[:len(labels)], line=dict(color="#f5f4f0", width=2)),
        textfont=dict(family="DM Sans"),
    ))
    fig.update_layout(
        title=title,
        paper_bgcolor="#ffffff",
        font=dict(family="DM Sans"),
        title_font=dict(family="Space Mono", size=14),
        margin=dict(l=20, r=20, t=50, b=20),
    )
    st.plotly_chart(fig, use_container_width=True)


def _table(c: dict) -> None:
    import pandas as pd

    columns = c.get("columns", [])
    rows    = c.get("rows", [])
    title   = c.get("title", "")

    if title:
        st.markdown(f"**{title}**")

    if not columns and not rows:
        st.info("Empty table.")
        return

    try:
        df = pd.DataFrame(rows, columns=columns if columns else None)
        st.dataframe(df, use_container_width=True)
    except Exception as e:
        st.warning(f"Could not render table: {e}")
        st.json({"columns": columns, "rows": rows[:5]})


def _alert(c: dict) -> None:
    level   = c.get("level", "info")
    message = c.get("message", "")
    fn_map  = {
        "info":    st.info,
        "success": st.success,
        "warning": st.warning,
        "error":   st.error,
    }
    fn_map.get(level, st.info)(message)


def _code_block(c: dict) -> None:
    lang = c.get("language", "python")
    code = c.get("code", "")
    st.code(code, language=lang)


def _progress_bars(c: dict) -> None:
    title = c.get("title", "")
    items = c.get("items", [])

    if title:
        st.markdown(f"**{title}**")

    for item in items:
        label = item.get("label", "")
        val   = float(item.get("value", 0))
        val   = max(0.0, min(1.0, val))
        pct   = int(val * 100)
        st.markdown(
            f"""
            <div style="margin-bottom:0.6rem;">
              <div style="font-size:0.8rem;font-family:'DM Sans';margin-bottom:2px;">
                {label} <span style="float:right;color:#888">{pct}%</span>
              </div>
              <div style="background:#e0e0e0;border-radius:3px;height:8px;">
                <div style="background:#ff5c00;width:{pct}%;height:8px;border-radius:3px;
                            transition:width 0.4s ease;"></div>
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )


def _image_analysis(c: dict) -> None:
    summary  = c.get("summary", "")
    tags     = c.get("tags", [])
    insights = c.get("insights", [])

    tag_html = " ".join(
        f'<span style="background:#0d0d0d;color:#f5f4f0;border-radius:4px;'
        f'font-size:0.72rem;font-family:Space Mono,monospace;padding:2px 8px;margin:2px;">'
        f'{t}</span>'
        for t in tags
    )

    insights_html = ""
    for ins in insights:
        insights_html += (
            f'<li style="margin-bottom:0.4rem;line-height:1.5;">{ins}</li>'
        )

    st.markdown(
        f"""
        <div class="component-card">
          <h4>🖼 Image Analysis</h4>
          <p style="margin-bottom:0.8rem;line-height:1.6">{summary}</p>
          <div style="margin-bottom:0.8rem">{tag_html}</div>
          {"<ul style='margin:0;padding-left:1.2rem;'>" + insights_html + "</ul>" if insights else ""}
        </div>
        """,
        unsafe_allow_html=True,
    )


def _form(c: dict) -> None:
    title  = c.get("title", "Form")
    fields = c.get("fields", [])

    with st.expander(f"📋 {title}", expanded=True):
        values = {}
        for field in fields:
            name       = field.get("name", "field")
            label      = field.get("label", name)
            input_type = field.get("input_type", "text")
            options    = field.get("options", [])

            if input_type == "text":
                values[name] = st.text_input(label, key=f"form_{name}")
            elif input_type == "number":
                values[name] = st.number_input(label, key=f"form_{name}")
            elif input_type == "select" and options:
                values[name] = st.selectbox(label, options, key=f"form_{name}")
            elif input_type == "checkbox":
                values[name] = st.checkbox(label, key=f"form_{name}")
            else:
                values[name] = st.text_input(label, key=f"form_{name}")

        if st.button("Submit", key=f"form_submit_{title}"):
            st.success(f"Form submitted: {values}")


def _divider(_: dict) -> None:
    st.markdown("---")


def _error(c: dict) -> None:
    st.error(c.get("message", "Unknown error"))
    raw = c.get("raw", "")
    if raw:
        with st.expander("Raw response"):
            st.text(raw[:3000])


def _unknown(c: dict) -> None:
    st.warning(f"Unknown component type: `{c.get('type')}`")
    st.json(c)


# ── utils ─────────────────────────────────────────────────────────────────────

def _to_num(v: Any) -> float:
    try:
        return float(str(v).replace(",", "").replace("%", ""))
    except (ValueError, TypeError):
        return 0.0
