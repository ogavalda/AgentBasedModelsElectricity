"""
Prioritize the measures per building. Should also be applied to public space
SPDX - License - Identifier: LGPL - 3.0 - or -later
Copyright © 2025 Oriol Gavaldà
Project Coder Oriol Gavalda oriol.gavalda@concordia.ca
"""
from dataclasses import dataclass, field

from Agentstructure.Functions.Functions import *
import pandas as pd
import numpy as np
from datetime import timedelta
import math
from Agentstructure.Constants import *
from numpy_financial import npv
#from pvgistools import pvgis

@dataclass
class Battery:
    efficiency: float = field(metadata={'units': '-'})
    capacity: float = field(metadata={'units': 'kW'})
    discharge_power: float = field(metadata={'units': 'kWh'})
    charge_power: float = field(metadata={'units': 'kWh'})
    initial_SOC: float = field(metadata={'units': 'kW'})
    DOD: float = field(metadata={'units': 'kW'})
    bat_capacity_cost: float = field(default=500,metadata={'units': '€/kW'})
    bat_power_cost: float = field(default=500,metadata={'units': '€/kWh'})
    bat_maintenance_cost: float = field(default=10,metadata={'units': '€/kWh·year'})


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
            self.electricity_price = rate_4(self.index,self.PVPC)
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
    #todo: index not necessary, adjust
    self._index = create_index_with_time_change(start='01-01-2019',
                                      end='31-12-2019',
                                      first_hours=1,
                                      second_hours=-1,
                                      first_date='31-03-2019 2:00:00',
                                      second_date='27-10-2019 2:00:00')
  def _pvcalc(self):
    # The objective of this part of the code is to calculate the eneryg balance of PV, as well as the incomes,
    # depending on the typology of rate and production/consumption
    #todo: change element fields to catalog structure
    PV_field_tec = PVField(efficiency=0.98,
                           yearly_module_degradation=0.01,
                           kWp=self._pv_field)
    Battery_REAL_tec = Battery(efficiency=0.9,
                               capacity=self._battery,
                               discharge_power=self._battery,
                               charge_power=self._battery,
                               initial_SOC=self._battery,
                               DOD=self._battery * 0.2)

    #Creation of PV production from PV gis, with the characteristics of the elements initialised
    pvstring = total_production_from_radiation(index=self._index,
                                               lat=self._latitude,
                                               lon=self._longitude,
                                               kWp=self._pv_field,
                                               bat=self._battery,
                                               angle=self._slope,
                                               aspect=self._azimuth,
                                               Path=r'C:\Users\oriol.gavalda\Downloads\PVGIS2.csv')
    #Creation of energy community concept
    users_fixed_coefficient = [1]
    n_users = 1
    user_name = ['user1']
    users = [Users_tec(name=user_name[i],
                   fixed_coefficient=users_fixed_coefficient[i]
                   ) for i in range(n_users)]
    #Creation of a community to take into account the energy aspects
    community = Community(users=users,
                          PV_field=PV_field_tec,
                          battery=Battery_REAL_tec,
                          Pool=True)
    #battery=Battery_REAL,
    energy_result_global = community.Fixed_Coefficient_SelfConsumption(index=self._index,
                                                            pv=pvstring,
                                                            demand=(self._demand))
    energy_result_global['grid2load'].fillna(0,inplace=True)
    return energy_result_global,community
  def _pvbalance(self):
    #Incorporation of costs. Costs part. Separate in new function?
    # We establish the CAPEX and maintenance of PV cost, depending on the size of the PV field
    # todo: put the coefficients of the equation outside
    kWp_c = (-113.5*math.log(self._pv_field)+2426.5)*self._pv_field*0.8
    kWp_maint = 10*self._pv_field
    bat_cost = 300*self._battery
    pv_maint=self._pv_field*10
    bat_maint=self._battery*10
    energy_result_global,community = self._pvcalc()

    #Definition of electrical rates, using different methodologies. EU methodology
    #todo:Convert this part to xml xml

    if self._rate_type == 1:
      rate = ElectricRate(self._index, rate_type=2, PeakIniSummer=13, PeakIniWinter=12, PeakEndSummer=23, PeakEndWinter=22,
                           PeakPriceSummer=0.257, PeakPriceWinter=0.257, ValleyPriceSummer=0.257,
                           ValleyPriceWinter=0.257,
                           SuperValleyIniSummer=None, SuperValleyIniWinter=None, SuperValleyEndSummer=None,
                           SuperValleyEndWinter=None, SuperValleyPriceSummer=None, SuperValleyPriceWinter=None,
                           curve=None).electricity_price

    elif self._rate_type == 2:
      rate = ElectricRate(self._index, rate_type=3, PeakIniSummer=13, PeakIniWinter=12, PeakEndSummer=23, PeakEndWinter=22,
                           PeakPriceSummer=0.101, PeakPriceWinter=0.132, ValleyPriceSummer=0.13,
                           ValleyPriceWinter=0.101,
                           SuperValleyIniSummer=5, SuperValleyIniWinter=5, SuperValleyEndSummer=7,
                           SuperValleyEndWinter=7,
                           SuperValleyPriceSummer=0.06, SuperValleyPriceWinter=0.06, curve=None).electricity_price


    elif self._rate_type == 3:
      rate = ElectricRate(self._index, rate_type=3, PeakIniSummer=13, PeakIniWinter=12, PeakEndSummer=23, PeakEndWinter=22,
                           PeakPriceSummer= 0.147, PeakPriceWinter=0.202, ValleyPriceSummer=0.18,
                           ValleyPriceWinter= 0.147,
                           SuperValleyIniSummer=5, SuperValleyIniWinter=5, SuperValleyEndSummer=7,
                           SuperValleyEndWinter=7,
                           SuperValleyPriceSummer=0.06, SuperValleyPriceWinter=0.06, curve=None).electricity_price

    else:
        rate = ElectricRate(self._index, PVPC=self._electricity_pool*PRICE_FACTOR, rate_type=4, PeakIniSummer=13, PeakIniWinter=12,
                            PeakEndSummer=23, PeakEndWinter=22,PeakPriceSummer= 0.147, PeakPriceWinter=0.202,
                            ValleyPriceSummer=0.18, ValleyPriceWinter= 0.147,SuperValleyIniSummer=5,
                            SuperValleyIniWinter=5, SuperValleyEndSummer=7,SuperValleyEndWinter=7,
                            SuperValleyPriceSummer=0.06, SuperValleyPriceWinter=0.06, curve=None)

    if self._rate_type == 4:
        rate = pd.DataFrame(rate.PVPC)
    else:
        rate = pd.DataFrame(rate)

    # todo: change yearly fix by type of user
    hourlyfix=[]

    if self._rate_type == 1:
        for i in range(8760) : hourlyfix.append(90 / 8760)
    elif self._rate_type == 3:
        for i in range(8760) : hourlyfix.append(4000 / 8760)
    else:
        for i in range(8760) : hourlyfix.append(90 / 8760)
    hourlyfix = pd.DataFrame(hourlyfix)
    hourlyfix = hourlyfix.set_index(self._index)
    # todo:Convert this part to xml, with the decided variables

    #Creation of the factor to incorporate the duck curve. It will be individual. Economic analysis will be individual

    self._factor = pd.Series([1 for x in range(8760)])
    factor = pd.DataFrame(self._factor)
    factor = factor.set_index(self._index)
    rate.columns=[0]
    rate = rate * factor
    electrical_market = self._electricity_pool
    consumer_tariffs = (electrical_market+FIX_COST)*(1+ELECTRICITY_TAXES)

    #electrical_market = pd.DataFrame(electrical_market)

    #Initialising dataframes for operational costs
    economic_results = pd.DataFrame()
    economic_results_variable = pd.DataFrame()
    economic_incomes_variable = pd.DataFrame()
    #Calculating hourly values of imported electricity and exported electricity scenario PV
    economic_results_variable[0] = energy_result_global['grid2load'] * consumer_tariffs['pool']
    economic_incomes_variable[0] = energy_result_global['inv2grid'] * electrical_market['pool']
    #Variable containing the yearly results from the balance
    economic_results[0] = hourlyfix[0] + economic_results_variable[0] - economic_incomes_variable[0]
    #Calculating hourly values of imported electricity and exported electricity scenario without PV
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

    #here only trying to assign results. Look for a simpler way to do it

    for i in energy_result_global.keys():
        summary[i] = round(energy_result_global[i].sum(), 4)
    keys = (economic_results.columns)
    for i in economic_results_variable.keys():
        summary_econ_var_cost[i] = round(economic_results_variable[i].sum(), 4)
    for i in economic_incomes_variable.keys():
        summary_econ_var_income[i] = round(economic_incomes_variable[i].sum(), 4)
    for i in economic_results.keys():
        summary_econ[i] = round(economic_results[i].sum(), 4)


    #environmental calculations for PV
    environmental_results = pd.DataFrame()
    environmental_results[0] = energy_result_global['grid2load'] * ELECTRICITY_CO2_FACTOR_SELF - \
                               energy_result_global['inv2grid'] * ELECTRICITY_CO2_FACTOR_OUT
    environmental_results[1] = energy_result_global['inv2load'] * ELECTRICITY_CO2_FACTOR_SELF + \
                               energy_result_global['grid2load'] * ELECTRICITY_CO2_FACTOR_OUT
    kWp_CO2 = self._pv_field * EMBODIED_ENERGY_PV + self._battery * EMBODIED_ENERGY_BATTERY
    environmental_initial_PV = kWp_CO2
    environmental_results.columns = ['WithPV', 'WithoutPV']
    summary_environmental = pd.DataFrame(index=['user1'],columns=environmental_results.keys())
    for i in environmental_results.keys():
        summary_environmental[i] = round(environmental_results[i].sum(), 4)
    # return (self._pv_field, self._battery, energy_result_global,economic_results, summary, summary_econ, summary_environmental,
    #         environmental_initial_PV, hourlyfix,economic_results_variable,economic_incomes_variable)
    return (self._pv_field, self._battery, energy_result_global, economic_results, summary, summary_econ, summary_environmental,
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
                                                     'charge_power','initial_SOC', 'DOD'],
                                            index=self.user_names)

    def Fixed_Coefficient_SelfConsumption(self, index, pv, demand):

        return FixedCoefficientSelfConsumption(community=self,
                                               index_TC=index,
                                               user_name=self.users[0].name,
                                               pv=pv,
                                               demand=demand)



