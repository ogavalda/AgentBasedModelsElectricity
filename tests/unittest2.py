
import pandas as pd
from Agentstructure.model_v8 import Mercat
import plotly.graph_objects as go
from plotly.subplots import make_subplots

model = Mercat(8, 8, 0.9, 0.91, 0, 0.08, 0.01, 0.01, -0.2)
yearlyelectricity = pd.DataFrame()
yearlyelectricity[0] = model.electricity_pool_price
demandfromgrid = pd.DataFrame()
demandfromgrid[0] = model.totaldemandfromgrid
demandtotal = pd.DataFrame()
demandtotal[0] = model.totaldemand
riquesa = pd.DataFrame()
numero = len(model.schedule.agents)
agents = []

for i in range(1, 10):
  j = 0
  model.step()
  agents=[]
  nom_agents=[]
  yearlyelectricity[i] = model.electricity_pool_price
  demandfromgrid[i] = model.totaldemandfromgrid
  demandtotal[i] = model.totaldemand
  for agent in model.schedule.agents:
    agents.append(agent.total_factor)
    nom_agents.append(f'agent {j}')
    j+=1
  riquesa[f'step{i}'] = agents
df1 = pd.DataFrame(model.datacollector.model_vars['LCOE_res_cons'],columns=['LCOE_res_cons'])
df2 = pd.DataFrame(model.datacollector.model_vars['LCOE_base_res_cons'],columns=['LCOE_base_res_cons'])
df3 = pd.DataFrame(model.datacollector.model_vars['LCOE_res_risk'],columns=['LCOE_res_risk'])
df4 = pd.DataFrame(model.datacollector.model_vars['LCOE_base_res_risk'],columns=['LCOE_base_res_risk'])
df7 = pd.DataFrame(model.datacollector.model_vars['pvco2'],columns=['pvco2'])
df8 = pd.DataFrame(model.datacollector.model_vars['pvco2base'],columns=['pvco2base'])
df9 = pd.DataFrame(model.datacollector.model_vars['residential_pv'],columns=['residential_pv'])
dft = pd.concat([df1,df2,df3, df4, df7, df8, df9],axis=1)

print(f'CO2 pv {df7.sum()}')
print(f'CO2 base {df8.sum()}')
#plotting...

# Create figure with secondary y-axis
fig = make_subplots(specs=[[{"secondary_y": True}]])
# Add traces
fig.add_trace(
    go.Scatter(x=dft.index, y=dft['LCOE_res_cons'], name="LCOE_pv"),
    secondary_y=False,
)

fig.add_trace(
    go.Scatter(x=dft.index, y=dft['LCOE_base_res_cons'], name="LCOE_base"),
    secondary_y=False,
)

fig.add_trace(
    go.Scatter(x=dft.index, y=dft['LCOE_res_risk'], name="LCOE_pv_risk"),
    secondary_y=False,
)

fig.add_trace(
    go.Scatter(x=dft.index, y=dft['LCOE_base_res_risk'], name="LCOE_base_risk"),
    secondary_y=False,
)

fig.add_trace(
    go.Scatter(x=dft.index, y=dft['residential_pv'], name="ResidencialPV"),
    secondary_y=True,
)
# Add figure title
fig.update_layout(
    title_text="LCOE and CO2 impact"
)

# Set x-axis title
fig.update_xaxes(title_text="Years")

# Set y-axes titles
fig.update_yaxes(title_text="<b>Euros</b> yaxis title", secondary_y=False)
fig.update_yaxes(title_text="<b>tonnes CO2</b> yaxis title", secondary_y=True)

# Create figure with secondary y-axis
fig2 = make_subplots(specs=[[{"secondary_y": True}]])
# Add traces
fig2.add_trace(
    go.Scatter(x=dft.index, y=dft['LCOE_res'], name="LCOE_pv"),
    secondary_y=False,
)

fig2.add_trace(
    go.Scatter(x=dft.index, y=dft['LCOE_base_res'], name="LCOE_base"),
    secondary_y=False,
)

fig2.add_trace(
    go.Scatter(x=dft.index, y=dft['residential_pv'], name="ResidencialPV"),
    secondary_y=True,
)

# Add figure title
fig2.update_layout(
    title_text="LCOE and PV impact"
)

# Set x-axis title
fig2.update_xaxes(title_text="Years")

# Set y-axes titles
fig2.update_yaxes(title_text="<b>Euros</b> yaxis title", secondary_y=False)
fig2.update_yaxes(title_text="<b>RESIDENTIAL PV</b> yaxis title", secondary_y=True)


fig.show()
fig2.show()
riquesa.to_csv("riquesa.csv")
yearlyelectricity['DATE'] = yearlyelectricity.index
pd.to_datetime(yearlyelectricity['DATE'])
yearlyelectricity.to_csv("electricity.csv")
demandtotal.to_csv("demtotal.csv")
demandfromgrid.to_csv("demfromgrid.csv")
#yearlyelectricity.groupby([yearlyelectricity['DATE'].dt.hour])['pool'].mean()