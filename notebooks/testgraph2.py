import numpy as np
import pandas as pd
import openpyxl
import seaborn as sns

# Path to your Excel file
excel_file = r'/output/output_15kWp_45kWhbat.xlsx'  # Replace with your file path

# Read all sheets into a dictionary of DataFrames
all_sheets = pd.read_excel(excel_file, sheet_name=None)

# Initialize an empty list to store DataFrames
data_frames = []

# Loop through each sheet, read it, and add a timestamp
for sheet_name, df in all_sheets.items():
    # Extract the numeric part of the sheet name (e.g., "Sheet1" -> 1)
    time_step = int(sheet_name.replace("Sheet_name_", ""))

    # Add a timestamp column
    df['time_step'] = time_step

    # Append the DataFrame to the list
    data_frames.append(df)

import re


# Merge all DataFrames into a single DataFrame
merged_data = pd.concat(data_frames, ignore_index=True)
merged_data[['x', 'y']] = merged_data['Position'].str.extract(r"\((\d+),\s*(\d+)\)").astype(int)
initial =merged_data
merged_data=merged_data.drop(columns=["Agent","LCOE_res","LCOE_base","Payback","Payback expected","Position",
                                      "cumulative","investment","operation"])
import matplotlib.pyplot as plt
import matplotlib.animation as animation
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.animation as animation

import pandas as pd
import matplotlib.pyplot as plt

# Color map
color_map = {
    0: 'red',
    1: 'blue'
}

# Number of unique time steps
num_time_steps = merged_data['time_step'].nunique()

# Loop through each time step and plot individually
# for i in range(num_time_steps):
#     # Filter data for the current time step
#     current_data = merged_data[merged_data['time_step'] == i + 1]
#     x_values = current_data['x']
#     y_values = current_data['y']
#     colors = current_data['PV agent'].map(color_map)
#
#     # Create a new figure for each time step
#     plt.figure(figsize=(8, 8))  # Adjust figure size as needed
#
#     # Plot the scatter plot
#     plt.scatter(x_values, y_values, c=colors, s=100)
#     plt.xlabel('X Values')
#     plt.ylabel('Y Values')
#     plt.title(f'Time Step {i + 1}')
#     plt.xlim(-1, 6)  # Adjust based on your data
#     plt.ylim(-1, 6)  # Adjust based on your data
#
#     # Add a legend for the colors
#     legend_elements = [plt.Line2D([0], [0], marker='o', color='w', markerfacecolor='red', markersize=10, label='0'),
#                        plt.Line2D([0], [0], marker='o', color='w', markerfacecolor='blue', markersize=10, label='1')]
#     plt.legend(handles=legend_elements, loc='upper right')
#
#     # Save the plot as an image file
#     plt.savefig(f'time_step_{i + 1}.png', dpi=300, bbox_inches='tight')
#
#     # Pause to display the plot
#     plt.pause(2)  # Adjust the pause duration (in seconds) as needed
#
# # Keep the last plot window open
# plt.show()
initial = initial.rename(columns={"Unnamed: 0":"Agent"})
initial = initial.drop(columns=["Payback","Position","PV agent","x","y","cumulative",
                                "investment","operation","LCOE_res","LCOE_base"])
for i in range(1,20):
    # Filter data for the current time step
    current_data = initial[initial['Agent'] == i + 1]
    x_values = current_data['time_step']
    y_values = current_data['Payback expected']
    #plt.ylim(10, 26)  # Adjust based on your data
    # Plot the scatter plot
    plt.plot(x_values, y_values)
plt.show()

    # Add a legend for the colors
    # legend_elements = [plt.Line2D([0], [0], marker='o', color='w', markerfacecolor='red', markersize=10, label='0'),
    #                    plt.Line2D([0], [0], marker='o', color='w', markerfacecolor='blue', markersize=10, label='1')]
    # plt.legend(handles=legend_elements, loc='upper right')

# Keep the last plot window open
# plt.show()
# initial = initial.rename(columns={"Unnamed: 0":"Agent"})
# initial = initial.drop(columns=["Unnamed: 0","Payback","Payback expected","Position","PV agent","x","y","cumulative",
#                                 "investment","operation"])
# df_melted = initial.melt(id_vars="time_step", var_name="Series", value_name="Value")
#
# ax = sns.boxplot(x="time_step", y="Value", hue="Series", data=df_melted)
# plt.xlabel('Year after beginning of transition')
# plt.ylabel('LCOE for the different agents (eur/kWh)')
# plt.show()