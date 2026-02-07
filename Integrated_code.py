# Integrated_code.py
"""
Prioritize the measures per building. Should also be applied to public space
SPDX - License - Identifier: LGPL - 3.0 - or -later
Copyright © 2025 Concordia CERC group
Project Coder Oriol Gavalda oriol.gavalda@concordia.ca
"""
from dataclasses import dataclass, field
from datetime import timedelta
from functools import lru_cache
from pathlib import Path
import math
import numpy as np
import pandas as pd
import mesa.space
from mesa import Agent, Model
from mesa.time import RandomActivation
from mesa.datacollection import DataCollector
from numpy_financial import npv
import random

# from Agentstructure.Classes import *
# from Agentstructure.Constants import *
from Agentstructure.Functions.Functions import *


"""
Constants
SPDX - License - Identifier: LGPL - 3.0 - or -later
Copyright © 2025 Oriol Gavaldà
Project Coder Oriol Gavalda oriol.gavalda@concordia.ca
"""
# constants to use later
# compte, calcula malament perquè només imputa el cost de la primera bateria...
LATITUDE = 43
LONGITUDE = -3
INCREASE_PRICE = 0.02
INCREASE_PRICE_ELECTRICITY = 0.05
INCREASE_PRICE_ELECTRICITY_LR = INCREASE_PRICE_ELECTRICITY*0.5
INCREASE_PRICE_ELECTRICITY_HR = INCREASE_PRICE_ELECTRICITY*1.5
PV_FIELD_RES = 3 #kWp, PV for residential
SLOPE_RES = 30
AZIMUT_RES = 0
PV_FIELD_IND = 40 #kWp, PV for industrial
SLOPE_IND = 30
AZIMUT_IND = 0 #degrees
PV_FIELD_TER = 10 #kWp, PV for tertiary
SLOPE_TER = 30
AZIMUT_TER = 0
BATTERY_RES = 9
BATTERY_IND = 0
BATTERY_TER = 0
RATE_TYPE_RES = 1
RATE_TYPE_TER = 3
RATE_TYPE_IND = 3
DISCOUNT_RATE = 0.08
YEARS_LIFE_CYCLE = 40
CREDIT_TAX = 0.1
CREDIT_PERCENTAGE = 0
CREDIT_YEARS = 7
ELECTRICITY_CO2_FACTOR_SELF = 0.25 #kg CO2 per kWhel
ELECTRICITY_CO2_FACTOR_OUT = 0.25 #kg CO2 per kWhel
EMBODIED_ENERGY_PV = 2160 # kg CO2 per kWp https://etude.co.uk/how-we-work/low-embodied-carbon-of-pv/
EMBODIED_ENERGY_BATTERY = 200 # kg CO2 per kWh https://www.transportenvironment.org/wp-content/uploads/2021/07/2019_11_Analysis_CO2_footprint_lithium-ion_batteries.pdf
PRICE_FACTOR = 1.7
FIX_COST=0.075
ELECTRICITY_TAXES=0.25
BATTERY_LIFE_TIME=12
DISCOUNT_RATE_LR=DISCOUNT_RATE*2
DISCOUNT_RATE_HR=DISCOUNT_RATE*0.7
INCREASE_PRICE_ELECTRICITY = 0.05
CALIB = 0.7 # parameter to calibrate the acceleration of the process
NEIGHBOURING_FACTOR = 0.015# parameter to incorporate the effect of neighbours
ELASTICITY=0.03
MU = 0.1
PHI = 0.4
BETA_WEALTH = 0.1
BETA_INCOME = 1
GAMMA =  0
KAPPA =  1
K  = 1
ALPHA_0 =  0.3
ALPHA_X =  1
ALPHA_W =  1
ALPHA_FRAC =  0.7
TAU =  0.3
MORAN=0.9
BATERIA_CENTRAL=3 #kWh/kWp


