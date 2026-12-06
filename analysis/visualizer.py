from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.animation as animation
import numpy as np
import pandas as pd
import plotly.express as px


def generate_all_visualizations(df: pd.DataFrame, stats: dict, out_dir: str = "outputs") -> dict:
    """Stage 6 & 8: Produce 3 static PNG plots and 2 playable HTML animations."""
    static_dir = Path(out_dir) / "static"
    anim_dir = Path(out_dir) / "animations"
    static_dir.mkdir(parents=True, exist_ok=True)
    anim_dir.mkdir(parents=True, exist_ok=True)

    # --- STATIC 1: ET0 Distribution Histogram ---
    fig, ax = plt.subplots(figsize=(8, 4.5), dpi=150)
    ax.hist(df["et0_mm"], bins=28, color="#2e7d32", edgecolor="white", alpha=0.85)
    mean_v = stats["overall"]["et0_mm"]["mean"]
    med_v = stats["overall"]["et0_mm"]["median"]
    ax.axvline(mean_v, color="#d84315", linestyle="--", linewidth=2, label=f"Mean: {mean_v} mm/day")
    ax.axvline(med_v, color="#1565c0", linestyle="-.", linewidth=2, label=f"Median: {med_v} mm/day")
    ax.set_title("Daily Reference Evapotranspiration (ET₀) Distribution (n = {})".format(len(df)))
    ax.set_xlabel("Reference Evapotranspiration, ET₀ (mm/day)")
    ax.set_ylabel("Observation Count (Days)")
    ax.legend()
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    fig1_path = static_dir / "fig1_et0_dist.png"
    fig.savefig(fig1_path)
    plt.close(fig)

    # --- STATIC 2: Seasonal Comparison Boxplot ---
    fig, ax = plt.subplots(figsize=(7.5, 4.5), dpi=150)
    dry_vals = df.loc[df["season"] == "Dry Season", "et0_mm"]
    wet_vals = df.loc[df["season"] == "Wet Season", "et0_mm"]
    bp = ax.boxplot(
        [dry_vals, wet_vals],
        tick_labels=[f"Dry Season\n(n={len(dry_vals)})", f"Wet Season\n(n={len(wet_vals)})"],
        patch_artist=True,
        boxprops=dict(facecolor="#a5d6a7", color="#1b5e20"),
        medianprops=dict(color="#b71c1c", linewidth=2),
    )
    bp["boxes"][1].set_facecolor("#81d4fa")
    ax.set_title("Seasonal Comparison of Daily ET₀ Rates")
    ax.set_ylabel("Reference Evapotranspiration, ET₀ (mm/day)")
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    fig2_path = static_dir / "fig2_seasonal_box.png"
    fig.savefig(fig2_path)
    plt.close(fig)

    # --- STATIC 3: Solar Radiation vs ET0 Scatter Plot ---
    fig, ax = plt.subplots(figsize=(8, 4.5), dpi=150)
    for season_name, color in [("Dry Season", "#ef6c00"), ("Wet Season", "#0277bd")]:
        sub = df[df["season"] == season_name]
        ax.scatter(sub["solar_rad_mj"], sub["et0_mm"], label=season_name, alpha=0.65, s=22, color=color)

    m, b = np.polyfit(df["solar_rad_mj"], df["et0_mm"], 1)
    x_line = np.linspace(df["solar_rad_mj"].min(), df["solar_rad_mj"].max(), 100)
    r_val = stats["correlations"]["et0_vs_solar_rad"]
    ax.plot(x_line, m * x_line + b, color="#212121", linewidth=2, label=f"Linear Fit (r = {r_val})")
    ax.set_title("Solar Radiation vs. Reference Evapotranspiration (ET₀)")
    ax.set_xlabel("Solar Radiation (MJ/m²/day)")
    ax.set_ylabel("Reference Evapotranspiration, ET₀ (mm/day)")
    ax.legend()
    ax.grid(True, alpha=0.25)
    fig.tight_layout()
    fig3_path = static_dir / "fig3_rad_scatter.png"
    fig.savefig(fig3_path)
    plt.close(fig)

    # --- ANIMATION 1: Plotly Monthly Progression with Play/Pause Controls ---
    df["year_month"] = df["date"].dt.to_period("M").astype(str)
    df["day_of_month"] = df["date"].dt.day
    fig_plotly = px.scatter(
        df,
        x="day_of_month",
        y="et0_mm",
        animation_frame="year_month",
        color="season",
        color_discrete_map={"Dry Season": "#ef6c00", "Wet Season": "#0277bd"},
        range_x=[1, 31],
        range_y=[0, max(10.0, float(df["et0_mm"].max()) * 1.1)],
        labels={
            "day_of_month": "Day of Month",
            "et0_mm": "ET₀ (mm/day)",
            "year_month": "Year-Month Frame",
            "season": "Season",
        },
        title="Monthly Progression of Daily Evapotranspiration (ET₀)",
    )
    anim1_path = anim_dir / "anim1_et0_timeline.html"
    fig_plotly.write_html(str(anim1_path), include_plotlyjs="cdn", full_html=True)

    # --- ANIMATION 2: Matplotlib JSHTML Calendar-Month Regime Shift (Play/Pause Included) ---
    fig_m, ax_m = plt.subplots(figsize=(7.5, 4.5), dpi=120)
    month_names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    rh_min, rh_max = float(df["rel_humidity_pct"].min()) - 2, float(df["rel_humidity_pct"].max()) + 2
    et_max = float(df["et0_mm"].max()) * 1.1

    def update_month(frame_idx):
        ax_m.clear()
        m_num = frame_idx + 1
        sub = df[df["month"] == m_num]
        color = "#ef6c00" if m_num in [11, 12, 1, 2, 3, 4] else "#0277bd"
        ax_m.scatter(sub["rel_humidity_pct"], sub["et0_mm"], color=color, alpha=0.75, s=35)
        ax_m.set_xlim(rh_min, rh_max)
        ax_m.set_ylim(0, et_max)
        ax_m.set_title(f"ET₀ vs. Relative Humidity — Month: {month_names[frame_idx]} (n={len(sub)})")
        ax_m.set_xlabel("Relative Humidity (%)")
        ax_m.set_ylabel("Reference Evapotranspiration, ET₀ (mm/day)")
        ax_m.grid(True, alpha=0.25)

    ani = animation.FuncAnimation(fig_m, update_month, frames=12, interval=700, repeat=True)
    anim2_path = anim_dir / "anim2_monthly_regime.html"
    anim2_path.write_text(ani.to_jshtml(), encoding="utf-8")
    plt.close(fig_m)

    return {
        "static": ["fig1_et0_dist.png", "fig2_seasonal_box.png", "fig3_rad_scatter.png"],
        "animations": ["anim1_et0_timeline.html", "anim2_monthly_regime.html"],
    }