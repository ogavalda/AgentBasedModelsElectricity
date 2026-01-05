"""
Prioritize the measures per building. Should also be applied to public space
SPDX - License - Identifier: LGPL - 3.0 - or -later
Copyright © 2025 Concordia CERC group
Project Coder Oriol Gavalda oriol.gavalda@concordia.ca
"""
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
    def __init__(self, model, unique_id, agent_type, riquesa, income,risk_aversion, demand, electricity_pool_price,factor):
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
        self.factor = 0.02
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
        self.demand_tot=0
        self.comunitat=0
        self.direct_payback=0
        self.income=income
        self.frac_neighbours=0
        self.risk_aversion=risk_aversion
        self.instantiated_LCOE=0.1
        self.instantiated_LCOE_base=0.1
        self.cumulativecosts=0
        self.operationinv=0
        self.directcost=0
        self.cumulativebase = 0
        # wealth_q, income_q, risk_averse, frac_neighbors, x_now
        self.total_factor = pv_willingness_factor_time(self.riquesa,self.income,risk_aversion,self.frac_neighbours*MORAN)
        # ((self.riquesa / 2 - 0.1)*0.8 + (1 + self.factor)*0 + self.risk_aversion/2*0.3)*0.7)
        # if self.total_factor>1:
        #     self.total_factor=1
        resultats_res = PVbalanceindividual(self.demand, INCREASE_PRICE, self.electricity_pool_price, PV_FIELD_RES,
                                            BATTERY_RES, RATE_TYPE_RES, LATITUDE, LONGITUDE, SLOPE_RES, AZIMUT_RES,
                                            self._factor)
        (pv_field,battery,self.energy_result_global_res, self.economic_results_res, self.summary_res, \
            self.summary_econ_res, self.summary_environmental_res, self.initial_PV_CO2_res, \
            hourlyfix,economic_results_variable,economic_incomes_variable) = resultats_res._pvbalance()
        #initialising costs
        self.demand_tot = self.summary_res.iloc[0]['demand']
        self.kWp_c = (-113.5 * math.log(pv_field) + 2426.5) * pv_field * 0.9
        self.kWp_maint = 10 * pv_field
        self.bat_cost = 300 * battery
        self.pv_maint = pv_field * 10
        self.bat_maint = battery * 10
        self.years_life_cycle=YEARS_LIFE_CYCLE

        self.capital_pv = self.kWp_c + self.bat_cost
        self.anual_var_costs = self.summary_econ_res.iloc[0]['WithPV']
        self.anual_base_var_costs =self.summary_econ_res.iloc[0]['WithoutPV']
        self.directcost=self.anual_base_var_costs/self.demand_tot
        increase1 = ((1 + INCREASE_PRICE_ELECTRICITY_LR) / (1 + DISCOUNT_RATE_LR))
        self.LCOE_res_cons = ((self.capital_pv + (self.anual_var_costs) * (1 - increase1 ** self.years_life_cycle) / (
                    1 - increase1) +
                               (self.kWp_maint) * (1 - increase1 ** self.years_life_cycle) / (1 - increase1)) /
                              (self.demand_tot * (1 - increase1 ** self.years_life_cycle) / (1 - increase1)))

        Anualized_costs = ((self.anual_var_costs) * (1 - increase1 ** self.years_life_cycle) / (1 - increase1) +
                           (self.kWp_maint) * (1 - increase1 ** self.years_life_cycle) / (
                                       1 - increase1)) / self.years_life_cycle
        Anualized_base_costs = ((self.anual_base_var_costs) * (1 - increase1 ** self.years_life_cycle)
                                / (1 - increase1) / self.years_life_cycle)
        self.LCOE_base_res_cons = (
                ((self.anual_base_var_costs) * (1 - increase1 ** self.years_life_cycle) / (
                            1 - increase1)) /
                (self.demand_tot * (1 - increase1 ** self.years_life_cycle) / (1 - increase1)))

        self.payback_expected_cons = (self.capital_pv) / (Anualized_costs - Anualized_base_costs)


        # scenario2
        increase2 = ((1 + INCREASE_PRICE_ELECTRICITY_HR) / (1 + DISCOUNT_RATE_HR))
        self.LCOE_res_risk = ((self.capital_pv + (self.anual_var_costs) * (1 - increase2 ** self.years_life_cycle) / (
                1 - increase2) +
                               (self.kWp_maint) * (1 - increase2 ** self.years_life_cycle) / (1 - increase2)) /
                              (self.demand_tot * (1 - increase2 ** self.years_life_cycle) / (1 - increase2)))

        Anualized_costs = ((self.anual_var_costs) * (1 - increase2 ** self.years_life_cycle) / (1 - increase2) +
                           (self.kWp_maint) * (1 - increase2 ** self.years_life_cycle) / (
                                   1 - increase2)) / self.years_life_cycle
        Anualized_base_costs = ((self.anual_base_var_costs) * (1 - increase2 ** self.years_life_cycle)
                                / (1 - increase2) / self.years_life_cycle)
        self.LCOE_base_res_risk = (
                ((self.anual_base_var_costs) * (1 - increase2 ** self.years_life_cycle) / (
                        1 - increase2)) /
                (self.demand_tot * (1 - increase2 ** self.years_life_cycle) / (1 - increase2)))

        self.payback_expected_risk = (self.capital_pv) / (Anualized_costs - Anualized_base_costs)
        self.direct_payback = (self.capital_pv) / (-self.anual_var_costs + self.anual_base_var_costs)
        # real budget
        investment = self.capital_pv
        operation = -(self.anual_var_costs + self.kWp_maint)

        self.LCOE = (self.total_factor * self.LCOE_res_cons + (1 - self.total_factor) * self.LCOE_res_risk) * self.CALIB
        self.payback_expected = (self.total_factor * self.payback_expected_cons + (1 - self.total_factor) * self.payback_expected_risk)
        self.LCOE_base = (self.total_factor * self.LCOE_base_res_cons) + (1 - self.total_factor) * self.LCOE_base_res_risk
        self.instantiated_LCOE = self.LCOE_base
        self.instantiated_LCOE_base = self.LCOE_base
        self.consumption = self.demand
        self.type = agent_type
        self.CALIB = CALIB
        """Si és un 0 no té fotovoltaica, si és un 1 si que en té"""
        self.previouspv = 0

    def step(self, electricity_pool_price,step):
        self.operation=0
        self.electricity_pool_price = electricity_pool_price
        self.frac_neighbours=0
        #Energy consumption is calculated socially, via price elasticity
        #We incorporate a factor to delay the decision. For two periods you have to be
        #Convinced of the benefits of PV before you decide to install it
        resultats_res = PVbalanceindividual(self.demand, INCREASE_PRICE, self.electricity_pool_price, PV_FIELD_RES,
                                            BATTERY_RES, RATE_TYPE_RES, LATITUDE, LONGITUDE, SLOPE_RES, AZIMUT_RES,
                                            self._factor)

        (pv_field, battery, self.energy_result_global_res, self.economic_results_res, self.summary_res, \
         self.summary_econ_res, self.summary_environmental_res, self.initial_PV_CO2_res, \
         hourlyfix, economic_results_variable, economic_incomes_variable) = resultats_res._pvbalance()

        # initialising costs
        self.capital_pv = self.kWp_c + self.bat_cost
        self.anual_var_costs = self.summary_econ_res.iloc[0]['WithPV']
        self.anual_base_var_costs = self.summary_econ_res.iloc[0]['WithoutPV']
        increase1 = ((1 + INCREASE_PRICE_ELECTRICITY_LR) / (1 + DISCOUNT_RATE_LR))
        self.LCOE_res_cons = ((self.capital_pv + (self.anual_var_costs) * (1 - increase1 ** self.years_life_cycle) / (
                1 - increase1) +
                               (self.kWp_maint) * (1 - increase1 ** self.years_life_cycle) / (1 - increase1)) /
                              (self.demand_tot * (1 - increase1 ** self.years_life_cycle) / (1 - increase1)))


        Anualized_costs = ((self.anual_var_costs) * (1 - increase1 ** self.years_life_cycle) / (1 - increase1) +
                           (self.kWp_maint) * (1 - increase1 ** self.years_life_cycle) / (
                                   1 - increase1)) / self.years_life_cycle
        Anualized_base_costs = ((self.anual_base_var_costs) * (1 - increase1 ** self.years_life_cycle)
                                / (1 - increase1) / self.years_life_cycle)
        self.LCOE_base_res_cons = (
                ( (self.anual_base_var_costs) * (1 - increase1 ** (self.years_life_cycle+self.yearspv)) / (
                        1 - increase1)) /
                (self.demand_tot * (1 - increase1 ** (self.years_life_cycle+self.yearspv)) / (1 - increase1)))

        self.payback_expected_cons = (self.capital_pv) / (-Anualized_costs + Anualized_base_costs)
        self.direct_payback=(self.capital_pv) / (-self.anual_var_costs + self.anual_base_var_costs)
        # scenario2
        increase2 = ((1 + INCREASE_PRICE_ELECTRICITY_HR) / (1 + DISCOUNT_RATE_HR))
        self.LCOE_res_risk = ((self.capital_pv + (self.anual_var_costs) * (1 - increase2 ** self.years_life_cycle) / (
                1 - increase2) +
                               (self.kWp_maint) * (1 - increase2 ** self.years_life_cycle) / (1 - increase2)) /
                              (self.demand_tot * (1 - increase2 ** self.years_life_cycle) / (1 - increase2)))
        Anualized_costs = ((self.anual_var_costs) * (1 - increase2 ** self.years_life_cycle) / (1 - increase2) +
                           (self.kWp_maint) * (1 - increase2 ** self.years_life_cycle) / (
                                   1 - increase2)) / self.years_life_cycle
        Anualized_base_costs = ((self.anual_base_var_costs) * (1 - increase2 ** self.years_life_cycle)
                                / (1 - increase2) / self.years_life_cycle)
        self.LCOE_base_res_risk = (
                ((self.anual_base_var_costs) * (1 - increase2 ** (self.years_life_cycle+self.yearspv)) / (
                        1 - increase2)) /
                (self.demand_tot * (1 - increase2 ** (self.years_life_cycle+self.yearspv)) / (1 - increase2)))

        self.payback_expected_risk = (self.capital_pv) / (-Anualized_costs + Anualized_base_costs)


        # real budget

        # #Comunitats energetiques
        #
        # if self.model.comunitatsenergetiques == 1:
        #     for neighbor in self.model.grid.iter_neighbors(self.pos, moore=True):
        #         if neighbor.previouspv == 1:
        #             if self.total_factor > 0.4:
        #                 self.total_factor += NEIGHBOURING_FACTOR
        #             else:
        #                 self.total_factor += NEIGHBOURING_FACTOR / 2
        #             neighbor.previouscomunitat=1


        for neighbor in self.model.grid.iter_neighbors(self.pos, moore=True):
            if neighbor.type == 1:
                self.frac_neighbours+=0.25
        self.total_factor = pv_willingness_factor_time(self.riquesa, self.income, self.risk_aversion, self.frac_neighbours*MORAN,year=step)
        self.cumulativebase += self.anual_base_var_costs
        self.instantiated_LCOE_base=self.cumulativebase/(step*self.demand_tot)
        if self.type == 1:
            self.type = 1
            self.investment=0
            self.operation = -(self.anual_var_costs + self.kWp_maint)
            operation_diff = -self.anual_base_var_costs - self.operation
            self.cumulativecosts+= self.operation
            self.operationinv = self.operation + operation_diff
            self.cumulative += self.investment - operation_diff
            self.yearspv += 1
            self.instantiated_LCOE = -self.cumulativecosts / (self.demand_tot * self.yearspv)
            self.capital_pv = -self.cumulative
            self.years_life_cycle = self.years_life_cycle - 1
            self.newpv = 0
            self.directcost=self.anual_base_var_costs/self.demand_tot
        #You decide to install PV when the cost of energy that you foresee is lower
        else:
            if (self.LCOE < self.LCOE_base) and (self.payback_expected < 35):
                if self.previouspv == 1:
                    self.type = 1
                    self.model.pvnum += 1
                    self.investment = self.capital_pv
                    self.cumulativecosts = -self.investment
                    self.cumulative = -self.investment
                    self.operation = 0
                    self.newpv = 1
                    self.instantiated_LCOE=self.LCOE_base
                else:
                    self.previouspv = 1
                    self.investment = 0
                    self.operation = 0
                    self.instantiated_LCOE = self.LCOE_base
            else:
                self.investment = 0
                self.operation = 0
                self.instantiated_LCOE = self.LCOE_base
        if self.CALIB >1:
            self.CALIB = 1
        else:
            self.CALIB = self.CALIB - 0
        self.CALIB = self.CALIB+0.05
        if self.cumulative <= 0 :
            self.payback_complete = 0
        else:
            self.payback_complete = 1

        self.LCOE = ((self.total_factor * self.LCOE_res_risk + (
                1 - self.total_factor) * self.LCOE_res_cons))
        #* self.CALIB)
        self.payback_expected = (self.total_factor * self.payback_expected_risk + (
                1 - self.total_factor) * self.payback_expected_cons)+self.yearspv
        self.LCOE_base = (self.total_factor * self.LCOE_base_res_risk) + (
                1 - self.total_factor) * self.LCOE_base_res_cons