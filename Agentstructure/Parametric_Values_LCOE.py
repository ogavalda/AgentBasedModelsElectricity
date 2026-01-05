"""
Prioritize the measures per building. Should also be applied to public space
SPDX - License - Identifier: LGPL - 3.0 - or -later
Copyright © 2025 Oriol Gavaldà
Project Coder Oriol Gavalda oriol.gavalda@concordia.ca
"""
import pandas as pd
from mesa import Agent
from Agentstructure.Classes import *
from Agentstructure.Constants import *
import math
from Agentstructure.Dataimporter import import_data


LATITUDE = 43
LONGITUDE = -3
INCREASE_PRICE = 0.02
INCREASE_PRICE_ELECTRICITY = 0.02
INCREASE_PRICE_ELECTRICITY_LR = INCREASE_PRICE_ELECTRICITY*0.5
INCREASE_PRICE_ELECTRICITY_HR = INCREASE_PRICE_ELECTRICITY*2
PV_FIELD_RES = 3 #kWp, PV for residential
SLOPE_RES = 30
AZIMUT_RES = 0
PV_FIELD_IND = 40 #kWp, PV for industrial
SLOPE_IND = 30
AZIMUT_IND = 0 #degrees
PV_FIELD_TER = 10 #kWp, PV for tertiary
SLOPE_TER = 30
AZIMUT_TER = 0
BATTERY_RES = 0
BATTERY_IND = 0
BATTERY_TER = 0
RATE_TYPE_RES = 1
RATE_TYPE_TER = 3
RATE_TYPE_IND = 3
DISCOUNT_RATE = 0.06
YEARS_LIFE_CYCLE = 20
CREDIT_TAX = 0.1
CREDIT_PERCENTAGE = 0
CREDIT_YEARS = 7
ELECTRICITY_CO2_FACTOR_SELF = 0.3 #kg CO2 per kWhel
ELECTRICITY_CO2_FACTOR_OUT = 0.3 #kg CO2 per kWhel
EMBODIED_ENERGY_PV = 615 # kg CO2 per kWp https://etude.co.uk/how-we-work/low-embodied-carbon-of-pv/
EMBODIED_ENERGY_BATTERY = 73 # kg CO2 per kWh https://www.transportenvironment.org/wp-content/uploads/2021/07/2019_11_Analysis_CO2_footprint_lithium-ion_batteries.pdf
PRICE_FACTOR = 1.7
FIX_COST=0.08
ELECTRICITY_TAXES=0.2
BATTERY_LIFE_TIME=10
DISCOUNT_RATE_LR=DISCOUNT_RATE*2
DISCOUNT_RATE_HR=DISCOUNT_RATE*0.5

n=2

demand, electricity = import_data()

demandtot=pd.Series(index=demand.index).fillna(0)
for i in range(0,9):
    x = demand[f'{i}'].squeeze()
    demandtot= demandtot + x

demandtot

demand=demand['5']

_factor = pd.Series([1 for x in range(8760)])
results_dataframe=pd.DataFrame()

