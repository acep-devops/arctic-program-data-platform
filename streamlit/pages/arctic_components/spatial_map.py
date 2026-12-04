import pandas as pd
import plotly.express as px
import pydeck as pdk
import streamlit as st

TITLE_PRIORITY = (
    "subtask_name",
    "project_name",
    "program_name",
    "location",
    "community",
    "site",
    "title",
    "name",
)


def _pretty_label(col: str) -> str:
    return col.replace("_", " ").strip().title()


def _truncate(val, max_len: int = 80) -> str:
    text = str(val).strip()
    return text if len(text) <= max_len else text[: max_len - 1] + "…"


def render(spatial_df: pd.DataFrame) -> None:
    st.subheader("Project Footprint (`subtasks_spatial`)")
    if spatial_df.empty:
        st.info("No spatial records available.")
        return

    lat_col = next(
        (c for c in spatial_df.columns if c.lower() in ("lat", "latitude")), None
    )
    lon_col = next(
        (c for c in spatial_df.columns if c.lower() in ("lon", "lng", "longitude")), None
    )

    if not (lat_col and lon_col):
        st.caption(
            f"Loaded `subtasks_spatial` ({len(spatial_df)} rows), but no lat/lon columns found."
        )
        return

    map_df = spatial_df.copy()
    map_df["lat"] = pd.to_numeric(map_df[lat_col], errors="coerce")
    map_df["lon"] = pd.to_numeric(map_df[lon_col], errors="coerce")
    map_df = map_df.dropna(subset=["lat", "lon"])

    if map_df.empty:
        st.info("No valid coordinates found in `subtasks_spatial`.")
        return

    skip_cols = {
        lat_col.lower(),
        lon_col.lower(),
        "lat",
        "lon",
        "geom",
        "geometry",
        "wkt",
    }
    candidate_cols = [c for c in map_df.columns if c.lower() not in skip_cols]

    # Pick the most human-readable column as the tooltip headline
    title_col = next(
        (
            c
            for key in TITLE_PRIORITY
            for c in candidate_cols
            if key in c.lower()
        ),
        candidate_cols[0] if candidate_cols else None,
    )
    detail_cols = [c for c in candidate_cols if c != title_col][:4]

    view_mode = st.radio(
        "Map View",
        ["3D Globe", "Flat World Map"],
        horizontal=True,
        label_visibility="collapsed",
    )

    if view_mode == "3D Globe":
        def build_plotly_html(row) -> str:
            title = (
                _truncate(row[title_col], 60)
                if title_col and pd.notna(row[title_col]) and str(row[title_col]).strip()
                else "Project Location"
            )
            lines = [f"<b style='font-size:14px'>{title}</b>"]
            for col in detail_cols:
                if pd.notna(row[col]) and str(row[col]).strip():
                    lines.append(
                        f"<span style='color:#64748b'>{_pretty_label(col)}:</span> "
                        f"{_truncate(row[col])}"
                    )
            lines.append(
                f"<span style='color:#94a3b8;font-size:11px'>"
                f"{row['lat']:.3f}°N, {row['lon']:.3f}°E</span>"
            )
            return "<br>".join(lines)

        map_df["tooltip_html"] = map_df.apply(build_plotly_html, axis=1)

        fig = px.scatter_geo(
            map_df,
            lat="lat",
            lon="lon",
            custom_data=["tooltip_html"],
            projection="orthographic",
        )
        fig.update_traces(
            marker=dict(
                size=10,
                color="#0f172a",
                opacity=0.9,
                line=dict(width=1.5, color="#000000"),
            ),
            hovertemplate="%{customdata[0]}<extra></extra>",
        )
        fig.update_geos(
            projection_rotation=dict(lon=-140, lat=60),
            showland=True,
            landcolor="#f1f5f9",
            showocean=True,
            oceancolor="#dbeafe",
            showlakes=True,
            lakecolor="#dbeafe",
            showcountries=True,
            countrycolor="#cbd5e1",
            coastlinecolor="#94a3b8",
            showframe=False,
        )
        fig.update_layout(
            height=650,
            margin=dict(l=0, r=0, t=0, b=0),
            paper_bgcolor="rgba(0,0,0,0)",
            hoverlabel=dict(
                bgcolor="#ffffff",
                bordercolor="#cbd5e1",
                font=dict(
                    family="Inter, system-ui, sans-serif",
                    size=13,
                    color="#0f172a",
                ),
                align="left",
            ),
        )
        st.plotly_chart(fig, use_container_width=True)

    else:
        # Prepare clean display columns for PyDeck's HTML template
        pdk_df = map_df[["lat", "lon"]].copy()
        pdk_df["_title"] = (
            map_df[title_col].apply(
                lambda v: _truncate(v, 60)
                if pd.notna(v) and str(v).strip()
                else "Project Location"
            )
            if title_col
            else "Project Location"
        )
        pdk_df["_coords"] = map_df.apply(
            lambda r: f"{r['lat']:.3f}°N, {r['lon']:.3f}°E", axis=1
        )

        html_rows = []
        for i, col in enumerate(detail_cols):
            key = f"_f{i}"
            pdk_df[key] = map_df[col].apply(
                lambda v: _truncate(v) if pd.notna(v) and str(v).strip() else "—"
            )
            html_rows.append(
                f"<div style='margin-top:4px;'>"
                f"<span style='color:#64748b;font-weight:500;'>{_pretty_label(col)}:</span> "
                f"<span>{{{key}}}</span>"
                f"</div>"
            )

        tooltip_html = (
            "<div style='font-family:Inter,system-ui,sans-serif;max-width:280px;'>"
            "<div style='font-size:14px;font-weight:700;color:#0f172a;"
            "border-bottom:1px solid #e2e8f0;padding-bottom:6px;margin-bottom:6px;'>"
            "{_title}</div>"
            + "".join(html_rows)
            + "<div style='margin-top:8px;font-size:11px;color:#94a3b8;'>{_coords}</div>"
            "</div>"
        )

        layer = pdk.Layer(
            "ScatterplotLayer",
            data=pdk_df,
            get_position="[lon, lat]",
            get_fill_color="[239, 68, 68, 215]",
            get_line_color="[255, 255, 255, 255]",
            stroked=True,
            line_width_min_pixels=1.5,
            get_radius=12000,
            radius_min_pixels=7,
            radius_max_pixels=18,
            pickable=True,
            auto_highlight=True,
            highlight_color=[29, 78, 216, 230],  # Turns blue on hover
        )
        view_state = pdk.ViewState(
            latitude=20,
            longitude=0,
            zoom=1,
        )
        st.pydeck_chart(
            pdk.Deck(
                map_provider="carto",
                map_style="light",
                layers=[layer],
                initial_view_state=view_state,
                tooltip={
                    "html": tooltip_html,
                    "style": {
                        "backgroundColor": "#ffffff",
                        "color": "#1e293b",
                        "fontSize": "13px",
                        "border": "1px solid #cbd5e1",
                        "borderRadius": "8px",
                        "padding": "10px 12px",
                        "boxShadow": "0 4px 12px rgba(15, 23, 42, 0.12)",
                    },
                },
            ),
            height=650,
        )
