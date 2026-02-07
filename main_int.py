"""
Prioritize the measures per building. Should also be applied to public space
SPDX - License - Identifier: LGPL - 3.0 - or -later
Copyright © 2025 Oriol Gavaldà
Project Coder Oriol Gavalda oriol.gavalda@concordia.ca
"""
import os
from re import I
import pandas as pd
from Integrated_code import Mercat
from pathlib import Path
import plotly.express as px

file_path = (Path(__file__).parent/'output'/'output.xlsx')
file_path2 = (Path(__file__).parent/'output'/'preuelectric.csv')
file_path3 = (Path(__file__).parent/'output'/'grid2load.csv')
file_path4 = (Path(__file__).parent/'output'/'CO2.csv')
file_path5 = (Path(__file__).parent/'output'/'scenario_metrics.csv')

results_agents= {}
LCOE_res_cons = pd.DataFrame()
LCOE_res_base = pd.DataFrame()
Payback_complete = pd.DataFrame()
Payback_expected = pd.DataFrame()
total_factor = pd.DataFrame()
riquesa = pd.DataFrame()
risk_aversion = pd.DataFrame()
PV = pd.DataFrame()
CO2 = pd.Series()
CO2_base = pd.Series()
PVtot = pd.Series()
Horarigrid2load= pd.DataFrame()
Horaripreuelectric = pd.DataFrame()
pvnum2=0
"""Per-scenario KPIs container (requested: curtailment, pvnum, pvco2, pvco2base)"""
scenario_metrics = []

# Optional performance controls via environment variables (do not change defaults)
# EC_ITERATIONS: override number of iterations (default: 30 => range(1,30))
# EC_SKIP_IO: if '1', skip writing Excel/CSV during the run (default: 0)
# EC_WRITE_EVERY: write per-iteration Excel sheet every N iterations; 0 disables (default: 0)
_iter_env = os.getenv('EC_ITERATIONS')
try:
    ITERATIONS = int(_iter_env) if _iter_env is not None else 40
except ValueError:
    ITERATIONS = 40
EC_SKIP_IO = os.getenv('EC_SKIP_IO', '0') == '1'
_write_every_env = os.getenv('EC_WRITE_EVERY')
try:
    WRITE_EVERY = int(_write_every_env) if _write_every_env is not None else 0
except ValueError:
    WRITE_EVERY = 0

# Optional deterministic seeding for reproducibility across tools/runs
_seed_env = os.getenv('EC_RANDOM_SEED')
try:
    EC_RANDOM_SEED = int(_seed_env) if _seed_env is not None else None
except ValueError:
    EC_RANDOM_SEED = None
if EC_RANDOM_SEED is not None:
    try:
        import random as _py_random
        import numpy as _np
        _py_random.seed(EC_RANDOM_SEED)
        _np.random.seed(EC_RANDOM_SEED)
    except Exception:
        pass

model = Mercat(6, 6, 36, 0.8, 0, 0.05, 0.05, 0.03, -0.2)
writer = None if EC_SKIP_IO else pd.ExcelWriter(file_path, engine="xlsxwriter")
for i in range(1, ITERATIONS):
    print(f'step {i}')
    pvnum2=0
    #Putting a large PV system to see the impact of the large PV into the future electricity prices
    if i == 3:
        pvnum2= 0
        print(f'step{i}, pvnum {pvnum2}')
    model.step(pvnum2,i)
    # Collect per-scenario KPIs after each step
    scenario_metrics.append({
        'scenario': i,
        'curtailment': getattr(model, 'curtailment', None),
        'pvnum': getattr(model, 'pvnum', None),
        'pvco2': getattr(model, 'pvco2', None),
        'pvco2base': getattr(model, 'pvco2base', None),
    })
    CO2.loc[len(CO2)] = model.pvco2
    CO2_base.loc[len(CO2_base)] = model.pvco2base
    PVtot.loc[len(PVtot)] = model.pvnum
    results_agents[i] = model.agents_data_frame
    LCOE_res_cons[i] = pd.DataFrame(results_agents[i]['LCOE_res'])
    LCOE_res_base[i] = pd.DataFrame(results_agents[i]['LCOE_base'])
    Payback_complete[i] = pd.DataFrame(results_agents[i]['Payback'])
    Payback_expected[i] = pd.DataFrame(results_agents[i]['Payback expected'])
    # total_factor[i] = pd.DataFrame(results_agents[i]['total_factor'])
    # riquesa[i] = pd.DataFrame(results_agents[i]['Riquesa'])
    # risk_aversion[i] = pd.DataFrame(results_agents[i]['Risk aversion'])
    if not EC_SKIP_IO and WRITE_EVERY > 0 and (i % WRITE_EVERY == 0):
        results_agents[i].to_excel(writer, sheet_name=f'Sheet_name_{i}')
    #PV[i] = pd.DataFrame(model.pvnum)
    Horarigrid2load[i] = pd.DataFrame(model.griddemand, index=model.griddemand.index)
    Horaripreuelectric[i] = pd.DataFrame(model.electricity_pool_price, index=model.electricity_pool_price.index)

if writer is not None:
    # If we haven't written per-iteration sheets, write ALL iterations as before
    if WRITE_EVERY == 0 and len(results_agents) > 0:
        for key in sorted(results_agents.keys()):
            results_agents[key].to_excel(writer, sheet_name=f'Sheet_name_{key}')
    writer.close()
df4 = pd.DataFrame(model.datacollector.model_vars['pvco2'], columns=['CO2'])
df5 = pd.DataFrame(model.datacollector.model_vars['pvco2base'], columns=['CO2base'])
dft = [df4, df5]
dft=pd.DataFrame([dft])
if not EC_SKIP_IO:
    # Write per-scenario KPIs CSV (one row per scenario)
    if len(scenario_metrics) > 0:
        pd.DataFrame(scenario_metrics).to_csv(file_path5, index=False)
    dft.to_csv(file_path4)
    Horaripreuelectric.to_csv(file_path2)
    Horarigrid2load.to_csv(file_path3)