# Simplified equation: -4917x3+9015x2-4812x+2737
class Consumidor(Agent):
    """
    Agent consumidor residencial
    """

    def __init__(self, model, unique_id, agent_type, riquesa, income, risk_aversion, demand, electricity_pool_price,
                 factor):
        """
        Create a new consumer.

        Args:
           x, y: Agent initial location.
           agent_type: Indicator for the agent's PV system (minority=1, majority=0)
        """
        super().__init__(unique_id, model)
        self.demand = demand
        self.electricity_pool_price = electricity_pool_price
        self._factor = factor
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
        self.yearspv = 0
        self.type = 0
        self.demand_tot = 0
        self.comunitat = 0
        self.direct_payback = 0
        self.income = income
        self.frac_neighbours = 0
        self.risk_aversion = risk_aversion
        self.instantiated_LCOE = 0.1
        self.instantiated_LCOE_base = 0.1
        self.cumulativecosts = 0
        self.operationinv = 0
        self.directcost = 0
        self.cumulativebase = 0
        self.centralbattery = 0
        self.costcentralbattery= 0
        self.previousfactor = 0
        self.lifecycle_battery_cost_1=0
        self.lifecycle_battery_central_cost_1 = 0
        self.lifecycle_battery_cost_2 = 0
        self.lifecycle_battery_central_cost_2 = 0
        self.operation_diff=0
        self.yearspv=0
        self.bat_compart=0
        # wealth_q, income_q, risk_averse, frac_neighbors, x_now
        self.total_factor = pv_willingness_factor_time(self.previousfactor,self.riquesa, self.income, risk_aversion,
                                                       self.frac_neighbours * MORAN)
        # ((self.riquesa / 2 - 0.1)*0.8 + (1 + self.factor)*0 + self.risk_aversion/2*0.3)*0.7)
        # if self.total_factor>1:
        #     self.total_factor=1
        # Build and keep a reusable PVbalanceindividual instance to avoid
        # reconstructing it at every step (major speed-up)
        self._pvi = PVbalanceindividual(self.demand, INCREASE_PRICE, self.electricity_pool_price, PV_FIELD_RES,
                                        BATTERY_RES, RATE_TYPE_RES, LATITUDE, LONGITUDE, SLOPE_RES, AZIMUT_RES,
                                        self._factor)
        (pv_field, battery, self.energy_result_global_res, self.economic_results_res, self.summary_res, \
         self.summary_econ_res, self.summary_environmental_res, self.initial_PV_CO2_res, \
         hourlyfix, economic_results_variable, economic_incomes_variable) = self._pvi._pvbalance()
        # initialising costs
        self.demand_tot = self.summary_res.iloc[0]['demand']
        self.kWp_c = (-113.5 * math.log(pv_field) + 2426.5) * pv_field * 0.9
        self.kWp_maint = 10 * pv_field
        self.bat_cost = 300 * battery
        self.pv_maint = pv_field * 10
        self.bat_maint = battery * 10
        self.years_life_cycle = YEARS_LIFE_CYCLE
        if BATERIA_CENTRAL>0:
            self.capital_pv = (self.kWp_c)
            self.battery_pv= 0
            self.bat_cost=0
            self.bat_compart=0
        else:
            self.capital_pv = (self.kWp_c)+self.bat_cost
            self.battery_pv = self.bat_cost
            self.bat_compart=0

        self.anual_var_costs = self.summary_econ_res.iloc[0]['WithPV']
        self.anual_base_var_costs = self.summary_econ_res.iloc[0]['WithoutPV']
        self.directcost = self.anual_base_var_costs / self.demand_tot
        increase1 = ((1 + INCREASE_PRICE_ELECTRICITY_LR) / (1 + DISCOUNT_RATE_LR))
        increase_costs1 = ((1 + INCREASE_PRICE) / (1 + DISCOUNT_RATE_LR))

        self.lifecycle_battery_cost_1 = sum(
            self.bat_cost * (1 + increase_costs1-1) ** (k * BATTERY_LIFE_TIME)
            for k in range((YEARS_LIFE_CYCLE // BATTERY_LIFE_TIME) + 1)
        )

        self.lifecycle_battery_central_cost_1 = sum(
            self.costcentralbattery * (1 + increase_costs1-1) ** (k * BATTERY_LIFE_TIME)
            for k in range((YEARS_LIFE_CYCLE // BATTERY_LIFE_TIME) + 1)
        )

        self.LCOE_res_cons = ((self.capital_pv + self.lifecycle_battery_cost_1 + self.lifecycle_battery_central_cost_1+
                               (self.anual_var_costs) * (1 - increase1 ** self.years_life_cycle) / (1 - increase1) +
                               (self.kWp_maint) * (1 - increase1 ** self.years_life_cycle) / (1 - increase1)) /
                              (self.demand_tot * (1 - increase1 ** self.years_life_cycle) / (1 - increase1)))

        Anualized_costs = ((self.anual_var_costs) * (1 - increase1 ** self.years_life_cycle) / (1 - increase1) +
                           (self.kWp_maint) * (1 - increase1 ** self.years_life_cycle) / (
                                   1 - increase1)) / self.years_life_cycle
        Anualized_base_costs = ((self.anual_base_var_costs) * (1 - increase1 ** self.years_life_cycle)
                                / (1 - increase1) / self.years_life_cycle)
        self.LCOE_base_res_cons = (
                (self.lifecycle_battery_central_cost_1+(self.anual_base_var_costs) * (1 - increase1 ** self.years_life_cycle) / (
                        1 - increase1)) /
                (self.demand_tot * (1 - increase1 ** self.years_life_cycle) / (1 - increase1)))

        self.payback_expected_cons = (self.capital_pv+self.costcentralbattery) / (Anualized_costs - Anualized_base_costs)

        # scenario2
        increase2 = ((1 + INCREASE_PRICE_ELECTRICITY_HR) / (1 + DISCOUNT_RATE_HR))
        increase_costs2 = ((1 + INCREASE_PRICE) / (1 + DISCOUNT_RATE_HR))
        self.lifecycle_battery_cost_2 = sum(
            self.bat_cost * (1 + increase_costs2-1) ** (k * BATTERY_LIFE_TIME)
            for k in range((YEARS_LIFE_CYCLE // BATTERY_LIFE_TIME) + 1)
        )

        self.lifecycle_battery_central_cost_2 = sum(
            self.costcentralbattery * (1 + increase_costs2-1) ** (k * BATTERY_LIFE_TIME)
            for k in range((YEARS_LIFE_CYCLE // BATTERY_LIFE_TIME) + 1)
        )
        self.LCOE_res_risk = ((self.capital_pv + self.lifecycle_battery_cost_2 + self.lifecycle_battery_central_cost_2
                               + (self.anual_var_costs) * (1 - increase2 ** self.years_life_cycle) / (1 - increase2) +
                               (self.kWp_maint) * (1 - increase2 ** self.years_life_cycle) / (1 - increase2)) /
                              (self.demand_tot * (1 - increase2 ** self.years_life_cycle) / (1 - increase2)))

        Anualized_costs = ((self.anual_var_costs+self.costcentralbattery) * (1 - increase2 ** self.years_life_cycle) / (1 - increase2) +
                           (self.kWp_maint) * (1 - increase2 ** self.years_life_cycle) / (
                                   1 - increase2)) / self.years_life_cycle
        Anualized_base_costs = ((self.anual_base_var_costs) * (1 - increase2 ** self.years_life_cycle)
                                / (1 - increase2) / self.years_life_cycle)
        self.LCOE_base_res_risk = (
                (self.lifecycle_battery_central_cost_2+(self.anual_base_var_costs) * (1 - increase2 ** self.years_life_cycle) / (
                        1 - increase2)) /
                (self.demand_tot * (1 - increase2 ** self.years_life_cycle) / (1 - increase2)))

        self.payback_expected_risk = (self.capital_pv) / (Anualized_costs - Anualized_base_costs)
        self.direct_payback = (self.capital_pv+self.lifecycle_battery_central_cost_2) / (-self.anual_var_costs + self.anual_base_var_costs)
        # real budget
        investment = 0
        operation = -(self.anual_var_costs + self.kWp_maint)

        self.LCOE = (self.total_factor * self.LCOE_res_cons + (1 - self.total_factor) * self.LCOE_res_risk) * self.CALIB
        self.payback_expected = (self.total_factor * self.payback_expected_cons + (
                    1 - self.total_factor) * self.payback_expected_risk)
        self.LCOE_base = (self.total_factor * self.LCOE_base_res_cons) + (
                    1 - self.total_factor) * self.LCOE_base_res_risk
        self.instantiated_LCOE = self.LCOE_base
        self.instantiated_LCOE_base = self.LCOE_base
        self.consumption = self.demand
        self.type = agent_type
        self.CALIB = CALIB
        """Si és un 0 no té fotovoltaica, si és un 1 si que en té"""

    def step(self, electricity_pool_price, bateria_usuari,step):
        self.operation = 0
        self.electricity_pool_price = electricity_pool_price
        self.frac_neighbours = 0
        self.centralbattery = bateria_usuari
        self.costcentralbattery = bateria_usuari
        self.kWp_c = self.kWp_c*(1+INCREASE_PRICE)
        self.bat_cost = self.bat_cost*(1+INCREASE_PRICE)
        self.pv_maint = self.pv_maint*(1+INCREASE_PRICE)
        self.bat_maint = self.bat_maint*(1+INCREASE_PRICE)
        self.previousfactor = self.total_factor
        self.bat_compart = bateria_usuari
        # Energy consumption is calculated socially, via price elasticity
        # We incorporate a factor to delay the decision. For two periods you have to be
        # Convinced of the benefits of PV before you decide to install it
        # Reuse the cached PVbalanceindividual object; update its references that
        # may change between steps (like demand and pool price)
        if hasattr(self, '_pvi'):
            self._pvi._demand = self.demand
            self._pvi._electricity_pool = self.electricity_pool_price
            (pv_field, battery, self.energy_result_global_res, self.economic_results_res, self.summary_res, \
             self.summary_econ_res, self.summary_environmental_res, self.initial_PV_CO2_res, \
             hourlyfix, economic_results_variable, economic_incomes_variable) = self._pvi._pvbalance()
        else:
            # Fallback (should not happen): construct once
            self._pvi = PVbalanceindividual(self.demand, INCREASE_PRICE, self.electricity_pool_price, PV_FIELD_RES,
                                            BATTERY_RES, RATE_TYPE_RES, LATITUDE, LONGITUDE, SLOPE_RES, AZIMUT_RES,
                                            self._factor)
            (pv_field, battery, self.energy_result_global_res, self.economic_results_res, self.summary_res, \
             self.summary_econ_res, self.summary_environmental_res, self.initial_PV_CO2_res, \
             hourlyfix, economic_results_variable, economic_incomes_variable) = self._pvi._pvbalance()

        # initialising costs
        # incorporate costs batteries in the base case and the others

        self.anual_var_costs = self.summary_econ_res.iloc[0]['WithPV']
        self.anual_base_var_costs = self.summary_econ_res.iloc[0]['WithoutPV']
        increase1 = ((1 + INCREASE_PRICE_ELECTRICITY_LR) / (1 + DISCOUNT_RATE_LR))
        increase_costs1 = ((1 + INCREASE_PRICE) / (1 + DISCOUNT_RATE_LR))

        self.lifecycle_battery_cost_1 = sum(
            self.battery_pv / (1 + increase_costs1) ** (k * BATTERY_LIFE_TIME)
            for k in range((YEARS_LIFE_CYCLE // BATTERY_LIFE_TIME) + 1)
        )

        self.lifecycle_battery_central_cost_1 = sum(
            self.costcentralbattery / (1 + increase_costs1) ** (k * BATTERY_LIFE_TIME)
            for k in range((YEARS_LIFE_CYCLE // BATTERY_LIFE_TIME) + 1)
        )

        self.LCOE_res_cons = ((self.capital_pv + self.lifecycle_battery_cost_1 + self.lifecycle_battery_central_cost_1+
                               (self.anual_var_costs) * (1 - increase1 ** self.years_life_cycle) / (1 - increase1) +
                               (self.kWp_maint) * (1 - increase1 ** self.years_life_cycle) / (1 - increase1)) /
                              (self.demand_tot * (1 - increase1 ** self.years_life_cycle) / (1 - increase1)))

        Anualized_costs = ((self.anual_var_costs) * (1 - increase1 ** self.years_life_cycle) / (1 - increase1) +
                           (self.kWp_maint) * (1 - increase1 ** self.years_life_cycle) / (
                                   1 - increase1)) / self.years_life_cycle
        Anualized_base_costs = ((self.anual_base_var_costs) * (1 - increase1 ** self.years_life_cycle)
                                / (1 - increase1) / self.years_life_cycle)
        self.LCOE_base_res_cons = (
                (self.lifecycle_battery_central_cost_1+(self.anual_base_var_costs) * (1 - increase1 ** self.years_life_cycle) / (
                        1 - increase1)) /
                (self.demand_tot * (1 - increase1 ** self.years_life_cycle) / (1 - increase1)))

        self.payback_expected_cons = (self.capital_pv+self.costcentralbattery) / (Anualized_costs - Anualized_base_costs)

        # scenario2
        increase2 = ((1 + INCREASE_PRICE_ELECTRICITY_HR) / (1 + DISCOUNT_RATE_HR))
        increase_costs2 = ((1 + INCREASE_PRICE) / (1 + DISCOUNT_RATE_HR))
        self.lifecycle_battery_cost_2 = sum(
            self.bat_cost / (1 + increase_costs2) ** (k * BATTERY_LIFE_TIME)
            for k in range((YEARS_LIFE_CYCLE // BATTERY_LIFE_TIME) + 1)
        )

        self.lifecycle_battery_central_cost_2 = sum(
            self.costcentralbattery / (1 + increase_costs2) ** (k * BATTERY_LIFE_TIME)
            for k in range((YEARS_LIFE_CYCLE // BATTERY_LIFE_TIME) + 1)
        )
        self.LCOE_res_risk = ((self.capital_pv + self.lifecycle_battery_cost_2 + self.lifecycle_battery_central_cost_2
                               + (self.anual_var_costs) * (1 - increase2 ** self.years_life_cycle) / (1 - increase2) +
                               (self.kWp_maint) * (1 - increase2 ** self.years_life_cycle) / (1 - increase2)) /
                              (self.demand_tot * (1 - increase2 ** self.years_life_cycle) / (1 - increase2)))

        Anualized_costs = ((self.anual_var_costs+self.costcentralbattery) * (1 - increase2 ** self.years_life_cycle) / (1 - increase2) +
                           (self.kWp_maint) * (1 - increase2 ** self.years_life_cycle) / (
                                   1 - increase2)) / self.years_life_cycle
        Anualized_base_costs = ((self.anual_base_var_costs) * (1 - increase2 ** self.years_life_cycle)
                                / (1 - increase2) / self.years_life_cycle)
        self.LCOE_base_res_risk = (
                (self.lifecycle_battery_central_cost_2+(self.anual_base_var_costs) * (1 - increase2 ** self.years_life_cycle) / (
                        1 - increase2)) /
                (self.demand_tot * (1 - increase2 ** self.years_life_cycle) / (1 - increase2)))

        self.payback_expected_risk = (self.capital_pv+self.bat_cost+self.costcentralbattery) / (-Anualized_costs + Anualized_base_costs)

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
                self.frac_neighbours += 0.25
        self.total_factor = pv_willingness_factor_time(self.previousfactor,self.riquesa, self.income, self.risk_aversion,
                                                       self.frac_neighbours * MORAN, year=step)
        self.cumulativebase += self.anual_base_var_costs
        self.instantiated_LCOE_base = self.cumulativebase / (step * self.demand_tot)
        self.operation_diff=0
        if self.type == 1:
            self.type = 1
            self.investment=0
            if ((self.yearspv+1) % BATTERY_LIFE_TIME) == 0:
                if BATERIA_CENTRAL==0:
                    self.investment = self.bat_cost
            self.operation = -(self.anual_var_costs + self.kWp_maint)
            self.operation_diff = -self.anual_base_var_costs - self.operation
            self.cumulativecosts += self.operation
            self.operationinv = self.operation + self.operation_diff
            self.cumulative += -self.investment - self.operation_diff
            self.yearspv += 1
            self.instantiated_LCOE = -self.cumulativecosts / (self.demand_tot * self.yearspv)
            self.capital_pv = -self.cumulative
            self.years_life_cycle = self.years_life_cycle - 1
            self.newpv = 0
            self.directcost = self.anual_base_var_costs / self.demand_tot
        # You decide to install PV when the cost of energy that you foresee is lower
        else:
            if (self.LCOE < self.LCOE_base) and (self.payback_expected < 35):
                if self.previouspv == 1:
                    self.type = 1
                    self.model.pvnum += 1
                    self.investment = self.capital_pv
                    self.cumulativecosts = -self.investment
                    self.cumulative += -self.investment
                    self.operation = -self.anual_base_var_costs
                    self.operation_diff=0
                    self.newpv = 1
                    self.instantiated_LCOE = self.LCOE_base
                    self.yearspv=0
                else:
                    self.previouspv = 1
                    self.investment = 0
                    self.cumulative += -self.investment
                    self.operation_diff=0
                    self.operation = -self.anual_base_var_costs
                    self.instantiated_LCOE = self.LCOE_base
                    self.yearspv=0
            else:
                self.previouspv = 0
                self.investment = 0
                self.cumulative += -self.investment
                self.operation_diff=0
                self.operation = -self.anual_base_var_costs
                self.instantiated_LCOE = self.LCOE_base
                self.yearspv=0

        if self.cumulative <= 0:
            self.payback_complete = 0
        else:
            self.payback_complete = 1

        self.LCOE = ((self.total_factor * self.LCOE_res_risk + (
                1 - self.total_factor) * self.LCOE_res_cons))
        # * self.CALIB)
        self.payback_expected = (self.total_factor * self.payback_expected_risk + (
                1 - self.total_factor) * self.payback_expected_cons) + self.yearspv
        self.LCOE_base = (self.total_factor * self.LCOE_base_res_risk) + (
                1 - self.total_factor) * self.LCOE_base_res_cons




# from pvgistools import pvgis

@dataclass
class Battery:
    efficiency: float = field(metadata={'units': '-'})
    capacity: float = field(metadata={'units': 'kW'})
    discharge_power: float = field(metadata={'units': 'kWh'})
    charge_power: float = field(metadata={'units': 'kWh'})
    initial_SOC: float = field(metadata={'units': 'kW'})
    DOD: float = field(metadata={'units': 'kW'})
    bat_capacity_cost: float = field(default=500, metadata={'units': '€/kW'})
    bat_power_cost: float = field(default=500, metadata={'units': '€/kWh'})
    bat_maintenance_cost: float = field(default=10, metadata={'units': '€/kWh·year'})


@dataclass
class PVField:
    efficiency: float = field(metadata={'units': '-'})
    yearly_module_degradation: float = field(metadata={'units': '-'})
    kWp_cost: float = field(default=900, metadata={'units': '€/kWp'})
    pv_maintenance_cost: float = field(default=10, metadata={'units': '€/kWp·year'})
    kWp: float = field(default=None, metadata={'units': 'kWp'})
    m2: float = field(default=None, metadata={'units': 'm2'})
    ratio_kWp: float = field(default=0.20334, metadata={'units': 'kWp/m2'})

    def __post_init__(self):
        if self.kWp is None and self.m2 is not None:
            self.kWp = self.m2 * self.ratio_kWp
        elif self.m2 is None and self.kWp is not None:
            pass
        else:
            print('The PVField class requires kWp OR m2 and kWp_ratio')


@dataclass
class EconomicParameters:
    years: int = 20
    rate: float = 0.02
    inflation: float = 0.03
    IPC_electricity: float = 0.0075


@dataclass
class EnvironmentalParameters:
    emission_factor: float = field(default=0.000246, metadata={'units': 'TCO2/kW'})


@dataclass
class ElectricRate:
    index: object() = field(metadata={'units': 'hours'})
    rate_type: int
    PeakIniSummer: int = None
    PeakIniWinter: int = None
    PeakEndSummer: int = None
    PeakEndWinter: int = None
    PeakPriceSummer: float = None
    PeakPriceWinter: float = None
    ValleyPriceSummer: float = None
    ValleyPriceWinter: float = None
    SuperValleyIniSummer: int = None
    SuperValleyIniWinter: int = None
    SuperValleyEndSummer: int = None
    SuperValleyEndWinter: int = None
    SuperValleyPriceSummer: float = None
    SuperValleyPriceWinter: float = None
    FlatRate: float = None
    curve: object() = None
    PVPC: object() = None

    def __post_init__(self):
        if self.rate_type == 0:
            self.electricity_price = self.curve
        elif self.rate_type == 1:
            self.electricity_price = pd.Series(self.FlatRate, index=self.index)
        elif self.rate_type == 2:
            self.electricity_price = rate_2(self.index,
                                            self.PeakIniSummer,
                                            self.PeakIniWinter,
                                            self.PeakEndSummer,
                                            self.PeakEndWinter,
                                            self.ValleyPriceSummer,
                                            self.ValleyPriceWinter,
                                            self.PeakPriceSummer,
                                            self.PeakPriceWinter)

        elif self.rate_type == 3:
            self.electricity_price = rate_3(self.index,
                                            self.PeakIniSummer,
                                            self.PeakIniWinter,
                                            self.PeakEndSummer,
                                            self.PeakEndWinter,
                                            self.ValleyPriceSummer,
                                            self.ValleyPriceWinter,
                                            self.PeakPriceSummer,
                                            self.PeakPriceWinter,
                                            self.SuperValleyIniSummer,
                                            self.SuperValleyIniWinter,
                                            self.SuperValleyEndSummer,
                                            self.SuperValleyEndWinter,
                                            self.SuperValleyPriceSummer,
                                            self.SuperValleyPriceWinter)
        elif self.rate_type == 4:
            self.electricity_price = rate_4(self.index, self.PVPC)
        else:
            print('There is no rate assigned to rate_type = {}.\n '
                  'Type of rate 0: Curve.\n'
                  'Type of rate 1: Flat Rate.\n'
                  ' Type of rate 2: 2 periods - Peak or Valley.\n'
                  ' Type of rate 3: 3 periods - Peak, Valley or SuperValley.'.format(self.rate_type))


@dataclass
class Users_tec:
    fixed_coefficient: float
    name: str
    battery: object() = None


@dataclass
class Users:
    fixed_coefficient: float
    name: str
    electricity_price: object()
    surplus_price: object()
    battery: object() = None


class PVbalanceindividual:
    """Simulación y resultados energéticos
    Para realizar la simulación energética horaria se utiliza community.Fixed_Coefficient_SelfConsumption. Los parámetros necesarios son el indice ìndex, la demanda demand y la producción pv. La siguiente tabla muestra un resumen anual de resultados, las variables que se muestran son las siguientes:
    La producción de cada usuario users_pv.
    La energía de la fotovoltaica enviada a los usuarios pv2inv.
    La energía de la red que cubre la demanda de los usuarios grid2load.
    Energía de la fotovoltaica que cubre la demandainv2load.
    Energía de la fotovoltaica que se envia a la red inv2grid."""

    def __init__(self, demand, increaseprice, electricity_pool_price, pv_field, battery, rate_type,
                 latitude, longitude, slope, azimut, factor):
        self._demand = demand
        self._increaseprice = increaseprice
        self._electricity_pool = electricity_pool_price
        self._pv_field = pv_field
        self._battery = battery
        self._rate_type = 4
        self._latitude = latitude
        self._longitude = longitude
        self._slope = slope
        self._azimuth = azimut
        self._factor = factor
        self._YEARS = YEARS_LIFE_CYCLE
        self._DISCOUNTRATE = DISCOUNT_RATE
        self._INCREASE_PRICE = INCREASE_PRICE
        self._INCREASE_ELECTRICITY_PRICE_LR = INCREASE_PRICE_ELECTRICITY_LR
        self._INCREASE_ELECTRICITY_PRICE_HR = INCREASE_PRICE_ELECTRICITY_HR
        # todo: index not necessary, adjust
        # Use cached index creation to avoid recomputation and speed up init
        self._index = create_index_with_time_change(start='01-01-2019',
                                                    end='31-12-2019',
                                                    first_hours=1,
                                                    second_hours=-1,
                                                    first_date='31-03-2019 2:00:00',
                                                    second_date='27-10-2019 2:00:00')
        # Precompute energy flows once since they only depend on demand, PV, and battery
        # (not on electricity prices). This drastically reduces per-step cost.
        self._energy_result_global = None
        self._community = None
        self._precalc_energy()

    def _precalc_energy(self):
        if self._energy_result_global is not None and self._community is not None:
            return
        energy_result_global, community = self._pvcalc()
        self._energy_result_global = energy_result_global
        self._community = community

    def _recompute_energy(self):
        """Force recomputation of energy flows using current demand/PV/battery.
        Use when the demand profile changes (e.g., due to central battery shift)."""
        energy_result_global, community = self._pvcalc()
        self._energy_result_global = energy_result_global
        self._community = community

    def _pvcalc(self):
        # The objective of this part of the code is to calculate the energy balance of PV, as well as the incomes,
        # depending on the typology of rate and production/consumption
        # todo: change element fields to catalog structure
        PV_field_tec = PVField(efficiency=0.98,
                               yearly_module_degradation=0.01,
                               kWp=self._pv_field)
        Battery_REAL_tec = Battery(efficiency=0.93,
                                   capacity=self._battery,
                                   discharge_power=self._battery,
                                   charge_power=self._battery,
                                   initial_SOC=self._battery,
                                   DOD=self._battery * 0.2)

        # Creation of PV production from PV gis, with the characteristics of the elements initialised
        pvstring = total_production_from_radiation(index=self._index,
                                                   lat=self._latitude,
                                                   lon=self._longitude,
                                                   kWp=self._pv_field,
                                                   bat=self._battery,
                                                   angle=self._slope,
                                                   aspect=self._azimuth,
                                                   Path=r'C:\Users\oriol.gavalda\Downloads\PVGIS2.csv')
        # Creation of energy community concept
        users_fixed_coefficient = [1]
        n_users = 1
        user_name = ['user1']
        users = [Users_tec(name=user_name[i],
                           fixed_coefficient=users_fixed_coefficient[i]
                           ) for i in range(n_users)]
        # Creation of a community to take into account the energy aspects
        community = Community(users=users,
                              PV_field=PV_field_tec,
                              battery=Battery_REAL_tec,
                              Pool=True)
        # battery=Battery_REAL,
        energy_result_global = community.Fixed_Coefficient_SelfConsumption(index=self._index,
                                                                           pv=pvstring,
                                                                           demand=(self._demand))
        energy_result_global['grid2load'].fillna(0, inplace=True)
        return energy_result_global, community

    def _pvbalance(self):
        # Incorporation of costs. Costs part. Separate in new function?
        # We establish the CAPEX and maintenance of PV cost, depending on the size of the PV field
        # todo: put the coefficients of the equation outside
        kWp_c = (-113.5 * math.log(self._pv_field) + 2426.5) * self._pv_field * 0.8
        kWp_maint = 10 * self._pv_field
        bat_cost = 300 * self._battery
        pv_maint = self._pv_field * 10
        bat_maint = self._battery * 10
        # Use cached precomputed energy flows
        energy_result_global = self._energy_result_global
        community = self._community

        # Definition of electrical rates, using different methodologies. EU methodology
        # todo:Convert this part to xml xml

        if self._rate_type == 1:
            rate = ElectricRate(self._index, rate_type=2, PeakIniSummer=13, PeakIniWinter=12, PeakEndSummer=23,
                                PeakEndWinter=22,
                                PeakPriceSummer=0.257, PeakPriceWinter=0.257, ValleyPriceSummer=0.257,
                                ValleyPriceWinter=0.257,
                                SuperValleyIniSummer=None, SuperValleyIniWinter=None, SuperValleyEndSummer=None,
                                SuperValleyEndWinter=None, SuperValleyPriceSummer=None, SuperValleyPriceWinter=None,
                                curve=None).electricity_price

        elif self._rate_type == 2:
            rate = ElectricRate(self._index, rate_type=3, PeakIniSummer=13, PeakIniWinter=12, PeakEndSummer=23,
                                PeakEndWinter=22,
                                PeakPriceSummer=0.101, PeakPriceWinter=0.132, ValleyPriceSummer=0.13,
                                ValleyPriceWinter=0.101,
                                SuperValleyIniSummer=5, SuperValleyIniWinter=5, SuperValleyEndSummer=7,
                                SuperValleyEndWinter=7,
                                SuperValleyPriceSummer=0.06, SuperValleyPriceWinter=0.06, curve=None).electricity_price


        elif self._rate_type == 3:
            rate = ElectricRate(self._index, rate_type=3, PeakIniSummer=13, PeakIniWinter=12, PeakEndSummer=23,
                                PeakEndWinter=22,
                                PeakPriceSummer=0.147, PeakPriceWinter=0.202, ValleyPriceSummer=0.18,
                                ValleyPriceWinter=0.147,
                                SuperValleyIniSummer=5, SuperValleyIniWinter=5, SuperValleyEndSummer=7,
                                SuperValleyEndWinter=7,
                                SuperValleyPriceSummer=0.06, SuperValleyPriceWinter=0.06, curve=None).electricity_price

        else:
            rate = ElectricRate(self._index, PVPC=self._electricity_pool * PRICE_FACTOR, rate_type=4, PeakIniSummer=13,
                                PeakIniWinter=12,
                                PeakEndSummer=23, PeakEndWinter=22, PeakPriceSummer=0.147, PeakPriceWinter=0.202,
                                ValleyPriceSummer=0.18, ValleyPriceWinter=0.147, SuperValleyIniSummer=5,
                                SuperValleyIniWinter=5, SuperValleyEndSummer=7, SuperValleyEndWinter=7,
                                SuperValleyPriceSummer=0.06, SuperValleyPriceWinter=0.06, curve=None)

        if self._rate_type == 4:
            rate = pd.DataFrame(rate.PVPC)
        else:
            rate = pd.DataFrame(rate)

        # todo: change yearly fix by type of user
        # Vectorized creation of hourly fixed costs (avoid Python loop over hours)
        hours = len(self._index)
        if self._rate_type == 3:
            hourly_value = 4000 / hours
        else:
            hourly_value = 90 / hours
        hourlyfix = pd.DataFrame({0: pd.Series(hourly_value, index=self._index)})
        # todo:Convert this part to xml, with the decided variables

        # Creation of the factor to incorporate the duck curve. It will be individual. Economic analysis will be individual

        # Precreate a unit factor aligned to index
        factor = pd.DataFrame({0: pd.Series(1.0, index=self._index)})
        rate.columns = [0]
        rate = rate * factor
        electrical_market = self._electricity_pool
        consumer_tariffs = (electrical_market + FIX_COST) * (1 + ELECTRICITY_TAXES)

        # electrical_market = pd.DataFrame(electrical_market)

        # Initialising dataframes for operational costs
        economic_results = pd.DataFrame()
        economic_results_variable = pd.DataFrame()
        economic_incomes_variable = pd.DataFrame()
        # Calculating hourly values of imported electricity and exported electricity scenario PV
        economic_results_variable[0] = energy_result_global['grid2load'] * consumer_tariffs['pool']
        economic_incomes_variable[0] = energy_result_global['inv2grid'] * electrical_market['pool']
        # Variable containing the yearly results from the balance
        economic_results[0] = hourlyfix[0] + economic_results_variable[0] - economic_incomes_variable[0]
        # Calculating hourly values of imported electricity and exported electricity scenario without PV
        economic_results_variable[1] = energy_result_global['demand'] * consumer_tariffs['pool']
        economic_incomes_variable[1] = 0
        economic_results[1] = hourlyfix[0] + economic_results_variable[1]
        economic_results.columns = ['WithPV', 'WithoutPV']
        economic_results_variable.columns = ['WithPV', 'WithoutPV']
        economic_incomes_variable.columns = ['WithPV', 'WithoutPV']
        summary = pd.DataFrame(index=community.users, columns=energy_result_global.keys())
        summary_econ = pd.DataFrame(index=community.users, columns=economic_results.keys())
        summary_econ_var_cost = pd.DataFrame(index=community.users, columns=economic_results.keys())
        summary_econ_var_income = pd.DataFrame(index=community.users, columns=economic_results.keys())

        # here only trying to assign results. Look for a simpler way to do it

        for i in energy_result_global.keys():
            summary[i] = round(energy_result_global[i].sum(), 4)
        keys = (economic_results.columns)
        for i in economic_results_variable.keys():
            summary_econ_var_cost[i] = round(economic_results_variable[i].sum(), 4)
        for i in economic_incomes_variable.keys():
            summary_econ_var_income[i] = round(economic_incomes_variable[i].sum(), 4)
        for i in economic_results.keys():
            summary_econ[i] = round(economic_results[i].sum(), 4)

        # environmental calculations for PV
        environmental_results = pd.DataFrame()
        environmental_results[0] = energy_result_global['grid2load'] * ELECTRICITY_CO2_FACTOR_SELF - \
                                   energy_result_global['inv2grid'] * ELECTRICITY_CO2_FACTOR_OUT
        environmental_results[1] = energy_result_global['inv2load'] * ELECTRICITY_CO2_FACTOR_SELF + \
                                   energy_result_global['grid2load'] * ELECTRICITY_CO2_FACTOR_OUT
        kWp_CO2 = self._pv_field * EMBODIED_ENERGY_PV + self._battery * EMBODIED_ENERGY_BATTERY
        environmental_initial_PV = kWp_CO2
        environmental_results.columns = ['WithPV', 'WithoutPV']
        summary_environmental = pd.DataFrame(index=['user1'], columns=environmental_results.keys())
        for i in environmental_results.keys():
            summary_environmental[i] = round(environmental_results[i].sum(), 4)
        # return (self._pv_field, self._battery, energy_result_global,economic_results, summary, summary_econ, summary_environmental,
        #         environmental_initial_PV, hourlyfix,economic_results_variable,economic_incomes_variable)
        return (self._pv_field, self._battery, energy_result_global, economic_results, summary, summary_econ,
                summary_environmental,
                environmental_initial_PV, hourlyfix, economic_results_variable, economic_incomes_variable)


@dataclass
class Community:
    users: list  # list of objects 'user'
    PV_field: object()
    Pool: bool = False
    dynamic_sc: bool = False
    dynamic_battery: bool = False
    compensation_price: float = None
    battery: object() = None

    def __post_init__(self):

        # if self.Pool:
        #     self.surplus_price = self.users[0].surplus_price
        # else:
        #     self.surplus_price = [j.surplus_price for i, j in enumerate(self.users)]
        #
        # self.user_names = pd.Index([j.name for i, j in enumerate(self.users)])
        #
        # self.electricity_price = pd.DataFrame()
        # for i,j in zip(self.user_names, self.users):
        #     self.electricity_price[i] = j.electricity_price

        self.fixed_coefficient = pd.Series([j.fixed_coefficient for i, j in enumerate(self.users)],
                                           index=[j.name for i, j in enumerate(self.users)])

        if self.dynamic_sc is False:
            data = [[j.battery.efficiency,
                     j.battery.capacity,
                     j.battery.bat_capacity_cost,
                     j.battery.discharge_power,
                     j.battery.charge_power,
                     j.battery.bat_power_cost,
                     j.battery.bat_maintenance_cost,
                     j.battery.initial_SOC,
                     j.battery.DOD]
                    for i, j in enumerate(self.users) if j.battery is not None]

            if len(data) != 0:
                self.battery = pd.DataFrame(data,
                                            columns=['efficiency', 'capacity', 'discharge_power',
                                                     'charge_power', 'initial_SOC', 'DOD'],
                                            index=self.user_names)

    def Fixed_Coefficient_SelfConsumption(self, index, pv, demand):

        return FixedCoefficientSelfConsumption(community=self,
                                               index_TC=index,
                                               user_name=self.users[0].name,
                                               pv=pv,
                                               demand=demand)

def FixedCoefficientSelfConsumption(community, index_TC, user_name, pv, demand,
                                    timestep_hours=1.0):
    """
    Robust hourly PV + battery dispatch simulator.
    - pv, demand: pandas.Series with power in kW. They may have any DatetimeIndex;
      function will reindex to index_TC (pd.DatetimeIndex).
    - battery: object or None. If not None, expected attributes:
        .capacity             (kWh)
        .efficiency           (round-trip efficiency or single-efficiency, 0..1)
        .charge_power         (kW)  (max charge power)
        .discharge_power      (kW)  (max discharge power)
        .DOD                  (depth-of-discharge fraction, 0..1)  # fraction that can be discharged
        .initial_SOC          (either kWh or fraction <=1; handled below)
    - community.PV_field.efficiency is inverter efficiency (0..1)
    - index_TC: an iterable of timestamps (start..end); will be converted to DatetimeIndex
    - returns a dict of Series (flows) indexed by index_TC (no in-place mutation)
    """

    # --- prepare index and inputs (do not mutate inputs) ---
    index = pd.DatetimeIndex(index_TC)
    pv = pv.copy().reindex(index).fillna(0).astype(float)
    demand = demand.copy().reindex(index).fillna(0).astype(float)

    n_inv = float(community.PV_field.efficiency)  # inverter efficiency (0..1)
    battery = community.battery

    # No battery case: simple flows
    if battery is None:
        # pv available at panel (kW) -> inverter input limited by inverter input? We'll assume pv is already at inverter input
        # pv2inv = min(pv, demand / n_inv)  # amount of PV (kW) that inverter will convert to meet load demand (at inverter input side)
        pv2inv = np.minimum(pv, demand / n_inv)

        inv2load = pv2inv * n_inv  # after inverter losses (kW)
        grid2load = np.maximum(demand - inv2load, 0)
        inv2grid = np.maximum(pv - pv2inv, 0) * n_inv  # excess PV fed to grid after inverter

        # Return copies indexed to index_TC (already done)

        return {
            'demand': demand,
            'users_pv': pv,
            'pv2inv': pd.Series(pv2inv, index=index),
            'inv2load': pd.Series(inv2load, index=index),
            'grid2load': pd.Series(grid2load, index=index),
            'inv2grid': pd.Series(inv2grid, index=index)
        }

    # --- Battery case ---
    # Extract battery params and normalize units
    else:
        cap_kwh = float(battery.capacity)
        roundtrip_eff = float(battery.efficiency)  # if this is per-direction eff you'd adjust; we'll split equally
        # split roundtrip into charge/discharge sqrt approximation if single eff given
        if 0 < roundtrip_eff <= 1:
            eff_charge = eff_discharge = np.sqrt(roundtrip_eff)
        else:
            eff_charge = eff_discharge = 1.0

        max_charge_kw = battery.charge_power if battery.charge_power is not None else cap_kwh / timestep_hours
        max_discharge_kw = battery.discharge_power if battery.discharge_power is not None else cap_kwh / timestep_hours

        # DOD interpreted as fraction (0..1) of capacity that can be discharged.
        # Minimum allowed SOC (kWh) is (1 - DOD) * capacity
        DOD_frac = float(battery.DOD)
        min_soc_kwh = (1.0 - DOD_frac) * cap_kwh

        # initial SOC: accept fraction (<=1) or absolute kWh (>1)
        init = float(battery.initial_SOC)
        if init <= 1.0:
            soc0 = init * cap_kwh
        else:
            soc0 = init
        soc0 = np.clip(soc0, min_soc_kwh, cap_kwh)

        # Prepare result containers
        pv2inv = pd.Series(0.0, index=index)
        inv2load = pd.Series(0.0, index=index)
        grid2load = pd.Series(0.0, index=index)
        inv2grid = pd.Series(0.0, index=index)
        pv2store = pd.Series(0.0, index=index)
        store2inv = pd.Series(0.0, index=index)
        soc = pd.Series(0.0, index=index)

        soc.iloc[0] = soc0

        # Iterate hourly (explicit Euler)
        for t_idx in range(len(index)):
            t = index[t_idx]
            pv_available_kw = pv.iloc[t_idx]  # kW
            load_kw = demand.iloc[t_idx]  # kW

            # 1) Use PV to meet load first (at inverter side)
            # PV must be provided to inverter input; inverter outputs pv_inverter_output = pv2inv * n_inv
            pv2inv_kw = min(pv_available_kw, load_kw / n_inv)
            inv2load_kw = pv2inv_kw * n_inv
            remaining_load_kw = max(load_kw - inv2load_kw, 0.0)

            # 2) If PV exceeds load, excess PV can charge battery or go to grid
            pv_excess_kw = max(pv_available_kw - pv2inv_kw, 0.0)

            # 3) Battery discharge to meet remaining load (limited by SOC and discharge power)
            # energy available to discharge (kWh) = soc - min_soc_kwh
            energy_avail_kwh = max(soc.iloc[t_idx] - min_soc_kwh, 0.0)
            # convert to equivalent power for 1-hour timestep: max_discharge_kw limited also by energy leftover
            max_discharge_allowed_kw = min(max_discharge_kw, energy_avail_kwh / max(timestep_hours, 1e-9))
            # requested discharge power at battery terminal to meet remaining_load_kw (account for discharge efficiency -> battery must discharge more to deliver load)
            # needed battery terminal power = remaining_load_kw / (n_inv * eff_discharge)  if we consider inverter losses after battery too.
            # For simplicity, assume battery -> inverter -> load: battery supplies DC, then inverter converts with efficiency n_inv
            # To supply X kW AC to load from battery, battery must discharge X / (n_inv * eff_discharge) kW.
            if remaining_load_kw > 0:
                required_batt_terminal_kw = remaining_load_kw / (n_inv * eff_discharge)
                batt_discharge_kw = min(required_batt_terminal_kw, max_discharge_allowed_kw)
                # energy removed from battery this hour (kWh):
                energy_discharged_kwh = batt_discharge_kw * timestep_hours
                # AC delivered from battery after efficiencies:
                delivered_from_batt_to_load_kw = batt_discharge_kw * eff_discharge * n_inv
            else:
                batt_discharge_kw = 0.0
                energy_discharged_kwh = 0.0
                delivered_from_batt_to_load_kw = 0.0

            # 4) If pv_excess exists, charge battery (limited by charge power and remaining capacity)
            remaining_capacity_kwh = cap_kwh - soc.iloc[t_idx]
            # max charge allowed in kW for the timestep also limited by remaining_capacity
            max_charge_allowed_kw = min(max_charge_kw, remaining_capacity_kwh / max(timestep_hours, 1e-9))
            # Available PV for charging is pv_excess_kw (kW)
            # When charging, PV must supply battery terminal power; because of charge efficiency, actual stored energy = pv_charge_kw * eff_charge * timestep
            pv_charge_kw = min(pv_excess_kw, max_charge_allowed_kw)
            energy_charged_kwh = pv_charge_kw * eff_charge * timestep_hours

            # 5) If PV insufficient and battery has headroom (rare: can also import from grid to charge - not done here)
            # 6) Compute grid import: remaining load after PV and battery
            ac_from_pv_kw = inv2load_kw
            ac_from_batt_kw = delivered_from_batt_to_load_kw
            net_ac_supplied = ac_from_pv_kw + ac_from_batt_kw
            grid_import_kw = max(load_kw - net_ac_supplied, 0.0)

            # 7) inv2grid = leftover PV that is not used for charge (if battery cannot accept full pv_charge_kw)
            pv_used_for_charge_kw = pv_charge_kw
            pv_sent_to_grid_kw = pv_excess_kw - pv_used_for_charge_kw
            inv2grid_kw = max(pv_sent_to_grid_kw * n_inv, 0.0)

            # 8) update SOC for next timestep (explicit)
            soc_next = soc.iloc[t_idx] - energy_discharged_kwh + energy_charged_kwh
            soc_next = np.clip(soc_next, min_soc_kwh, cap_kwh)

            # Write results
            pv2inv.iloc[t_idx] = pv2inv_kw
            inv2load.iloc[t_idx] = inv2load_kw
            grid2load.iloc[t_idx] = grid_import_kw
            store2inv.iloc[t_idx] = batt_discharge_kw  # battery terminal kW discharged
            pv2store.iloc[t_idx] = pv_charge_kw
            inv2grid.iloc[t_idx] = inv2grid_kw
            soc.iloc[t_idx] = soc.iloc[t_idx]  # already set for first element

            # set next SOC if exists, else keep final
            if t_idx + 1 < len(index):
                soc.iloc[t_idx + 1] = soc_next
            else:
                soc.iloc[t_idx] = soc_next  # final hour updated

        # prepare outputs (AC flows for inv2load and inv2grid are already in kW AC)
        return {
            'demand': demand,
            'users_pv': pv,
            'pv2inv': pv2inv,
            'pv2store': pv2store,
            'store2inv': store2inv,
            'inv2load': inv2load + store2inv * eff_discharge * n_inv,  # double-check semantics if you want separation
            'grid2load': grid2load,
            'inv2grid': inv2grid,
            'SOC': soc
        }

@lru_cache(maxsize=8)
def create_index_with_time_change(start, end, first_hours=None, second_hours=None, first_date=None, second_date=None):
    if first_hours is None or second_hours is None or first_date is None or second_date is None:
        index = pd.date_range(start=start, end=str(end) + ' 23:00:00', freq='h')
    else:
        index_1 = pd.date_range(start=start, end=first_date, freq='h')
        index_2 = pd.date_range(start=index_1[-1] + timedelta(hours=1 + first_hours),
                                end=second_date, freq='h')
        index_3 = pd.date_range(start=index_2[-1] + timedelta(hours=1 + second_hours),
                                end=end + ' 23:00:00', freq='h')
        index = index_1.append(index_2).append(index_3)
    return index


def rate_2(index, peak_ini_summer, peak_ini_winter,
           peak_end_summer, peak_end_winter, valley_price_summer, valley_price_winter,
           peak_price_summer, peak_price_winter):
    season = pd.Series(index=pd.Timestamp(index), dtype=object)
    valley_or_peak = pd.Series(index=index, dtype=object)
    electricity_price = pd.Series(index=index, dtype=float)
    season.loc[str(index.year[0]) + '-06-22': str(index.year[0]) + '-12-21'] = 'summer'
    season.loc[index[season == 0]] = 'winter'

    p_ini_s = index.hour >= peak_ini_summer
    p_end_s = index.hour <= peak_end_summer
    season_s = season == 'summer'

    p_ini_w = index.hour >= peak_ini_winter
    p_end_w = index.hour <= peak_end_winter
    season_w = season == 'winter'

    valley_or_peak.loc[index[p_ini_s & p_end_s & season_s]] = 'peak'
    valley_or_peak.loc[index[p_ini_w & p_end_w & season_w]] = 'peak'

    valley_or_peak.loc[index[valley_or_peak == 0]] = 'valley'

    v_or_p_peak = valley_or_peak == 'peak'
    v_or_p_valley = valley_or_peak == 'valley'

    electricity_price.loc[index[v_or_p_peak & season_s]] = peak_price_summer
    electricity_price.loc[index[v_or_p_peak & season_w]] = peak_price_winter

    electricity_price.loc[index[v_or_p_valley & season_s]] = valley_price_summer
    electricity_price.loc[index[v_or_p_valley & season_w]] = valley_price_winter

    return electricity_price


def rate_3(index, peak_ini_summer, peak_ini_winter, peak_end_summer, peak_end_winter,
           valley_price_summer, valley_price_winter, peak_price_summer, peak_price_winter,
           super_valley_ini_summer, super_valley_ini_winter, super_valley_end_summer, super_valley_end_winter,
           super_valley_price_summer, super_valley_price_winter):
    season = pd.Series(index=index, dtype=object).fillna(0)

    valley_or_peak = pd.Series(index=index, dtype=object).fillna(0)
    electricity_price = pd.Series(index=index, dtype=object).fillna(0)

    season.loc[str(index.year[0]) + '-06-22': str(index.year[0]) + '-12-21'] = 'summer'
    season.loc[index[season == 0]] = 'winter'

    p_ini_s = index.hour >= peak_ini_summer
    p_end_s = index.hour <= peak_end_summer
    p_ini_w = index.hour >= peak_ini_winter
    p_end_w = index.hour <= peak_end_winter

    sv_ini_s = index.hour >= super_valley_ini_summer
    sv_end_s = index.hour <= super_valley_end_summer
    sv_ini_w = index.hour >= super_valley_ini_winter
    sv_end_w = index.hour <= super_valley_end_winter

    season_s = season == 'summer'
    season_w = season == 'winter'

    valley_or_peak.loc[index[p_ini_s & p_end_s & season_s]] = 'peak'
    valley_or_peak.loc[index[p_ini_w & p_end_w & season_w]] = 'peak'

    valley_or_peak.loc[index[sv_ini_s & sv_end_s & season_s]] = 'super_valley'
    valley_or_peak.loc[index[sv_ini_w & sv_end_w & season_w]] = 'super_valley'

    valley_or_peak.loc[index[valley_or_peak == 0]] = 'valley'

    v_or_p_peak = valley_or_peak == 'peak'
    v_or_p_valley = valley_or_peak == 'valley'
    sv_or_p_valley = valley_or_peak == 'super_valley'

    electricity_price.loc[index[v_or_p_peak & season_s]] = peak_price_summer
    electricity_price.loc[index[v_or_p_peak & season_w]] = peak_price_winter

    electricity_price.loc[index[v_or_p_valley & season_s]] = valley_price_summer
    electricity_price.loc[index[v_or_p_valley & season_w]] = valley_price_winter

    electricity_price.loc[index[sv_or_p_valley & season_s]] = super_valley_price_summer
    electricity_price.loc[index[sv_or_p_valley & season_w]] = super_valley_price_winter

    return electricity_price


def rate_4(index, electricity_price):
    electricity_price_2 = pd.Series(index=index, dtype=object).infer_objects(copy=False).fillna(0)
    electricity_price_2 = electricity_price
    electricity_price_2.rename(columns={'pool': None}, inplace=True)
    electricity_price_2 = electricity_price_2.stack()
    return electricity_price_2


def total_production_from_radiation(index, lat, lon, kWp, bat, angle, aspect, Path):
    """Return hourly PV production series indexed by `index`.

    Performance notes:
    - The original implementation re-read the same CSV and recomputed the same
      transformation on every call, which is very costly because it is invoked
      per agent and per step. We cache the computed PV values once and only
      reindex for subsequent calls.
    - Current computation only depends on global PV_FIELD_RES and the CSV file
      contents; the parameters are preserved for API compatibility.
    """
    # Module-level caches to avoid repeated CSV IO and vector ops
    global _PVGIS_P_CACHE, _PV_BASE_VALUES_CACHE
    try:
        _PVGIS_P_CACHE
    except NameError:
        _PVGIS_P_CACHE = None
    try:
        _PV_BASE_VALUES_CACHE
    except NameError:
        _PV_BASE_VALUES_CACHE = None

    # Load CSV once
    if _PVGIS_P_CACHE is None:
        # from pvgistools.pvgistools import pvgis
        # pv_df = pvgis(lat=lat, lon=lon, peakpower=kWp, angle=angle, aspect=aspect)
        # pv_df.to_csv(Path, sep=',')
        pv_df = pd.read_csv(r'C:\Users\oriol\Downloads\PVGIS2.csv')
        # Store the base P column as numpy array for speed
        _PVGIS_P_CACHE = pv_df['P'].to_numpy()

    # Compute and cache the transformed PV values once (scaled and shifted)
    if _PV_BASE_VALUES_CACHE is None:
        factorpv = PV_FIELD_RES / 3
        # Convert to kW, shift by 1 hour, and fill NaN with 0
        base_series = pd.Series(_PVGIS_P_CACHE) * factorpv / 1000.0
        base_series = base_series.shift(1).fillna(0)
        _PV_BASE_VALUES_CACHE = base_series.to_numpy()

    # Create a Series with the requested index using cached values
    pv = pd.Series(_PV_BASE_VALUES_CACHE.copy())
    pv.index = index
    return pv


def Avoided_Emissions_CO2(inv2load, emission_factor):
    emissions = pd.DataFrame(emission_factor * inv2load.sum(), columns=['Avoided Emissions TCO2/year'])
    emissions.loc['TOTAL', :] = round(emissions.sum(), 3)
    return emissions


def export_results_xlsx_fixed_with_battery(filename,
                                           energy_result,
                                           economic_result,
                                           environmental_result,
                                           community,
                                           economic_parameters,
                                           environmental_parameters,
                                           Pool):
    # Energy results
    data = [round(energy_result[i], 6) for i in list(energy_result.keys())]
    title_sheet = list(energy_result.keys())

    # Summery sheet
    summery = pd.DataFrame(index=data[0].columns, columns=title_sheet)
    for i, j in enumerate(data):
        summery[title_sheet[i]] = round(j.sum(), 4)
    summery.loc['TOTAL', :] = round(summery.sum(), 4)
    data = [summery] + data
    title_sheet = ['summery'] + title_sheet

    # Economic result
    data = [round(economic_result, 4)] + data
    title_sheet = ['Economic Result'] + title_sheet

    # Environmental result
    data = [round(environmental_result, 4)] + data
    title_sheet = ['Environmental Result'] + title_sheet

    if Pool:
        surplus_price = 'Pool'
        data = [round(community.surplus_price, 6)] + data
        title_sheet = ['Pool'] + title_sheet

    else:
        surplus_price = [i if isinstance(i, float) else 'PVPC' for i in community.surplus_price]
        if 'PVPC' in surplus_price:
            data = [round(community.surplus_price[surplus_price.index('PVPC')], 6)] + data
            title_sheet = ['PVPC'] + title_sheet

    data = [round(community.electricity_price, 6)] + data
    title_sheet = ['Electricity Rate'] + title_sheet

    if community.PV_field.m2 is not None and community.PV_field.ratio_kWp is not None:
        m2 = community.PV_field.m2 * 1
        ratio = community.PV_field.ratio_kWp
    else:
        m2 = ''
        ratio = ''

        # Input
    input_data = pd.DataFrame({
        # Users
        'fixed coefficient': community.fixed_coefficient,
        'surplus_price': surplus_price,
        # Community
        'dynamic_self_consumption': 'False',
        # Inverter
        'inverter efficiency': community.PV_field.efficiency,
        'kWp cost PV': community.PV_field.kWp_cost,
        'PV maintenance cost': community.PV_field.pv_maintenance_cost,
        'kWp': community.PV_field.kWp * community.fixed_coefficient,
        'm2': m2,
        'ratio kWp/m2': ratio,
        # Battery
        'battery efficiency': community.battery.efficiency,
        'battery capacity': community.battery.capacity,
        'battery capacity cost': community.battery.bat_capacity_cost,
        'battery discharge power': community.battery.discharge_power,
        'battery charge power': community.battery.charge_power,
        'battery power cost': community.battery.bat_power_cost,
        'battery maintenance cost': community.battery.bat_maintenance_cost,
        'battery initial SOC': community.battery.initial_SOC,
        'battery DOD': community.battery.DOD,
        # Economic parameters
        'IPC electricity': economic_parameters.IPC_electricity,
        'Inflation': economic_parameters.inflation,
        'Years': economic_parameters.years,
        'Rate': economic_parameters.rate,
        # Environmental parameters
        'emission_factor TCO2/kW': environmental_parameters.emission_factor,
    })

    data = [input_data] + data
    title_sheet = ['input data'] + title_sheet

    # Create a Pandas Excel writer using XlsxWriter as the engine.
    with pd.ExcelWriter(filename + '.xlsx', engine='xlsxwriter') as writer:
        for i in range(len(title_sheet)):
            # Convert the dataframe to an XlsxWriter Excel object.
            data[i].to_excel(writer, sheet_name=title_sheet[i])


def export_results_xlsx_fixed_without_battery(filename, energy_result, economic_result, environmental_result,
                                              community, economic_parameters, environmental_parameters, Pool):
    # Energy results
    data = [round(energy_result[i], 6) for i in list(energy_result.keys())]
    title_sheet = list(energy_result.keys())

    # Summery sheet
    summery = pd.DataFrame(index=data[0].columns, columns=title_sheet)
    for i, j in enumerate(data):
        summery[title_sheet[i]] = round(j.sum(), 4)
    summery.loc['TOTAL', :] = round(summery.sum(), 4)
    data = [summery] + data
    title_sheet = ['summery'] + title_sheet

    # Economic result
    data = [round(economic_result, 4)] + data
    title_sheet = ['Economic Result'] + title_sheet

    # Environmental result
    data = [round(environmental_result, 4)] + data
    title_sheet = ['Environmental Result'] + title_sheet

    if Pool:
        surplus_price = 'Pool'
        data = [round(community.surplus_price, 6)] + data
        title_sheet = ['Pool'] + title_sheet

    else:
        surplus_price = [i if isinstance(i, float) else 'PVPC' for i in community.surplus_price]
        if 'PVPC' in surplus_price:
            data = [round(community.surplus_price[surplus_price.index('PVPC')], 6)] + data
            title_sheet = ['PVPC'] + title_sheet

    data = [round(community.electricity_price, 6)] + data
    title_sheet = ['Electricity Rate'] + title_sheet

    if community.PV_field.m2 is not None and community.PV_field.ratio_kWp is not None:
        m2 = community.PV_field.m2 * community.fixed_coefficient
        ratio = community.PV_field.ratio_kWp
    else:
        m2 = ''
        ratio = ''

        # Input
    input_data = pd.DataFrame({
        # Users
        'fixed coefficient': community.fixed_coefficient,
        'surplus_price': surplus_price,
        # Community
        'dynamic_self_consumption': 'False',
        # Inverter
        # 'inverter efficiency': community.PV_field.efficiency,
        'kWp cost PV': community.PV_field.kWp_cost,
        'PV maintenance cost': community.PV_field.pv_maintenance_cost,
        'kWp': community.PV_field.kWp * community.fixed_coefficient,
        'm2': m2,
        'ratio kWp/m2': ratio,
        # Economic parameters
        'IPC electricity': economic_parameters.IPC_electricity,
        'Inflation': economic_parameters.inflation,
        'Years': economic_parameters.years,
        'Rate': economic_parameters.rate,
        # Environmental parameters
        'emission_factor TCO2/kW': environmental_parameters.emission_factor,
    })

    data = [input_data] + data
    title_sheet = ['input data'] + title_sheet

    # Create a Pandas Excel writer using XlsxWriter as the engine.
    with pd.ExcelWriter(filename + '.xlsx', engine='xlsxwriter') as writer:
        for i in range(len(title_sheet)):
            # Convert the dataframe to an XlsxWriter Excel object.
            data[i].to_excel(writer, sheet_name=title_sheet[i])


def export_results_xlsx_dynamic_with_battery(filename,
                                             energy_result,
                                             economic_result,
                                             environmental_result,
                                             community,
                                             economic_parameters,
                                             environmental_parameters,
                                             Pool):
    # Energy results
    data = [round(energy_result[i], 6) for i in list(energy_result.keys())]
    title_sheet = list(energy_result.keys())

    # Summery sheet
    summery = pd.DataFrame(index=data[0].columns, columns=title_sheet)
    for i, j in enumerate(data):
        summery[title_sheet[i]] = round(j.sum(), 4)
    summery.loc['TOTAL', :] = round(summery.sum(), 4)
    data = [summery] + data
    title_sheet = ['summery'] + title_sheet

    # Economic result
    data = [round(economic_result, 4)] + data
    title_sheet = ['Economic Result'] + title_sheet

    # Environmental result
    data = [round(environmental_result, 4)] + data
    title_sheet = ['Environmental Result'] + title_sheet

    if Pool:
        surplus_price = 'Pool'
        data = [round(community.surplus_price, 6)] + data
        title_sheet = ['Pool'] + title_sheet

    else:
        surplus_price = [i if isinstance(i, float) else 'PVPC' for i in community.surplus_price]
        if 'PVPC' in surplus_price:
            data = [round(community.surplus_price[surplus_price.index('PVPC')], 6)] + data
            title_sheet = ['PVPC'] + title_sheet

    data = [round(community.electricity_price, 6)] + data
    title_sheet = ['Electricity Rate'] + title_sheet

    if community.PV_field.m2 is not None and community.PV_field.ratio_kWp is not None:
        m2 = community.PV_field.m2 * community.fixed_coefficient
        ratio = community.PV_field.ratio_kWp
    else:
        m2 = ''
        ratio = ''

    input_data = pd.DataFrame({
        # Users
        'fixed coefficient': community.fixed_coefficient,
        'surplus_price': surplus_price,
        # Community
        'dynamic_self_consumption': 'True',
        'compensation prince': community.compensation_price,
        # Inverter
        'inverter efficiency': community.PV_field.efficiency,
        'kWp cost PV': community.PV_field.kWp_cost,
        'PV maintenance cost': community.PV_field.pv_maintenance_cost,
        'kWp': community.PV_field.kWp * community.fixed_coefficient,
        'm2': m2,
        'ratio kWp/m2': ratio,
        'battery efficiency': community.battery.efficiency,  # battery
        'battery capacity': community.battery.capacity * community.fixed_coefficient,
        'battery capacity cost': community.battery.bat_capacity_cost,
        'battery discharge power': community.battery.discharge_power * community.fixed_coefficient,
        'battery charge power': community.battery.charge_power * community.fixed_coefficient,
        'battery power cost': community.battery.bat_power_cost,
        'battery maintenance cost': community.battery.bat_maintenance_cost,
        'battery initial SOC': community.battery.initial_SOC * community.fixed_coefficient,
        'battery DOD': community.battery.DOD * community.fixed_coefficient,
        # Economic parameters
        'IPC electricity': economic_parameters.IPC_electricity,
        'Inflation': economic_parameters.inflation,
        'Years': economic_parameters.years,
        'Rate': economic_parameters.rate,
        # Environmental parameters
        'emission_factor TCO2/kW': environmental_parameters.emission_factor,
    })

    data = [input_data] + data
    title_sheet = ['input data'] + title_sheet

    # Create a Pandas Excel writer using XlsxWriter as the engine.
    with pd.ExcelWriter(filename + '.xlsx', engine='xlsxwriter') as writer:
        for i in range(len(title_sheet)):
            # Convert the dataframe to an XlsxWriter Excel object.
            data[i].to_excel(writer, sheet_name=title_sheet[i])


def export_results_xlsx_dynamic_without_battery(filename, energy_result, economic_result, environmental_result,
                                                community, economic_parameters, environmental_parameters, Pool):
    # Energy results
    data = [round(energy_result[i], 6) for i in list(energy_result.keys())]
    title_sheet = list(energy_result.keys())

    # Summery sheet
    summery = pd.DataFrame(index=data[0].columns, columns=title_sheet)
    for i, j in enumerate(data):
        summery[title_sheet[i]] = round(j.sum(), 4)
    summery.loc['TOTAL', :] = round(summery.sum(), 4)
    data = [summery] + data
    title_sheet = ['summery'] + title_sheet

    # Economic result
    data = [round(economic_result, 4)] + data
    title_sheet = ['Economic Result'] + title_sheet

    # Environmental result
    data = [round(environmental_result, 4)] + data
    title_sheet = ['Environmental Result'] + title_sheet

    if Pool:
        surplus_price = 'Pool'
        data = [round(community.surplus_price, 6)] + data
        title_sheet = ['Pool'] + title_sheet

    else:
        surplus_price = [i if isinstance(i, float) else 'PVPC' for i in community.surplus_price]
        if 'PVPC' in surplus_price:
            data = [round(community.surplus_price[surplus_price.index('PVPC')], 6)] + data
            title_sheet = ['PVPC'] + title_sheet

    data = [round(community.electricity_price, 6)] + data
    title_sheet = ['Electricity Rate'] + title_sheet

    if community.PV_field.m2 is not None and community.PV_field.ratio_kWp is not None:
        m2 = community.PV_field.m2 * 1
        ratio = community.PV_field.ratio_kWp
    else:
        m2 = ''
        ratio = ''

    input_data = pd.DataFrame({
        # Users
        'fixed coefficient': community.fixed_coefficient,
        'surplus_price': surplus_price,
        # Community
        'dynamic_self_consumption': 'True',
        'compensation prince': community.compensation_price,
        # Inverter
        'inverter efficiency': community.PV_field.efficiency,
        'kWp cost PV': community.PV_field.kWp_cost,
        'PV maintenance cost': community.PV_field.pv_maintenance_cost,
        'kWp': community.PV_field.kWp * community.fixed_coefficient,
        'm2': m2,
        'ratio kWp/m2': ratio,
        'Inflation': economic_parameters.inflation,
        'IPC electricity': economic_parameters.IPC_electricity,
        'Years': economic_parameters.years,
        'Rate': economic_parameters.rate,
        # Environmental parameters
        'emission_factor TCO2/kW': environmental_parameters.emission_factor,
    })

    data = [input_data] + data
    title_sheet = ['input data'] + title_sheet

    # Create a Pandas Excel writer using XlsxWriter as the engine.
    with pd.ExcelWriter(filename + '.xlsx', engine='xlsxwriter') as writer:
        for i in range(len(title_sheet)):
            # Convert the dataframe to an XlsxWriter Excel object.
            data[i].to_excel(writer, sheet_name=title_sheet[i])

def ramp_value(t, ramp_years, ramp_type='linear'):
    """
    Normalized ramp from 0 -> 1 over ramp_years (t>=0).
    ramp_type: 'linear' or 'logistic' (smooth S-curve).
    """
    if ramp_years <= 0:
        return 1.0
    x = np.clip(t / ramp_years, 0.0, 1.0)
    if ramp_type == 'linear':
        return x
    elif ramp_type == 'logistic':
        # logistic that maps x in [0,1] to ~[0,1] with gentler ends
        # using scaled logistic centered at 0.5
        k = 8.0  # steepness parameter (tuneable)
        return 1.0 / (1.0 + np.exp(-k * (x - 0.5)))
    else:
        raise ValueError("ramp_type must be 'linear' or 'logistic'")


def pv_willingness_factor_time(previous_factor,income_quartile, wealth_quartile, risk_averse,
                               moran_index,
                               year=0,
                               # timing params for the ramp of Moran influence
                               moran_ramp_years=10,
                               moran_ramp_type='logistic',
                               moran_weight_base=0.01,  # starting weight for Moran
                               moran_weight_max=0.5,  # max weight Moran can reach
                               # optionally cap raw moran value itself (neighbour effect can't exceed this)
                               moran_value_cap=1.0,
                               # baseline adoption references (tuneable)
                               income_adoption=None,
                               wealth_adoption=None,
                               # relative importance of non-moran features when Moran is at base (they get scaled)
                               other_weights=None,
                               logistic_steepness=20.0):
    """
    Returns factor in [0,1] for willingness, with time-varying Moran effect.

    - year: int (0 = initial)
    - moran_ramp_years: years over which Moran weight grows from moran_weight_base -> moran_weight_max
    - moran_ramp_type: 'linear' or 'logistic'
    - moran_weight_base/max: min and max final share assigned to Moran
    - moran_value_cap: cap for the moran_index input (0..1)
    - other_weights: dict for 'income','wealth','risk' relative shares at baseline (they will be normalized)
    - logistic_steepness: used for mapping combined score -> final factor
    """
    # --- defaults
    if income_adoption is None:
        income_adoption = {1: 0.03, 2: 0.15, 3: 0.25, 4: 0.28}
    if wealth_adoption is None:
        wealth_adoption = {1: 0.13, 2: 0.17, 3: 0.25, 4: 0.28}
    if other_weights is None:
        other_weights = {'income': 0.3, 'wealth': 0.3, 'risk': 0.39}
    # new
    # if income_adoption is None:
    #     income_adoption = {1: 0.06, 2: 0.30, 3: 0.5, 4: 0.56}
    # if wealth_adoption is None:
    #     wealth_adoption = {1: 0.26, 2: 0.34, 3: 0.5, 4: 0.56}
    # if other_weights is None:
    #     other_weights = {'income': 0.5, 'wealth': 0.1, 'risk': 0.38}

    # --- normalize other_weights to sum to 1 (before Moran)
    total_other = sum(other_weights.values())
    oth = {k: v / total_other for k, v in other_weights.items()}

    # --- current Moran weight via ramp (0->1 mapped to base->max)
    ramp = ramp_value(year, moran_ramp_years, ramp_type=moran_ramp_type)
    moran_weight = moran_weight_base + (moran_weight_max - moran_weight_base) * ramp
    # ensure within [0,1]
    moran_weight = float(np.clip(moran_weight, 0.0, 1.0))

    # --- scale other weights so that moran + others = 1
    scale_other = 1.0 - moran_weight
    weights = {
        'moran': moran_weight,
        'income': oth['income'] * scale_other,
        'wealth': oth['wealth'] * scale_other,
        'risk': oth['risk'] * scale_other
    }

    # --- prepare inputs
    inc = float(income_adoption.get(income_quartile, 0.0))
    wea = float(wealth_adoption.get(wealth_quartile, 0.0))
    # risk: penalize if risk averse (you can tune penalty scalar)
    risk_val = 0.2 if risk_averse else 1.0

    # cap moran raw value and clip to [0,1]
    moran_in = float(np.clip(moran_index, 0.0, moran_value_cap))
    if moran_value_cap <= 0:
        moran_scaled = 0.0
    else:
        # rescale moran_in to 0..1 relative to moran_value_cap
        moran_scaled = moran_in / moran_value_cap

    # --- weighted linear score
    score = (weights['income'] * inc +
             weights['wealth'] * wea +
             weights['risk'] * risk_val +
             weights['moran'] * moran_scaled)

    # --- logistic transform to bound to [0,1]
    factor = 1.0 / (1.0 + np.exp(-logistic_steepness * (score - 0.5)))
    if factor < previous_factor:
        factor=previous_factor
    return float(np.round(factor, 4))

"""
"""

def import_data():
  file_path = (Path(__file__).parent/'data'/'electricitypoolprice_2.csv')
  file_path_2 = (Path(__file__).parent/'data'/'demtotal.csv')

  # captura de les demandes de residencial, industrial i terciari
  filename = file_path_2
  index = create_index_with_time_change(start='01-01-2019',
                                        end='31-12-2019',
                                        first_hours=1,
                                        second_hours=-1,
                                        first_date='31-03-2019 2:00:00',
                                        second_date='27-10-2019 2:00:00')
  data = pd.read_csv(filename, delimiter=',')
  index_data = pd.date_range(start='01-01-2019', end='31-12-2019 23:00', freq='h')
  partial_demand = data.set_index(index_data)
  electricity_pool_price = pd.read_csv(file_path,delimiter=',').set_index(index)
  electricity_pool_price =electricity_pool_price*2
  demand = partial_demand
  demand=demand.drop(['Datahora'],axis=1)
  return demand, electricity_pool_price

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

file_path = (Path(__file__).parent/'data'/'Spot'/'Spot2018.csv')
file_path_2 = (Path(__file__).parent/'data'/'ES0031405905047001NF0F_prova.csv')
output_path = (Path(__file__).parent/'output')


class Battery_central:
    def __init__(self, step_installed, size, unit_cost, lifetime):
        self.installed_at = step_installed
        self.size = size
        self.initial_size = size
        self.unit_cost = unit_cost
        self.lifetime = lifetime
        self.age = 0

    def step(self):
        self.age += 1

    def needs_replacement(self):
        return self.age >= self.lifetime

    def investment(self):
        return self.initial_size * self.unit_cost

class BatterySystem:
    def __init__(self, lifetime, unit_cost):
        self.batteries = []
        self.lifetime = lifetime
        self.unit_cost = unit_cost

    def step(self, step, new_size):
        """
        Advance the battery system by ONE global timestep.
        """
        step_investment = 0
        alive = []

        # --- replacement ---
        for b in self.batteries:
            b.step()

            if b.needs_replacement():
                replacement = Battery_central(
                    step_installed=step,
                    size=b.initial_size,
                    unit_cost=self.unit_cost,
                    lifetime=self.lifetime
                )
                alive.append(replacement)
                step_investment += replacement.investment()
            else:
                alive.append(b)

        self.batteries = alive

        # --- new installation ---
        if new_size > 0:
            new_battery = Battery_central(
                step_installed=step,
                size=new_size,
                unit_cost=self.unit_cost,
                lifetime=self.lifetime
            )
            self.batteries.append(new_battery)
            step_investment += new_battery.investment()

        total_capacity = sum(b.size for b in self.batteries)

        return step_investment, total_capacity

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
        self.bateria_usuari=0
        self.curtailment=0
        self.pvco2=0
        self.pvco2base=0
        self.bateria_central=0
        self.batteries = []
        self.active_batteries = []
        self.investment_per_step=[]
        self.newCO2factor=pd.Series([0.25 for x in range(8760)])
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



        TOTAL_STEPS = YEARS_LIFE_CYCLE

        self.battery_investment = 0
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
        self.battery_system = BatterySystem(
            lifetime=BATTERY_LIFE_TIME,
            unit_cost=300
        )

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
        self.bateria_total = self.newinst * BATERIA_CENTRAL * PV_FIELD_RES
        # Zone for calculation of central batteries and repositions
        step_investment = 0
        alive = []
        if BATERIA_CENTRAL > 0:
            investment_per_step = []
            capacity_per_step = []

            new_size = self.bateria_total

            step_investment, total_capacity = self.battery_system.step(
                step=step,
                new_size=new_size
            )

            self.investment_per_step.append(step_investment)
            capacity_per_step.append(total_capacity)

        self.bateria_usuari=step_investment/len(self.schedule.agents)
        self.agents_data_frame = pd.DataFrame(
            columns=['LCOE_res', 'LCOE_base', 'Payback',
                     'Payback expected','PV agent','Position','cumulative','investment','operation','total_factor',
                     'Riquesa','Risk aversion','Previous PV','Payback_complete','Direct payback','Instantiated_LCOE',
                     'Instantiaded_LCOE_base','Central battery'])
        #else:
        #self._factor = (self.normalized['user1']) * 3.459-2.4836
        self._factor = (self.normalized['user1'])*8760/(self.normalized['user1'].sum())
        self._factor[self._factor < 0] = 0.01
        self._factor[self._factor > 10] = 10
        i = 0
        self.normalized=self.normalized.set_index(self.electricity_pool_price['pool'].index)
        if self.newinst >0:
            self.electricity_pool_price['pool'] = self.electricity_pool_price['pool'] * self.normalized['user1']
            self.electricity_pool_price['pool'] = self.electricity_pool_price['pool'].multiply(
                1 + INCREASE_PRICE_ELECTRICITY)
            self.newCO2factor = pd.Series(self.normalized.to_numpy().ravel() * self.newCO2factor.to_numpy(), index=self.normalized.index)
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
            if ((self.bateria_total>0)&(agent.type==1)):
                agent.demand = agent.demand
                # Demand profile changed due to central battery; refresh precomputed energy flows
                if hasattr(agent, '_pvi'):
                        agent._pvi._demand = agent.demand
                        agent._pvi._recompute_energy()
            """ (1 + self.elasticity*(INCREASE_PRICE_ELECTRICITY))"""
            agent.step(self.electricity_pool_price,self.bateria_usuari,step)
            if agent.type == 1:
                self.operationalCO2 += agent.summary_environmental_res['WithPV']['user1']
                self.inv2load += agent.energy_result_global_res['inv2load']
                self.inv2grid += agent.energy_result_global_res['inv2grid']
                self.pv2inv += agent.energy_result_global_res['pv2inv']
                self.grid2loadres=0
                self.grid2loadres = agent.energy_result_global_res['grid2load']
                self.griddemand += self.grid2loadres
                self.embodiedCO2 += agent.newpv * agent.initial_PV_CO2_res
                last_agent_PV=agent.energy_result_global_res['pv2inv']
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
                 agent.cumulative, agent.investment, agent.operation_diff,agent.total_factor,agent.riquesa,
                 agent.risk_aversion,agent.previouspv,agent.payback_complete, agent.direct_payback,
                 agent.instantiated_LCOE,agent.instantiated_LCOE_base,agent.costcentralbattery]
        self.pvnum = self.pvnum + pvnum
        self.embodiedCO2 += pvnum * last_agent_CO2
        self.griddemand = self.griddemand - pvnum * last_agent_PV
        if self.pvnum == 0:
            self.pv2inv = self.griddemand*0
            self.inv2grid = self.griddemand*0
            self.inv2load= self.griddemand*0
        self.curtailment = ((self.pv2inv - self.griddemand).clip(lower=0)).sum().sum()
        self.previouscurt = self.curtailment
        self.curtailment_hour = (self.pv2inv - self.griddemand).clip(lower=0)
        self.operationalCO2new = self.griddemand.mul(self.newCO2factor.to_numpy(), axis=0)
        #self.opco2final = (self.griddemand.sum())*ELECTRICITY_CO2_FACTOR_SELF
        self.opco2final = self.operationalCO2new.values.sum()

        if self.pv2inv.sum()==0:
            factor=0
        else:
            factor=(self.curtailment /(self.pv2inv.sum()))
        if self.pvnum==0:
            self.pvco2 = self.operationalCO2base
        else:
            self.pvco2= (self.embodiedCO2 + self.opco2final)

        self.pvco2base = self.operationalCO2base
        self.running = True

        self.normalized = self.griddemand.values/self.previousgriddemand.values
        self.normalized = pd.DataFrame(self.normalized, columns=['user1'])
        self.normalized =self.normalized.fillna(1)
        self.normalized.loc[self.normalized['user1'] < 0.01,'user1'] = 0.01
        self.normalized.loc[self.normalized['user1'] > 1,'user1'] = 1
        print(f'normalized {self.normalized.values.sum()}')
        # if pvnum==0:
        #     self.previousgriddemand = self.griddemand
        # else:
        #     self.previousgriddemand = self.griddemand.shift(BATERIA_CENTRAL)
        totalproductionpv=self.inv2grid +self.inv2load

        #withoutpv added in environmental res
        if self.pvnum == self.schedule.get_agent_count():
            self.running = False
        self.previousgriddemand = self.griddemand
        #self.schedule.step()
        self.datacollector.collect(self)