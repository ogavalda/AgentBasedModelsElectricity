import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
import numpy as np
from pathlib import Path
file_path = (Path(__file__).parent/'output'/'output_15kWp_45kWhbat.xlsx')
# Example synthetic dataset
xls = pd.ExcelFile(file_path)
all_data = []
# Loop over sheets (each sheet = time step)
for i, sheet in enumerate(xls.sheet_names):
    df = pd.read_excel(file_path, sheet_name=sheet)

    # Expecting columns: ["Agent", "Value", "Type"]
    # If your columns are named differently, adjust here
    for _, row in df.iterrows():
        if row["PV agent"]==1:
            x=row["LCOE_res"]
        else:
            x=row["LCOE_base"]
        all_data.append({
            "Agent": row["Agent"],
            "Time": i,  # use sheet index as time step
            "Value": x,
            "Type": row["PV agent"],
        })

df_all = pd.DataFrame(all_data)
# --- Create heatmap (value over time per agent) ---
# --- Heatmap of values ---
heatmap_data = df_all.pivot(index="Agent", columns="Time", values="Value")

fig = px.imshow(
    heatmap_data,
    color_continuous_scale="Viridis",
    aspect="auto"
)

fig.update_layout(
    title="Agent Value Evolution with Types",
    xaxis_title="Time step",
    yaxis_title="Agent",
)

# --- Overlay markers for type ---
# Define discrete colors for types
type_colors = {
    0: "red",
    1: "blue",
    2: "green"
}

fig.add_trace(go.Scatter(
    x=df_all["Time"],
    y=df_all["Agent"],
    mode="markers",
    marker=dict(
        color=df_all["Type"].map(type_colors),  # map types to colors
        size=6,
        symbol="circle"
    ),
    name="Type"
))

fig.show()