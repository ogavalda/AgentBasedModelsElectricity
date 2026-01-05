import pandas as pd
from mesa import Agent
from Agentstructure.Classes import *
from Agentstructure.Constants import *
import math



#Simplified equation: -4917x3+9015x2-4812x+2737
class Consumidor(Agent):
    
    """
    Agent consumidor residencial
    """
    def __init__(self, model, unique_id, agent_type, riquesa,risk_aversion,demand, electricity_pool_price,factor,total_fraction):
        """
        Create a new consumer.
        
        Args:
           x, y: Agent initial location.
           agent_type: Indicator for the agent's PV system (minority=1, majority=0)
        """
        super().__init__(unique_id,model)
        self.demand = demand
        self.electricity_pool_price=electricity_pool_price
        self._factor=factor
        self.factor = 0
        self.riquesa = riquesa
        self.risk_aversion = risk_aversion
        self.previouspv = 0
        self.LCOE = 0
        self.LCOE_base = 0
        self.CALIB = 1
        self.investment = 0
        self.operation = 0
        self.newpv = 0
        self.cumulative = 0
        self.payback_complete = 0
        self.payback_expected_cons = 0
        self.payback_expected_risk = 0
        self.yearspv=0
        self.type=0
        self.fraction=total_fraction
        pv_field=4
        battery=0
        self.years_life_cycle = 20
        self.total_factor = (self.riquesa / 3 - 0.1)*0.3 + (1 + self.factor)*0.7 + self.risk_aversion*0.3
        if self.total_factor>1:
            self.total_factor=1
        self.demand_tot=self.demand.sum()
        #initialising costs

        self.kWp_c = (-113.5 * math.log(pv_field) + 2426.5) * pv_field * 0.9
        self.kWp_maint = 10 * pv_field
        self.bat_cost = 300 * battery
        self.pv_maint = pv_field * 10
        self.bat_maint = battery * 10

        self.capital_pv = self.kWp_c + self.bat_cost
        self.anual_var_costs = -4917*self.fraction**3+9015*self.fraction**2-4812*self.fraction+2737
        self.anual_base_var_costs = 2990*self.fraction**2-2552*self.fraction+2832
        # scenario1
        increase1 = ((1 + DISCOUNT_RATE_LR) / (1 + INCREASE_PRICE_ELECTRICITY_LR)) - 1
        self.LCOE_res_cons = ((self.capital_pv+(self.anual_var_costs)*(1-increase1**self.years_life_cycle)/(1-increase1)+
                    (self.kWp_maint)*(1-increase1**self.years_life_cycle)/(1-increase1))/
                    (self.demand_tot**(1-increase1**self.years_life_cycle)/(1-increase1)))

        Anualized_costs = ((self.anual_var_costs) * (1 - increase1 ** self.years_life_cycle) / (1 - increase1) +
                           (self.kWp_maint) * (1 - increase1 ** self.years_life_cycle) / (1 - increase1)) / self.years_life_cycle
        Anualized_base_costs = ((self.anual_base_var_costs) * (1 - increase1 ** self.years_life_cycle)
                                / (1 - increase1) / self.years_life_cycle)
        self.LCOE_base_res_cons = (
                (self.capital_pv + (self.anual_base_var_costs) * (1 - increase1 ** self.years_life_cycle) / (1 - increase1)) /
                (self.demand_tot ** (1 - increase1 ** self.years_life_cycle) / (1 - increase1)))

        Payback_expected_cons = (self.capital_pv) / (Anualized_costs - Anualized_base_costs)

        # scenario2
        increase2 = ((1 + DISCOUNT_RATE_HR) / (1 + INCREASE_PRICE_ELECTRICITY_HR)) - 1
        self.LCOE_res_risk = ((self.capital_pv + (self.anual_var_costs) * (1 - increase2 ** self.years_life_cycle) / (1 - increase2) +
                     (self.kWp_maint) * (1 - increase2 ** self.years_life_cycle) / (1 - increase2)) /
                    (self.demand_tot ** (1 - increase2 ** self.years_life_cycle) / (1 - increase2)))
        Anualized_costs = ((self.anual_var_costs) * (1 - increase2 ** self.years_life_cycle) / (1 - increase2) +
                     (self.kWp_maint) * (1 - increase2 ** self.years_life_cycle) / (1 - increase2))/ self.years_life_cycle
        Anualized_base_costs = ((self.anual_base_var_costs) * (1 - increase2 ** self.years_life_cycle)
                                / (1-increase2) / self.years_life_cycle)
        self.LCOE_base_res_risk = (
                    (self.capital_pv + (self.anual_base_var_costs) * (1 - increase2 ** self.years_life_cycle) / (1 - increase2)) /
                    (self.demand_tot ** (1 - increase2 ** self.years_life_cycle) / (1 - increase2)))
        Payback_expected_risk = (self.capital_pv) / (Anualized_costs-Anualized_base_costs)

        # real budget
        investment = self.capital_pv
        operation = -(self.anual_var_costs+self.kWp_maint)


        self.LCOE = (self.total_factor * self.LCOE_res_cons + (1 - self.total_factor) * self.LCOE_res_risk) * self.CALIB
        self.payback_expected = (self.total_factor * self.payback_expected_cons + (1 - self.total_factor) *
                                 self.payback_expected_risk)
        self.LCOE_base = ((self.total_factor * self.LCOE_base_res_cons) + (1 - self.total_factor) *
                          self.LCOE_base_res_risk)
        self.consumption = self.demand_tot
        self.type = agent_type
        #self.CALIB = CALIB
        """Si és un 0 no té fotovoltaica, si és un 1 si que en té"""


    def step(self, total_fraction ):

        increase1 = ((1 + DISCOUNT_RATE_LR) / (1 + INCREASE_PRICE_ELECTRICITY_LR)) - 1
        self.LCOE_res_cons = (
                    (self.capital_pv + (self.anual_var_costs) * (1 - increase1 ** self.years_life_cycle) / (1 - increase1) +
                     (self.kWp_maint) * (1 - increase1 ** self.years_life_cycle) / (1 - increase1)) /
                    (self.demand_tot ** (1 - increase1 ** self.years_life_cycle) / (1 - increase1)))

        Anualized_costs = ((self.anual_var_costs) * (1 - increase1 ** self.years_life_cycle) / (1 - increase1) +
                           (self.kWp_maint) * (1 - increase1 ** self.years_life_cycle) / (1 - increase1)) / self.years_life_cycle
        Anualized_base_costs = ((self.anual_base_var_costs) * (1 - increase1 ** self.years_life_cycle)
                                / (1 - increase1) / self.years_life_cycle)
        self.LCOE_base_res_cons = (
                (self.capital_pv + (self.anual_base_var_costs) * (1 - increase1 ** self.years_life_cycle) / (1 - increase1)) /
                (self.demand_tot ** (1 - increase1 ** self.years_life_cycle) / (1 - increase1)))

        Payback_expected_cons = (self.capital_pv) / (Anualized_costs - Anualized_base_costs)

        # scenario2
        increase2 = ((1 + DISCOUNT_RATE_HR) / (1 + INCREASE_PRICE_ELECTRICITY_HR)) - 1
        self.LCOE_res_risk = (
                    (self.capital_pv + (self.anual_var_costs) * (1 - increase2 ** self.years_life_cycle) / (1 - increase2) +
                     (self.kWp_maint) * (1 - increase2 ** self.years_life_cycle) / (1 - increase2)) /
                    (self.demand_tot ** (1 - increase2 ** self.years_life_cycle) / (1 - increase2)))
        Anualized_costs = ((self.anual_var_costs) * (1 - increase2 ** self.years_life_cycle) / (1 - increase2) +
                           (self.kWp_maint) * (1 - increase2 ** self.years_life_cycle) / (1 - increase2)) / self.years_life_cycle
        Anualized_base_costs = ((self.anual_base_var_costs) * (1 - increase2 ** self.years_life_cycle)
                                / (1 - increase2) / self.years_life_cycle)
        self.LCOE_base_res_risk = (
                (self.capital_pv + (self.anual_base_var_costs) * (1 - increase2 ** self.years_life_cycle) / (1 - increase2)) /
                (self.demand_tot ** (1 - increase2 ** self.years_life_cycle) / (1 - increase2)))
        Payback_expected_risk = (self.capital_pv) / (Anualized_costs - Anualized_base_costs)

        # real budget
        investment = self.capital_pv
        operation = -(self.anual_var_costs + self.kWp_maint)+self.anual_base_var_costs

        kWp_CO2 = 4 * EMBODIED_ENERGY_PV + 0 * EMBODIED_ENERGY_BATTERY

        self.LCOE = (self.total_factor * self.LCOE_res_cons + (1 - self.total_factor) * self.LCOE_res_risk) * self.CALIB
        self.payback_expected = (self.total_factor * self.payback_expected_cons + (1 - self.total_factor) * self.payback_expected_risk)
        self.LCOE_base = (self.total_factor * self.LCOE_base_res_cons) + (1 - self.total_factor) * self.LCOE_base_res_risk
        self.consumption = self.demand_tot


        if self.type==1:
            self.capital_pv = self.cumulative
            self.years_life_cycle = self.years_life_cycle-self.yearspv
            
        self.newpv = 0
        for neighbor in self.model.grid.iter_neighbors(self.pos, moore=True):
            if neighbor.type == 1:
                self.factor += NEIGHBOURING_FACTOR
        # If unhappy, move:
        self.total_factor = (self.riquesa / 3 - 0.1)*0.3 + (1 + self.factor)*0.4 + self.risk_aversion*0.3
        if self.total_factor>1:
            self.total_factor=1

        if self.type == 1:
            self.type = 1
            self.investment=0
            self.operation = self.operation + operation
            self.yearspv =+ 1
        #You decide to install PV when the cost of energy that you foresee is lower
        else:
            if (self.LCOE < self.LCOE_base):
                if self.previouspv == 1:
                    self.type = 1
                    self.model.pvnum += 1
                    self.investment = self.capital_pv
                    self.operation = 0
                    self.newpv = 1
                else:
                    self.previouspv = 1
                    self.investment = 0
                    self.operation = 0
            else:
                self.investment = 0
                self.operation = 0
        if self.CALIB < 0.6:
            self.CALIB = 0.6
        else:
            self.CALIB = self.CALIB - 0.05

        self.cumulative+=-self.investment + self.operation

        if self.cumulative <= 0 :
            self.payback_complete = 0
        else:
            self.payback_complete = 1

        if self.total_factor>1:
            self.total_factor=1
        self.LCOE = ((self.total_factor * self.LCOE_res_risk + (
                1 - self.total_factor) * self.LCOE_res_cons))
        #* self.CALIB)
        self.payback_expected = (self.total_factor * self.payback_expected_cons + (
                1 - self.total_factor) * self.payback_expected_risk)
        self.LCOE_base = (self.total_factor * self.LCOE_base_res_risk) + (
                1 - self.total_factor) * self.LCOE_base_res_cons