from datetime import timedelta
import pandas as pd
import numpy as np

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
        pv_available_kw = pv.iloc[t_idx]        # kW
        load_kw = demand.iloc[t_idx]            # kW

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
# def FixedCoefficientSelfConsumption(community, index_TC, user_name, pv, demand):
#     fixed_coefficient = 1
#     n_inv = community.PV_field.efficiency
#     battery = community.battery
#
#     index = pd.date_range(start=index_TC[0], end=index_TC[-1], freq='h')
#
#     pv.index = index
#     demand.index = index
#     users_pv = pd.DataFrame(index=index)
#     users_pv = pv
#
#     users_pv = users_pv.squeeze()
#
#     if battery is None:
#         # From PV to inverter
#         pv2inv = np.minimum(users_pv, demand.divide(n_inv))
#
#         # From inverter to load
#         inv2load = pv2inv.multiply(n_inv)
#
#         # From grid to load
#         grid2load = np.maximum(demand.subtract(inv2load), 0)
#
#         # From inverter to grid
#         inv2grid = np.maximum(users_pv.subtract(pv2inv), 0) * n_inv
#
#         # Index with time change
#         demand.index = index_TC
#         users_pv.index = index_TC
#         pv2inv.index = index_TC
#         inv2load.index = index_TC
#         grid2load.index = index_TC
#         inv2grid.index = index_TC
#
#         return {'demand': demand, 'users_pv': users_pv, 'pv2inv': pv2inv, 'inv2load': inv2load, 'grid2load': grid2load,
#                 'inv2grid': inv2grid}
#
#     else:
#         DOD = battery.DOD
#         n_bat = battery.efficiency
#         discharge_p = battery.discharge_power
#         charge_p = battery.charge_power
#         bat_e = battery.capacity
#
#         # Calculation of state of charge
#         SOC = pd.Series(index=index).fillna(0)
#         SOC.loc[index[0]] = battery.initial_SOC
#         for i in index[:-1]:
#             consumed_energy_pv = min(demand.loc[i] / n_inv, users_pv.loc[i])
#
#             consumed_energy_bat = min(min((demand.loc[i] / n_inv - consumed_energy_pv) / n_bat,
#                                                         min(SOC.loc[i] - DOD, 0)), discharge_p)
#
#             surplus = min(min(users_pv.loc[i] + SOC.loc[i],
#                                             0) - consumed_energy_pv - consumed_energy_bat, 0)
#
#             energy2SOC = min(surplus, bat_e)
#
#             SOC.loc[i + timedelta(hours=1)] = min(energy2SOC, SOC.loc[i] + charge_p)
#
#         # From pv to inverter
#         pv2inv = np.minimum(users_pv, demand.divide(n_inv))
#
#         # From store to inverter
#         available = np.maximum(SOC - DOD, 0)
#         nedeed = np.minimum(available, (demand/n_inv - pv2inv)/n_bat)
#         if (type(discharge_p)==float) or (type(discharge_p)==int):
#           discharge_p_limit = discharge_p
#         else:
#           discharge_p_limit = pd.DataFrame([discharge_p.values for i in index], index=index)
#
#         store2inv = np.minimum(nedeed, discharge_p_limit)
#
#         # From inverter to load
#         inv2load = pv2inv.multiply(n_inv) + store2inv.multiply(n_inv * n_bat)
#
#         # From grid to load
#         grid2load = np.maximum(demand.subtract(inv2load), 0)
#
#         res_pv = np.maximum(users_pv.subtract(pv2inv), 0)
#         res_store = np.maximum(SOC.subtract(store2inv), 0)
#
#         # From pv to inverter & From inverter to grid
#         #todo: formula for battery incorporation
#         inv2grid=np.maximum(users_pv.subtract(pv2inv), 0) * n_inv
#         #inv2grid = np.maximum(res_pv + res_store - SOC.shift(-1).fillna(0), 0) * n_inv
#
#         # From pv to store
#         pv2store = np.maximum(res_pv - inv2grid/n_inv, 0)
#
#         # Index with time change
#         demand.index = index_TC
#         users_pv.index = index_TC
#         SOC.index = index_TC
#         pv2inv.index = index_TC
#         store2inv.index = index_TC
#         inv2grid.index = index_TC
#         grid2load.index = index_TC
#         inv2load.index = index_TC
#         pv2store.index = index_TC
#
#         return {'demand': demand, 'users_pv': users_pv, 'pv2inv': pv2inv, 'store2inv': store2inv,
#                 'grid2load': grid2load, 'SOC': SOC, 'inv2load': inv2load,
#                 'inv2grid': inv2grid, 'pv2store': pv2store}
    

