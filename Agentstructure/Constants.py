"""
Constants
SPDX - License - Identifier: LGPL - 3.0 - or -later
Copyright © 2025 Oriol Gavaldà
Project Coder Oriol Gavalda oriol.gavalda@concordia.ca
"""
# constants to use later
LATITUDE = 43
LONGITUDE = -3
INCREASE_PRICE = 0.00
INCREASE_PRICE_ELECTRICITY = 0.05
INCREASE_PRICE_ELECTRICITY_LR = INCREASE_PRICE_ELECTRICITY*0.5
INCREASE_PRICE_ELECTRICITY_HR = INCREASE_PRICE_ELECTRICITY*1.5
PV_FIELD_RES = 1.5 #kWp, PV for residential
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
DISCOUNT_RATE = 0.08
YEARS_LIFE_CYCLE = 20
CREDIT_TAX = 0.1
CREDIT_PERCENTAGE = 0
CREDIT_YEARS = 7
ELECTRICITY_CO2_FACTOR_SELF = 0.3 #kg CO2 per kWhel
ELECTRICITY_CO2_FACTOR_OUT = 0.3 #kg CO2 per kWhel
EMBODIED_ENERGY_PV = 2615 # kg CO2 per kWp https://etude.co.uk/how-we-work/low-embodied-carbon-of-pv/
EMBODIED_ENERGY_BATTERY = 73 # kg CO2 per kWh https://www.transportenvironment.org/wp-content/uploads/2021/07/2019_11_Analysis_CO2_footprint_lithium-ion_batteries.pdf
PRICE_FACTOR = 1.7
FIX_COST=0.07
ELECTRICITY_TAXES=0.25
BATTERY_LIFE_TIME=10
DISCOUNT_RATE_LR=DISCOUNT_RATE*2
DISCOUNT_RATE_HR=DISCOUNT_RATE*0.7
INCREASE_PRICE_ELECTRICITY = 0.05
DISCOUNT_RATE = 0.04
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
MORAN=0.7
