import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap

# Define the maximum available land units
MAX_LAND_UNITS = 20

# Crop data
data = {
    "Crop": ["Wheat", "Corn", "Rice", "Soy"],
    "Units to Plant": [4, 6, 5, 8],
    "Start Month": ["March", "April", "May", "June"],
    "End Month": ["May", "July", "August", "October"]
}

# Convert data to DataFrame
df = pd.DataFrame(data)

# Map month names to indices (0-based)
month_mapping = {
    "January": 0, "February": 1, "March": 2, "April": 3, "May": 4,
    "June": 5, "July": 6, "August": 7, "September": 8, "October": 9,
    "November": 10, "December": 11
}

df["Start Month"] = df["Start Month"].map(month_mapping)
df["End Month"] = df["End Month"].map(month_mapping)

# Create crop-to-index mapping for color representation
crop_to_index = {crop: i + 1 for i, crop in enumerate(df["Crop"])}
index_to_crop = {i + 1: crop for i, crop in enumerate(df["Crop"])}
cmap = ListedColormap(["white", "yellow", "blue", "green", "red"])

# Initialize land usage matrix
land_matrix = np.zeros((12, MAX_LAND_UNITS), dtype=int)
unassigned_crops = []  # List to track unassigned units

# Assign crops to the land matrix
for _, row in df.iterrows():
    crop = row["Crop"]
    crop_index = crop_to_index[crop]
    units_to_plant = row["Units to Plant"]
    start_month = row["Start Month"]
    end_month = row["End Month"]

    # Debug: Display current crop being processed
    print(f"Processing crop: {crop}, Units to Plant: {units_to_plant}, Months: {start_month} to {end_month}")

    # Iterate over months and allocate land units
    month=0
    initial_place=0
    available_spaces_prev = np.zeros(MAX_LAND_UNITS)
    for month in range(start_month, end_month + 1):
        # Find unoccupied land units
        if len(available_spaces_prev)==0:
            x=0
        elif available_spaces_prev[0] == 0:
            available_spaces = np.where(land_matrix[month, :] == 0)[0]
        else:
            available_spaces = available_spaces_prev
        if available_spaces[0] != 0:
            initial_place=available_spaces[0]
        print(month)
        units_assigned = min(len(available_spaces), units_to_plant)

        for i in range(initial_place,units_assigned):
            land_matrix[month, available_spaces[i]] = crop_index

        available_spaces_prev = available_spaces
    # If units remain unassigned, log them
    if units_to_plant > 0:
        unassigned_crops.append((crop, units_to_plant))
        print(f"Warning: Could not assign {units_to_plant} units of {crop} due to lack of space.")

# Debug: Show the final land usage matrix
print("Final Land Matrix:")
print(land_matrix)

# # Visualize the land usage matrix
# fig, ax = plt.subplots(figsize=(10, 6))
# cax = ax.imshow(land_matrix, aspect="auto", cmap=cmap, interpolation="nearest")
#
# # Add month and column labels
# months = list(month_mapping.keys())
# ax.set_yticks(range(12))
# ax.set_yticklabels(months)
# ax.set_xticks(range(MAX_LAND_UNITS))
# ax.set_xticklabels(range(1, MAX_LAND_UNITS + 1))
#
# # Add a color legend for crops
# color_legend = [plt.Line2D([0], [0], color=cmap(i), lw=4) for i in range(1, len(crop_to_index) + 1)]
# ax.legend(color_legend, index_to_crop.values(), loc="upper left", bbox_to_anchor=(1, 1))
#
# # Titles and labels
# ax.set_title("Land Usage by Month (Color-Coded by Crop)")
# ax.set_xlabel("Land Units")
# ax.set_ylabel("Months")
#
# plt.tight_layout()
# plt.show()

import plotly.graph_objects as go
import numpy as np

# Example input data (replace these with your actual values)
months = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
cmap = 'Viridis'  # Colormap for heatmap

# Reverse the order of months to start with January at the top
months_reordered = months[::-1]

# Create the heatmap
heatmap = go.Heatmap(
    z=land_matrix,
    x=list(range(1, MAX_LAND_UNITS + 1)),
    y=months_reordered,
    colorscale=cmap,
    colorbar=dict(title="Crop Index")
)

# Create the figure
fig = go.Figure(data=[heatmap])

# Add title and axis labels
fig.update_layout(
    title="Land Usage by Month (Color-Coded by Crop)",
    xaxis=dict(title="Land Units", tickmode="linear", tick0=1, dtick=1),
    yaxis=dict(title="Months", tickmode="array", tickvals=list(range(12)), ticktext=months_reordered),
)

# Add a color legend for crops
for index, crop in crop_to_index.items():
    fig.add_trace(
        go.Scatter(
            x=[None],
            y=[None],
            mode="markers",
            # marker=dict(size=10, color=f'rgba({255 - index * 40}, {index * 50}, {150 + index * 20}, 1)'),
            name=crop
        )
    )

# Show the figure
fig.show()
