"""
Prioritize the measures per building. Should also be applied to public space
SPDX - License - Identifier: LGPL - 3.0 - or -later
Copyright © 2025 Oriol Gavaldà
Project Coder Oriol Gavalda oriol.gavalda@concordia.ca
"""
import pandas as pd
from Agentstructure.model_v8 import Mercat
from pathlib import Path
import plotly.express as px

file_path = (Path(__file__).parent/'output'/'output_15kWp_45kWhbat.xlsx')
file_path2 = (Path(__file__).parent/'output'/'preuelectric.csv')
file_path3 = (Path(__file__).parent/'output'/'grid2load.csv')
file_path4 = (Path(__file__).parent/'output'/'CO2_15kWp_45kWhbat.csv')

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
model = Mercat(6, 6, 36, 0.8, 0, 0.05, 0.05, 0.03, -0.2)
writer = pd.ExcelWriter(file_path, engine="xlsxwriter")
for i in range(1,50):
    pvnum2=0
    #Putting a large PV system to see the impact of the large PV into the future electricity prices
    if i == 3:
        pvnum2=0
    model.step(pvnum2,i)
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
    results_agents[i].to_excel(writer, sheet_name=f'Sheet_name_{i}')
    #PV[i] = pd.DataFrame(model.pvnum)
    Horarigrid2load[i] = pd.DataFrame(model.griddemand, index=model.griddemand.index)
    Horaripreuelectric[i] = pd.DataFrame(model.electricity_pool_price, index=model.electricity_pool_price.index)
# CO2=pd.DataFrame(CO2)
# CO2_base=pd.DataFrame(CO2_base)
# # fig01 = px.line(PV)
# # fig01.show()
# fig = px.line(Horarigrid2load[1])
# fig.add_scatter(x=Horarigrid2load.index, y=Horarigrid2load[4], mode='lines')
# fig.add_scatter(x=Horarigrid2load.index, y=Horarigrid2load[5], mode='lines')
# fig.add_scatter(x=Horarigrid2load.index, y=Horarigrid2load[6], mode='lines')
# # fig.add_scatter(x=Horarigrid2load.index, y=Horarigrid2load[5], mode='lines')
# # fig.add_scatter(x=Horarigrid2load.index, y=Horarigrid2load[6], mode='lines')
# fig2 = px.line(Horaripreuelectric[1])
# fig2.add_scatter(x=Horaripreuelectric.index, y=Horaripreuelectric[4], mode='lines')
# fig2.add_scatter(x=Horaripreuelectric.index, y=Horaripreuelectric[5], mode='lines')
# fig2.add_scatter(x=Horaripreuelectric.index, y=Horaripreuelectric[6], mode='lines')
# # fig2.add_scatter(x=Horaripreuelectric.index, y=Horaripreuelectric[5], mode='lines')
# # fig.add_scatter(x=Horarigrid2load.index, y=Horarigrid2load[6], mode='lines')
# fig.show()
# fig2.show()

writer.close()
# df1 = pd.DataFrame(model.datacollector.model_vars['LCOE'], columns=['LCOE'])
# df2 = pd.DataFrame(model.datacollector.model_vars['LCOEbase'], columns=['LCOEbase'])
# df3 = pd.DataFrame(model.datacollector.model_vars['CO2'], columns=['CO2'])
df4 = pd.DataFrame(model.datacollector.model_vars['pvco2'], columns=['CO2'])
df5 = pd.DataFrame(model.datacollector.model_vars['pvco2base'], columns=['CO2base'])
dft = [df4, df5]
dft=pd.DataFrame([dft])
dft.to_csv(file_path4)
Horaripreuelectric.to_csv(file_path2)
Horarigrid2load.to_csv(file_path3)

