"""
Duck curve module for Energy Communities
SPDX - License - Identifier: LGPL - 3.0 - or -later
Copyright © 2024 Oriol Gavaldà
Project Coder Oriol Gavaldà oriol.gavalda@concordia.ca
"""

from pathlib import Path
from Agentstructure.Classes import *
import pandas as pd

def Duckcurve (demand, electricity_price):
    summary = demand.groupby(demand.index.date).max()
    summary = summary.reset_index()
    demand2 = demand.reset_index()
    summary['index'] = pd.to_datetime(summary['index'])
    demand2['date'] = demand2['index'].dt.date
    demand2['hour'] = demand2['index'].dt.strftime('%H:%M')
    demand2['date'] = pd.to_datetime(demand2['date'])
    df_merged = (pd.merge(demand2, summary, left_on='date', right_on='index', how='left'))
    df_merged.index = df_merged['index_x']
    df_merged = df_merged[['0_x', '0_y']]
    df_factor = df_merged['0_x'] / df_merged['0_y']
    df_factor[(df_factor.dt.hour >= 10) or (df_factor.dt.hour < 17)] = df_factor
    df_factor[(df_factor.dt.hour < 10) or (df_factor.dt.hour > 17)] = 1