#initialising costs
for j in range(1,10):
    resultats_res = PVbalanceindividual(demand, INCREASE_PRICE, electricity, PV_FIELD_RES,
                                        BATTERY_RES, RATE_TYPE_RES, LATITUDE, LONGITUDE, SLOPE_RES, AZIMUT_RES,
                                        _factor)

    (pv_field, battery, energy_result_global_res, economic_results_res,summary_res, summary_econ_res,summary_environmental_res, initial_PV_CO2_res, \
     hourlyfix, economic_results_variable, economic_incomes_variable) = resultats_res._pvbalance()

    kWp_c = (-113.5 * math.log(pv_field) + 2426.5) * pv_field * 0.9
    kWp_maint = 10 * pv_field
    bat_cost = 300 * battery
    pv_maint = pv_field * 10
    bat_maint = battery * 10

    capital_pv = []
    capital_base = []
    fix_energy_costs_pv = []
    variable_energy_costs_pv = []
    maintenance_costs_pv = []
    fix_energy_costs_base = []
    variable_energy_costs_base = []
    maintenance_costs_base = []
    income = []
    income_base = []
    energy_consumption_yearly = []
    for k in range(YEARS_LIFE_CYCLE):
        if k == 0:
            capital_pv.append(kWp_c + bat_cost)
            capital_base.append(0)
            fix_energy_costs_pv.append(0)
            fix_energy_costs_base.append(0)
            variable_energy_costs_pv.append(0)
            variable_energy_costs_base.append(0)
            maintenance_costs_pv.append(0)
            maintenance_costs_base.append(0)
            income.append(0)
            income_base.append(0)
        else:
            # todo: change the years of battery and the increase of yearly price
            if (k % BATTERY_LIFE_TIME) == 0:
                capital_pv.append(bat_cost * (1 + INCREASE_PRICE) ** k)
            else:
                capital_pv.append(0)
            capital_base.append(0)
            fix_energy_costs_pv.append(hourlyfix[0].sum())
            fix_energy_costs_base.append(hourlyfix[0].sum())
            variable_energy_costs_pv.append(economic_results_variable['WithPV'].sum())
            variable_energy_costs_base.append(economic_results_variable['WithoutPV'].sum())
            maintenance_costs_pv.append(pv_maint + bat_maint)
            maintenance_costs_base.append(0)
            income.append(np.sum(economic_incomes_variable['WithPV']))
            income_base.append(economic_incomes_variable['WithoutPV'].sum())
        energy_consumption_yearly.append(energy_result_global_res['demand'].sum())
        #energy_consumption_yearly.append(summary_res['demand'].values[0])
        economic_incomes_variable.columns = ['WithPV', 'WithoutPV']
        #economic_incomes_variable['WithPV'].to_csv(r'C:\Users\oriol.gavalda\PycharmProjects\Energycommunities\output\testecon.csv')

    increase1 = ((1 + DISCOUNT_RATE_LR) / (1 + INCREASE_PRICE_ELECTRICITY_LR)) - 1
    LCOEcapcons = npv(increase1, capital_pv)
    LCOEfixcons = npv(increase1, fix_energy_costs_pv)
    LCOEvarcons = npv(increase1, variable_energy_costs_pv)
    LCOEmaintcons = npv(increase1, maintenance_costs_pv)
    LCOEinccons = npv(increase1, income)

    LCOEbasecapcons = npv(increase1, capital_base)
    LCOEbasefixcons = npv(increase1, fix_energy_costs_base)
    LCOEbasevarcons = npv(increase1, variable_energy_costs_base)
    LCOEbasemaintcons = npv(increase1, maintenance_costs_base)

    Payback_expected_cons = (LCOEcapcons - LCOEbasecapcons) / (
                ((LCOEbasefixcons + LCOEbasevarcons + LCOEbasemaintcons) -
                 (LCOEfixcons + LCOEvarcons + LCOEmaintcons - LCOEinccons)) / YEARS_LIFE_CYCLE)

    LCOEdemandcons = npv(increase1, energy_consumption_yearly)
    LCOE_res_cons = (LCOEcapcons + LCOEfixcons + LCOEvarcons + LCOEmaintcons - LCOEinccons) / LCOEdemandcons
    LCOE_base_res_cons = (LCOEbasecapcons + LCOEbasefixcons + LCOEbasevarcons + LCOEbasemaintcons) / LCOEdemandcons

    # scenario2
    increase2 = ((1 + DISCOUNT_RATE_HR) / (1 + INCREASE_PRICE_ELECTRICITY_HR)) - 1
    LCOEcaprisk = npv(increase2, capital_pv)
    LCOEfixrisk = npv(increase2, fix_energy_costs_pv)
    LCOEvarrisk = npv(increase2, variable_energy_costs_pv)
    LCOEmaintrisk = npv(increase2, maintenance_costs_pv)
    LCOEincrisk = npv(increase2, income)

    LCOEbasecaprisk = npv(increase2, capital_base)
    LCOEbasefixrisk = npv(increase2, fix_energy_costs_base)
    LCOEbasevarrisk = npv(increase2, variable_energy_costs_base)
    LCOEbasemaintrisk = npv(increase2, maintenance_costs_base)
    LCOEdemandrisk = npv(increase2, energy_consumption_yearly)
    LCOE_res_risk = (LCOEcaprisk + LCOEfixrisk + LCOEvarrisk + LCOEmaintrisk - LCOEincrisk) / LCOEdemandrisk
    LCOE_base_res_risk = (LCOEbasecaprisk + LCOEbasefixrisk + LCOEbasevarrisk + LCOEbasemaintrisk) / LCOEdemandrisk

    Payback_expected_risk = (LCOEcaprisk - LCOEbasecaprisk) / (
            ((LCOEbasefixrisk + LCOEbasevarrisk + LCOEbasemaintrisk) -
             (LCOEfixrisk + LCOEvarrisk + LCOEmaintrisk - LCOEincrisk)) / YEARS_LIFE_CYCLE)

    test=energy_result_global_res['pv2inv'].multiply(other=n*j)
    demandtot=demandtot.reset_index(drop=True)
    test=test.reset_index(drop=True)
    demand2 = demandtot - test
    hourlyfactor = demand2/demandtot
    hourlyfactor[hourlyfactor>1]=1
    hourlyfactor[hourlyfactor<0]=0
    hourly_absolute_factor = demand2.sum()/demandtot.sum()
    electricity=electricity.squeeze()
    electricity = electricity.reset_index(drop=True)
    electricity = electricity * hourlyfactor
    electricity=pd.DataFrame(electricity)
    electricity.columns=['pool']
    electricity=electricity.set_index(energy_result_global_res['demand'].index)


    results_dataframe.loc[j,0] = LCOE_res_cons
    results_dataframe.loc[j,1] = LCOE_res_risk
    results_dataframe.loc[j,2] = LCOE_base_res_cons
    results_dataframe.loc[j, 3] = LCOE_base_res_risk
    results_dataframe.loc[j, 4] = summary_econ_res['WithPV'][0]
    results_dataframe.loc[j, 5] = summary_econ_res['WithoutPV'][0]
    results_dataframe.loc[j, 6] = hourly_absolute_factor
    results_dataframe.loc[j, 7] = summary_res['demand'][0]

import numpy as np
import matplotlib.pyplot as plt
from scipy.optimize import curve_fit

# Example data
x = results_dataframe[6]
y = results_dataframe[4]

# Step 1: Visualize the data
plt.scatter(x, y, label='Data')
plt.xlabel('x')
plt.ylabel('y')
plt.title('Polynomial Relationship')
plt.legend()
plt.show()

# Step 2: Fit a polynomial model (e.g., quadratic)
degree = 3  # Degree of the polynomial (e.g., 2 for quadratic)
coefficients = np.polyfit(x, y, degree)

# Step 3: Create a polynomial function from the coefficients
poly_func = np.poly1d(coefficients)
print(f"Fitted polynomial equation: y = {poly_func}")

# Step 4: Evaluate the fit
y_pred = poly_func(x)
plt.scatter(x, y, label='Data')
plt.plot(x, y_pred, label='Fitted polynomial', color='red')
plt.xlabel('x')
plt.ylabel('y')
plt.title('Fitted Polynomial Relationship')
plt.legend()
plt.show()

# Step 5: Equation
print("Fitted polynomial equation:")
print(poly_func)

results_dataframe.to_csv(r'C:\Users\oriol.gavalda\PycharmProjects\Energycommunities\output\new.csv')