def create_index_with_time_change (start, end, first_hours=None, second_hours=None, first_date=None, second_date=None):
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
    season = pd.Series(index=pd.Timestamp(index),dtype=object)
    valley_or_peak = pd.Series(index=index,dtype=object)
    electricity_price = pd.Series(index=index,dtype=float)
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
    electricity_price_2=electricity_price_2.stack()
    return electricity_price_2


def total_production_from_radiation (index, lat, lon, kWp, bat, angle, aspect, Path):
    
    from pvgistools.pvgistools import pvgis

    # pv_df = pvgis(lat=lat, lon=lon, peakpower=kWp, angle=angle, aspect=aspect)
    # pv_df.to_csv(Path, sep=',')
    pv_df = pd.read_csv(r'C:\Users\oriol\Downloads\PVGIS2.csv')
    factorpv=PV_FIELD_RES/3
    pv = pv_df['P'] * factorpv / 1000
    batratio=int(bat/kWp)
    pv = pv.shift(1).fillna(0) # From UTC to UTC +1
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
    writer = pd.ExcelWriter(filename + '.xlsx', engine='xlsxwriter')

    for i in range(len(title_sheet)):
        # Convert the dataframe to an XlsxWriter Excel object.
        data[i].to_excel(writer, sheet_name=title_sheet[i])

    # Close the Pandas Excel writer and output the Excel file.
    writer.save()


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
        #'inverter efficiency': community.PV_field.efficiency,
        'kWp cost PV': community.PV_field.kWp_cost,
        'PV maintenance cost': community.PV_field.pv_maintenance_cost,
        'kWp': community.PV_field.kWp * community.fixed_coefficient,
        'm2': m2,
        'ratio kWp/m2':ratio,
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
    writer = pd.ExcelWriter(filename + '.xlsx', engine='xlsxwriter')

    for i in range(len(title_sheet)):
        # Convert the dataframe to an XlsxWriter Excel object.
        data[i].to_excel(writer, sheet_name=title_sheet[i])

    # Close the Pandas Excel writer and output the Excel file.
    writer.save()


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
    writer = pd.ExcelWriter(filename + '.xlsx', engine='xlsxwriter')

    for i in range(len(title_sheet)):
        # Convert the dataframe to an XlsxWriter Excel object.
        data[i].to_excel(writer, sheet_name=title_sheet[i])

    # Close the Pandas Excel writer and output the Excel file.
    writer.save()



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
    writer = pd.ExcelWriter(filename + '.xlsx', engine='xlsxwriter')

    for i in range(len(title_sheet)):
        # Convert the dataframe to an XlsxWriter Excel object.
        data[i].to_excel(writer, sheet_name=title_sheet[i])

    # Close the Pandas Excel writer and output the Excel file.
    writer.save()


    """def Simplify_Compensation_Method_Dynamic_With_Battery(self, economic_parameters, demand, energy_result):

        return simplify_compensation_method_dynamic_with_battery(community=self,
                                                                 economic_parameters=economic_parameters,
                                                                 demand=demand,
                                                                 users_pv=energy_result['users_pv'],
                                                                 grid2load=energy_result['grid2load'],
                                                                 inv2load=energy_result['inv2load'],
                                                                 inv2grid=energy_result['inv2grid'],
                                                                 pv2inv1=energy_result['pv2inv1'],
                                                                 pv2inv2=energy_result['pv2inv2'],
                                                                 store2inv1=energy_result['store2inv1'],
                                                                 store2inv2=energy_result['store2inv2'],
                                                                 sold2members_pv=energy_result['sold2members_pv'],
                                                                 sold2members_store=energy_result['sold2members_store'],
                                                                 pv2store=energy_result['pv2store'],
                                                                 SOC=energy_result['SOC'])

    def Simplify_Compensation_Method_Dynamic_Without_Battery(self, economic_parameters, demand, energy_result):

        return simplify_compensation_method_dynamic_without_battery(community=self,
                                                                    economic_parameters=economic_parameters,
                                                                    demand=demand,
                                                                    users_pv=energy_result['users_pv'],
                                                                    grid2load=energy_result['grid2load'],
                                                                    inv2load=energy_result['inv2load'],
                                                                    inv2grid=energy_result['inv2grid'],
                                                                    pv2inv1=energy_result['pv2inv1'],
                                                                    pv2inv2=energy_result['pv2inv2'],
                                                                    sold2members_pv=energy_result['sold2members_pv'],
                                                                    )

    def Simplify_Compensation_Method_Fixed_With_Battery(self, economic_parameters, demand, energy_result):

        return simplify_compensation_method_fixed_with_battery(community=self,
                                                               economic_parameters=economic_parameters,
                                                               demand=demand,
                                                               users_pv=energy_result['users_pv'],
                                                               grid2load=energy_result['grid2load'],
                                                               inv2load=energy_result['inv2load'],
                                                               inv2grid=energy_result['inv2grid'],
                                                               pv2inv=energy_result['pv2inv'],
                                                               store2inv=energy_result['store2inv'],
                                                               SOC=energy_result['SOC'])

    def Simplify_Compensation_Method_Fixed_Without_Battery(self, economic_parameters, demand, energy_result):

        return simplify_compensation_method_fixed_without_battery(community=self,
                                                                  economic_parameters=economic_parameters,
                                                                  demand=demand,
                                                                  users_pv=energy_result['users_pv'],
                                                                  grid2load=energy_result['grid2load'],
                                                                  inv2load=energy_result['inv2load'],
                                                                  inv2grid=energy_result['inv2grid'],
                                                                  pv2inv=energy_result['pv2inv'],
                                                                  )

    def Pool_Dynamic_With_Battery(self, economic_parameters, demand, energy_result):

        return Pool_dynamic_with_battery(community=self,
                                         economic_parameters=economic_parameters,
                                         demand=demand,
                                         users_pv=energy_result['users_pv'],
                                         grid2load=energy_result['grid2load'],
                                         inv2load=energy_result['inv2load'],
                                         inv2grid=energy_result['inv2grid'],
                                         pv2inv1=energy_result['pv2inv1'],
                                         pv2inv2=energy_result['pv2inv2'],
                                         store2inv1=energy_result['store2inv1'],
                                         store2inv2=energy_result['store2inv2'],
                                         sold2members_pv=energy_result['sold2members_pv'],
                                         sold2members_store=energy_result['sold2members_store'],
                                         pv2store=energy_result['pv2store'],
                                         SOC=energy_result['SOC'])

    def Pool_Dynamic_Without_Battery(self, economic_parameters, demand, energy_result):

        return Pool_dynamic_without_battery(community=self,
                                            economic_parameters=economic_parameters,
                                            demand=demand,
                                            users_pv=energy_result['users_pv'],
                                            grid2load=energy_result['grid2load'],
                                            inv2load=energy_result['inv2load'],
                                            inv2grid=energy_result['inv2grid'],
                                            pv2inv1=energy_result['pv2inv1'],
                                            pv2inv2=energy_result['pv2inv2'],
                                            sold2members_pv=energy_result['sold2members_pv']
                                            )

    def Pool_Fixed_With_Battery(self, economic_parameters, demand, energy_result):

        return pool_method_fixed_with_battery(community=self,
                                              economic_parameters=economic_parameters,
                                              demand=demand,
                                              users_pv=energy_result['users_pv'],
                                              grid2load=energy_result['grid2load'],
                                              inv2load=energy_result['inv2load'],
                                              inv2grid=energy_result['inv2grid'],
                                              pv2inv=energy_result['pv2inv'],
                                              store2inv=energy_result['store2inv'],
                                              SOC=energy_result['SOC'])

    def Pool_Fixed_Without_Battery(self, economic_parameters, demand, energy_result):

        return Pool_fixed_without_battery(community=self,
                                          economic_parameters=economic_parameters,
                                          demand=demand,
                                          users_pv=energy_result['users_pv'],
                                          grid2load=energy_result['grid2load'],
                                          inv2load=energy_result['inv2load'],
                                          inv2grid=energy_result['inv2grid'],
                                          pv2inv=energy_result['pv2inv'],
                                          )
"""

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

def pv_willingness_factor_time(income_quartile, wealth_quartile, risk_averse,
                               moran_index,
                               year=0,
                               # timing params for the ramp of Moran influence
                               moran_ramp_years=10,
                               moran_ramp_type='logistic',
                               moran_weight_base=0.01,  # starting weight for Moran
                               moran_weight_max=0.25,  # max weight Moran can reach
                               # optionally cap raw moran value itself (neighbour effect can't exceed this)
                               moran_value_cap=1.0,
                               # baseline adoption references (tuneable)
                               income_adoption=None,
                               wealth_adoption=None,
                               # relative importance of non-moran features when Moran is at base (they get scaled)
                               other_weights=None,
                               logistic_steepness=10.0):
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
    #new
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
    return float(np.round(factor, 4))
