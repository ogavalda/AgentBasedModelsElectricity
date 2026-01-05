"""
Prioritize the measures per building. Should also be applied to public space
SPDX - License - Identifier: LGPL - 3.0 - or -later
Copyright © 2025 Oriol Gavaldà
Project Coder Oriol Gavalda oriol.gavalda@concordia.ca
"""
import mesa.space
import pandas as pd
from mesa import Model
from mesa.time import RandomActivation
from mesa.datacollection import DataCollector
from Agentstructure.Classes import *
from pathlib import Path
from Agentstructure.Dataimporter import import_data
from Agentstructure.Constants import *
from Agentstructure.AgentsOriol import Consumidor
import random

file_path = (Path(__file__).parent/'data'/'Spot'/'Spot2018.csv')
file_path_2 = (Path(__file__).parent/'data'/'ES0031405905047001NF0F_prova.csv')
output_path = (Path(__file__).parent/'output')


class Mercat(Model):
    """
    Model class for PV implementation. Center of the model.
    """

    def __init__(self, height, width, numeroagents, density2, centralpv, increaseprice, incomePV, costmarket, elasticity,
                 seed=None):
        """ """
        # Initialise the variables from the market class
        super().__init__(seed=seed)
        #todo:change the hardcoded agents to parameters of the market class
        self.num_agents = numeroagents #Establish number of agents
        self.height = height #height of the grid
        self.width = width #width of the grid
        #self.density1 = density1 #density to be used to populate the cells of the grid
        self.density2 = density2 #density2 to be used to populate the cells with other agents
        self.schedule = RandomActivation(self)
        self.grid = mesa.space.MultiGrid (width,height,True) #create a Multigrid from the mesa class
        self.pvnum = 0 #reinitialise the total number of pv
        self.elasticity = elasticity #initialise the value of elasticity based on the class
        self.increaseprice = increaseprice #use increase of price for the costs

        self.demand,self.electricity_pool_price = import_data() #import data from file, to change for the ep workflow
        self.electricity_pool_price = pd.DataFrame(self.electricity_pool_price, columns=['pool']) # initialise the pool price, to change it in the costs_workflow
        self._factor = pd.Series([1 for x in range(8760)]) #add the hourly factor, fill in case no data exists
        self.residential_id = 0 #initialise the residential buildings
        self.residential_pv = 0 #initialise the residential pv
        self.residential_pv_initial = 0 #initialise the residential initial PV
        self.old = 0
        self.current_id=0
        self.embodiedCO2 = 0
        self.operationalCO2 = 0
        self.operationalCO2base = 0
        self.grid2loadres=0
        self.inv2load = 0
        self.grid2load = 0
        self.pv2inv = 0
        self.totaldemand = 0
        self.griddemand = 0
        self.previousgriddemand = 0
        self.totalpv=0

        # PV calculation implementation, for residential, tertiary and industrial

        # Set up agents
        # We use a grid iterator that returns
        # the coordinates of a cell as well as
        # its contents. (coord_iter)
        self.agents_data_frame = pd.DataFrame(
            columns=['LCOE_res_cons', 'LCOE_base_res_cons', 'LCOE_res_risk', 'LCOE_base_res_risk','Payback',
                     'Payback expected','PV','total_factor','Riquesa','Risk aversion'])
        i = 0
        j=0
        for i in range(self.num_agents):
            agent_type = 0
            # wealth distribution in path
            riquesa = np.random.choice([1,2,3,4])
            income = np.random.choice([1,2,3,4])
            #riquesa = 0.1 + self.random.choice((33,42.5, 52,58.5, 65, 70.5, 78, 85.5, 93, 102, 110, 120, 131, 145, 160, 180,  207,290, 371))/100
            # risk aversion distribution
            risk_aversion=self.random.choice([True,False])
            #risk_aversion = 0.1 + self.random.choice((1, 0.89, 0.875, 0.857, 0.92, 0.96, 1.025, 1.23, 1.5, 2.3))
            #assigning one profile per user using the import_data
            demand = self.demand[f'{j}']
            agent = Consumidor(self, i, agent_type, riquesa, income, risk_aversion, demand,
                               self.electricity_pool_price, self._factor)
            empty_cells = list(self.grid.empties)  # Get all available empty cells
            if empty_cells:  # Check if there are empty cells left
                pos = random.choice(empty_cells)  # Pick a random empty cell
                self.grid.place_agent(agent, pos)
                self.schedule.add(agent)

            self.embodiedCO2 +=agent.initial_PV_CO2_res
            self.operationalCO2 +=agent.summary_environmental_res['WithoutPV']['user1']
            self.operationalCO2base += agent.summary_environmental_res['WithoutPV']['user1']
            self.totaldemand += agent.energy_result_global_res['demand']
            self.griddemand += agent.energy_result_global_res['demand']
            self.residential_id += 1
            self.agents_data_frame.loc[len(self.agents_data_frame)] = \
                [agent.LCOE_res_cons, agent.LCOE_base_res_cons, agent.LCOE_res_risk, agent.LCOE_base_res_risk,
                 agent.payback_complete,agent.payback_expected,agent.type,agent.total_factor,agent.riquesa,agent.risk_aversion]

            if j>8 :
                j=0
            else:
                j=j+1
        self.pvco2 = self.embodiedCO2 + self.operationalCO2
        self.pvco2base = self.operationalCO2base
        self.previousgriddemand = self.griddemand

        #todo: check if the data collector can help us get all the data I am preparing in the previous versions
        self.datacollector = DataCollector(
            {"residential_id": lambda m: m.residential_id,
             "residential_pv": lambda m: m.pvnum,
             "pvco2": lambda m: m.pvco2,
             "pvco2base": lambda m: m.pvco2base,
             "demcol": lambda m: m.totaldemand},
            # Model-level count of happy agents
            # For testing purposes, agent's individual x and y
            {"LCOEbase": lambda a: a.LCOE_base_res_cons,
             "LCOE": lambda a: a.LCOE_res_cons,
             "Payback": lambda a: a.payback_complete,
             "Payback expected" : lambda a: a.payback_expected,
             "Type": lambda a: a.type
             })

        self.normalized=pd.Series([1 for x in range(8760)])
        self.normalized = pd.DataFrame(self.normalized, columns=['user1'])
        self.pvnum = centralpv/1.5 #todo: initialising the equivalent number of PVs for the central plant. Hard coded, to be changed

        self.running = True

    def step(self,pvnum,step):
        """
        Run one step of the model. If All agents are happy, halt the model.
        """
        # calculate PV cases each year
        #for agent in self.schedule.agents :
        #    if agent.consumer_type == 0 and agent.type == 1:
        #        self.residential_pv += 1

        # calculate CO2 impact of new installations
        #    if agent.consumer_type == 0 and agent.newinst == 1 and agent.type == 1 :
        #        self.residential_pv_initial += 1

        # Incorporate the factors for the duck curve
        self._factor = pd.Series([1 for x in range(8760)])
        #todo: eliminate newinst, if not necessary
        self.newinst = (self.pvnum-self.old)
        #newincorporation. check or delete
        """ this is the new duck curve calculation. Do it outside.
        """

        self.agents_data_frame = pd.DataFrame(
            columns=['LCOE_res', 'LCOE_base', 'Payback',
                     'Payback expected','PV agent','Position','cumulative','investment','operation','total_factor',
                     'Riquesa','Risk aversion','Previous PV','Payback_complete','Direct payback','Instantiated_LCOE',
                     'Instantiaded_LCOE_base'])
        #else:
        #self._factor = (self.normalized['user1']) * 3.459-2.4836
        self._factor = (self.normalized['user1'])*8760/(self.normalized['user1'].sum())
        self._factor[self._factor < 0] = 0.01
        self._factor[self._factor > 10] = 10
        i = 0
        self.normalized=self.normalized.set_index(self.electricity_pool_price['pool'].index)
        print(f'sum self normalized{self.normalized.sum()}')
        print(f'sum self factor{self._factor.sum()}')
        print(f'new installations{self.newinst}')
        if self.newinst >0:
            self.electricity_pool_price['pool'] = self.electricity_pool_price['pool'] * self.normalized['user1']
            self.electricity_pool_price['pool'] = self.electricity_pool_price['pool'].multiply(
                1 + INCREASE_PRICE_ELECTRICITY)
        else:
            self.electricity_pool_price['pool'] = self.electricity_pool_price['pool'].multiply(
                1 + INCREASE_PRICE_ELECTRICITY)
        self.old = self.pvnum
        self.grid2loadres = 0
        self.inv2load = 0
        self.grid2load = 0
        self.pv2inv = 0
        self.totaldemand = 0
        self.griddemand =  0
        self.operationalCO2 = 0
        self.operationalCO2base =  0
        self.embodiedCO2 =  0
        last_agent_CO2=0
        last_agent_PV=0
        self.inv2grid=0
        for agent in self.schedule.agents:
            agent.demand = agent.demand
            """ (1 + self.elasticity*(INCREASE_PRICE_ELECTRICITY))"""
            agent.step(self.electricity_pool_price,step)
            # Do something for community energy. All agents that are two, get the value of the community
            # if agent.type == 2:
            #   Calculate the PV production
            #     self.operationalCO2 += agent.summary_environmental_res['WithPV']['user1']
            #     self.inv2load += agent.energy_result_global_res['inv2load']
            #     self.pv2inv += agent.energy_result_global_res['pv2inv']
            #     self.grid2loadres=0
            #     self.grid2loadres = agent.energy_result_global_res['grid2load']
            #     self.griddemand += self.grid2loadres
            #     self.embodiedCO2 += agent.newpv * agent.initial_PV_CO2_res
            #     last_agent_PV=self.grid2loadres
            #     last_agent_CO2= agent.initial_PV_CO2_res
            if agent.type == 1:
                self.operationalCO2 += agent.summary_environmental_res['WithPV']['user1']
                self.inv2load += agent.energy_result_global_res['inv2load']
                self.inv2grid += agent.energy_result_global_res['inv2grid']
                self.pv2inv += agent.energy_result_global_res['pv2inv']
                self.grid2loadres=0
                self.grid2loadres = agent.energy_result_global_res['grid2load']
                self.griddemand += self.grid2loadres
                self.embodiedCO2 += agent.newpv * agent.initial_PV_CO2_res
                last_agent_PV=self.grid2loadres
                last_agent_CO2= agent.initial_PV_CO2_res
            else:
                self.operationalCO2 += agent.summary_environmental_res['WithoutPV']['user1']
                self.griddemand += agent.energy_result_global_res['demand']

            self.operationalCO2base += agent.summary_environmental_res['WithoutPV']['user1']
            self.totaldemand += agent.energy_result_global_res['demand']
            self.residential_id += 1
                # self.grid.place_agent(agent, pos)
            if i > 8:
                i = 0
            else:
                i = i + 1
            self.agents_data_frame.loc[len(self.agents_data_frame)] = \
                [agent.LCOE, agent.LCOE_base, agent.payback_complete, agent.payback_expected, agent.type,agent.pos,
                 agent.cumulative, agent.investment, agent.operation,agent.total_factor,agent.riquesa,
                 agent.risk_aversion,agent.previouspv,agent.payback_complete, agent.direct_payback,
                 agent.instantiated_LCOE,agent.instantiated_LCOE_base]
        self.pvnum = self.pvnum + pvnum
        self.embodiedCO2 += pvnum * last_agent_CO2
        self.griddemand = self.griddemand - pvnum * last_agent_PV
        if self.pvnum == 0:
            self.pv2inv = self.griddemand*0
            self.inv2grid = self.griddemand*0
            self.inv2load= self.griddemand*0
        self.curtailment = ((self.pv2inv - self.griddemand).clip(lower=0)).sum().sum()
        if self.pvnum==0:
            self.pvco2 = self.operationalCO2base
        else:
            self.pvco2= (self.embodiedCO2 + self.operationalCO2+self.operationalCO2base*((self.curtailment/
                      (self.totaldemand.sum()))))
        self.pvco2base = self.operationalCO2base
        self.running = True

        self.normalized = self.griddemand.values/self.previousgriddemand.values
        self.normalized = pd.DataFrame(self.normalized, columns=['user1'])
        self.normalized =self.normalized.fillna(1)
        self.normalized.loc[self.normalized['user1'] < 0.01,'user1'] = 0.01
        self.normalized.loc[self.normalized['user1'] > 1,'user1'] = 1
        self.previousgriddemand = self.griddemand
        totalproductionpv=self.inv2grid +self.inv2load
        import plotly.graph_objects as go
        if step==11:
            fig = go.Figure()

            # DF1
            fig.add_trace(go.Scatter(
                x=self.griddemand.index, y=self.griddemand.values,
                name="Load (DF1)", mode="lines",
                fill="tonexty", line=dict(width=0.5)
            ))
            fig.add_trace(go.Scatter(
                x=totalproductionpv.index, y=totalproductionpv.values,
                name="Generation (DF1)", mode="lines",
                fill="tonexty", line=dict(width=0.5)
            ))
            fig.show()
        #withoutpv added in environmental res
        if self.pvnum == self.schedule.get_agent_count():
            self.running = False
        #self.schedule.step()
        self.datacollector.collect(self)