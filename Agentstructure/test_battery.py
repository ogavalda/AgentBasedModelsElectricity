from dataclasses import dataclass, field

from Agentstructure.Functions.Functions import *
import pandas as pd
import numpy as np
from datetime import timedelta
import math
from numpy_financial import npv
#from pvgistools import pvgis



LATITUDE = 43
LONGITUDE = -3
INCREASE_PRICE = 0.02
INCREASE_PRICE_ELECTRICITY = 0.02
INCREASE_PRICE_ELECTRICITY_LR = INCREASE_PRICE_ELECTRICITY * 0.5
INCREASE_PRICE_ELECTRICITY_HR = INCREASE_PRICE_ELECTRICITY * 2
PV_FIELD_RES = 3  # kWp, PV for residential
SLOPE_RES = 30
AZIMUT_RES = 0
PV_FIELD_IND = 40  # kWp, PV for industrial
SLOPE_IND = 30
AZIMUT_IND = 0  # degrees
PV_FIELD_TER = 10  # kWp, PV for tertiary
SLOPE_TER = 30
AZIMUT_TER = 0
BATTERY_RES = 8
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
ELECTRICITY_CO2_FACTOR_SELF = 0.3  # kg CO2 per kWhel
ELECTRICITY_CO2_FACTOR_OUT = 0.3  # kg CO2 per kWhel
EMBODIED_ENERGY_PV = 615  # kg CO2 per kWp https://etude.co.uk/how-we-work/low-embodied-carbon-of-pv/
EMBODIED_ENERGY_BATTERY = 73  # kg CO2 per kWh https://www.transportenvironment.org/wp-content/uploads/2021/07/2019_11_Analysis_CO2_footprint_lithium-ion_batteries.pdf
PRICE_FACTOR = 1.7
FIX_COST = 0.14
ELECTRICITY_TAXES = 0.5
BATTERY_LIFE_TIME = 10
DISCOUNT_RATE_LR = DISCOUNT_RATE * 2
DISCOUNT_RATE_HR = DISCOUNT_RATE * 0.5


from pathlib import Path




def import_data():
  file_path = (Path(__file__).parent.parent/'data'/'electricitypoolprice_2.csv')
  file_path_2 = (Path(__file__).parent.parent/'data'/'demtotal.csv')

  # captura de les demandes de residencial, industrial i terciari
  filename = file_path_2
  index = create_index_with_time_change(start='01-01-2019',
                                        end='31-12-2019',
                                        first_hours=1,
                                        second_hours=-1,
                                        first_date='31-03-2019 2:00:00',
                                        second_date='27-10-2019 2:00:00')
  data = pd.read_csv(filename, delimiter=';')
  index_data = pd.date_range(start='01-01-2019', end='31-12-2019 23:00', freq='h')
  partial_demand = data.set_index(index_data)
  electricity_pool_price = pd.read_csv(file_path,delimiter=',').set_index(index)
  electricity_pool_price =electricity_pool_price*3
  demand = partial_demand
  demand=demand.drop(['Datahora'],axis=1)
  return demand, electricity_pool_price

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
        self._index = create_index_with_time_change(start='01-01-2019',
                                                    end='31-12-2019',
                                                    first_hours=1,
                                                    second_hours=-1,
                                                    first_date='31-03-2019 2:00:00',
                                                    second_date='27-10-2019 2:00:00')

    def _pvcalc(self):
        # The objective of this part of the code is to calculate the eneryg balance of PV, as well as the incomes,
        # depending on the typology of rate and production/consumption
        # todo: change element fields to catalog structure
        PV_field_tec = PVField(efficiency=0.98,
                               yearly_module_degradation=0.01,
                               kWp=self._pv_field)
        Battery_REAL_tec = Battery(efficiency=0.9,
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
                                                   angle=self._slope,
                                                   aspect=self._azimuth,
                                                   Path=r'C:\Users\oriol.gavalda\Downloads\pvgis.csv')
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
        kWp_c = (-113.5 * math.log(self._pv_field) + 2426.5) * self._pv_field * 0.9
        kWp_maint = 10 * self._pv_field
        bat_cost = 300 * self._battery
        pv_maint = self._pv_field * 10
        bat_maint = self._battery * 10
        energy_result_global, community = self._pvcalc()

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
        hourlyfix = []

        if self._rate_type == 1:
            for i in range(8760): hourlyfix.append(90 / 8760)
        elif self._rate_type == 3:
            for i in range(8760): hourlyfix.append(4000 / 8760)
        else:
            for i in range(8760): hourlyfix.append(90 / 8760)
        hourlyfix = pd.DataFrame(hourlyfix)
        hourlyfix = hourlyfix.set_index(self._index)
        # todo:Convert this part to xml, with the decided variables

        # Creation of the factor to incorporate the duck curve. It will be individual. Economic analysis will be individual

        self._factor = pd.Series([1 for x in range(8760)])
        factor = pd.DataFrame(self._factor)
        factor = factor.set_index(self._index)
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
        economic_incomes_variable[0] = (energy_result_global['inv2grid'] * electrical_market['pool'])
        # Variable containing the yearly results from the balance
        economic_results[0] = hourlyfix[0] + economic_results_variable[0] - economic_incomes_variable[0]
        # Calculating hourly values of imported electricity and exported electricity scenario without PV
        economic_results_variable[1] = energy_result_global['demand'] * consumer_tariffs['pool']
        economic_incomes_variable[1] = 0
        economic_results[1] = hourlyfix[0] + economic_results_variable[1]

        economic_results.columns = ['WithPV', 'WithoutPV']
        economic_results_variable.columns = ['WithPV', 'WithoutPV']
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


def FixedCoefficientSelfConsumption(community, index_TC, user_name, pv, demand):
    fixed_coefficient = 1
    n_inv = 1
    battery = community.battery

    index = pd.date_range(start=index_TC[0], end=index_TC[-1], freq='h')

    pv.index = index
    demand.index = index
    users_pv = pd.DataFrame(index=index)
    users_pv = pv

    users_pv = users_pv.squeeze()

    if battery is None:
        # From PV to inverter
        pv2inv = np.minimum(users_pv, demand.divide(n_inv))

        # From inverter to load
        inv2load = pv2inv.multiply(n_inv)

        # From grid to load
        grid2load = np.maximum(demand.subtract(inv2load), 0)

        # From inverter to grid
        inv2grid = np.maximum(users_pv.subtract(pv2inv), 0) * n_inv

        # Index with time change
        demand.index = index_TC
        users_pv.index = index_TC
        pv2inv.index = index_TC
        inv2load.index = index_TC
        grid2load.index = index_TC
        inv2grid.index = index_TC

        return {'demand': demand, 'users_pv': users_pv, 'pv2inv': pv2inv, 'inv2load': inv2load, 'grid2load': grid2load,
                'inv2grid': inv2grid}

    else:
        DOD = battery.DOD
        n_bat = battery.efficiency
        discharge_p = battery.discharge_power
        charge_p = battery.charge_power
        bat_e = battery.capacity
        demand = demand.reset_index(drop=True)
        users_pv = users_pv.reset_index(drop=True)

        # Calculation of state of charge
        SOC = pd.Series(index=demand.index).fillna(0.0)
        SOC.loc[0] = battery.capacity

        # Residual demand
        resDem = np.maximum(0.0, demand - users_pv * n_inv)

        # Residual PV
        resPV = np.maximum(0.0, users_pv - demand / n_inv)

        soc_np = np.matrix(SOC.values)
        resPV_np = np.matrix(resPV.values)
        resDem_np = np.matrix(resDem.values)
        n_bat=1
        x=0
        y=0
        for i in range(0, len(index) - 1):
            x=resPV_np[0,i]
            y=soc_np[0,i]
            soc_np[0,i + 1] = np.minimum(np.minimum(resPV_np[0,i], charge_p), bat_e - soc_np[0,i]) + soc_np[0,i]
            j=soc_np[0,i+1]
            soc_np[0,i+1] -= np.minimum(
                np.minimum(resDem_np[0,i] / (n_bat * n_inv), discharge_p), soc_np[0,i] - DOD
            )

        SOC = pd.DataFrame(soc_np[0])
        SOC = SOC.T
        SOC=SOC.squeeze()
        # SOC.set_index(index)
        # SOC.columns = ['2']
        # demand=pd.DataFrame(demand)
        # demand = demand.set_index(index)
        # users_pv=pd.DataFrame(users_pv)
        # users_pv = users_pv.set_index(index)

        # From pv to inverter
        pv2inv = np.minimum(users_pv, demand.divide(n_inv))

        # From store to inverter
        available = np.maximum(SOC - DOD, 0)
        available=available.squeeze()
        nedeed = np.minimum(available, (demand / n_inv - pv2inv) / n_bat)
        discharge_p_limit = pd.Series(index=demand.index).fillna(discharge_p)
        store2inv = np.minimum(nedeed, discharge_p_limit)

        # From inverter to load
        inv2load = pv2inv * n_inv + store2inv * (n_inv * n_bat)

        # From grid to load
        grid2load = np.maximum(demand - inv2load, 0)

        res_pv = np.maximum(users_pv.subtract(pv2inv), 0)
        res_store = np.maximum(SOC.subtract(store2inv), 0)

        # From pv to inverter & From inverter to grid
        inv2grid = np.maximum(res_pv + res_store - SOC.shift(-1).fillna(0), 0) * n_inv

        # From pv to store
        pv2store = np.maximum(res_pv - inv2grid / n_inv, 0)

        # Index with time change
        demand.index = index_TC
        users_pv.index = index_TC
        SOC.index = index_TC
        pv2inv.index = index_TC
        store2inv.index = index_TC
        inv2grid.index = index_TC
        grid2load.index = index_TC
        inv2load.index = index_TC
        pv2store.index = index_TC

        return {'demand': demand, 'users_pv': users_pv, 'pv2inv': pv2inv, 'store2inv': store2inv,
                'grid2load': grid2load, 'SOC': SOC, 'inv2load': inv2load,'inv2grid': inv2grid,
                'pv2store': pv2store}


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


def total_production_from_radiation(index, lat, lon, kWp, angle, aspect, Path):
    from pvgistools.pvgistools import pvgis

    # pv_df = pvgis(lat=lat, lon=lon, peakpower=kWp, angle=angle, aspect=aspect)
    # pv_df.to_csv(Path, sep=',')
    pv_df = pd.read_csv(r'C:\Users\oriol.gavalda\Downloads\pvgis.csv', sep=',')
    pv = pv_df['P'] / 1000
    pv = pv.shift(1).fillna(0)  # From UTC to UTC +1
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


def DynamicCoefficientSelfConsumption(community):
    fixed_coefficient = community.fixed_coefficient
    kWp = np.array([pv.kWp for pv in community.pv]).sum()
    n_inv = np.array([pv.efficiency * pv.kWp for pv in community.pv]).sum() / kWp
    battery = community.battery
    index = community.index
    user_name = community.user_names
    pv = community.production
    demand = community.demand

    pv.index = index
    demand.index = index
    users_pv = pd.DataFrame(index=index, columns=user_name)
    for i in user_name:
        users_pv[i] = pd.Series(fixed_coefficient[i] * pv)

    # First delivery from PV to inverter
    pv2inv1 = np.minimum(users_pv, demand / n_inv)
    res_load = np.maximum(demand.subtract(pv2inv1 * n_inv), 0)
    res_pv = np.maximum(users_pv.subtract(pv2inv1), 0)

    # Second delivery from PV to inverter
    dyn_coeff_s = res_pv.div(res_pv.sum(axis=1), axis=0).fillna(0)
    dyn_coeff_c = res_load.div(res_load.sum(axis=1), axis=0).fillna(0)
    pv2inv2 = np.minimum(dyn_coeff_c.multiply(res_pv.sum(axis=1), axis=0), res_load / n_inv)
    res_load -= pv2inv2 * n_inv
    sold2members_pv = dyn_coeff_s.multiply(pv2inv2.sum(axis=1), axis=0)

    if battery is None:
        # From grid to load
        grid2load = np.maximum(demand.subtract((pv2inv1.add(pv2inv2) * n_inv)), 0)

        # From inverter to grid
        inv2grid = np.maximum(users_pv.subtract(pv2inv1.add(sold2members_pv)), 0) * n_inv

        # From inverter to load
        inv2load = (pv2inv1 + pv2inv2) * n_inv

        # Hourly dynamic coefficient
        dyn_coefficient = (pv2inv1 + pv2inv2).div((pv2inv1.sum(axis=1) + pv2inv2.sum(axis=1)), axis=0).fillna(0)

        pv2inv = pv2inv1 + pv2inv2

        return users_pv, pv2inv1, pv2inv2, pv2inv, grid2load, inv2grid, dyn_coefficient, sold2members_pv, inv2load

    else:
        DOD = battery.DOD
        n_bat = battery.efficiency
        discharge_p = battery.discharge_power
        charge_p = battery.charge_power
        bat_e = battery.capacity

        # Calculation of state of charge
        SOC = pd.DataFrame(index=index, columns=user_name).fillna(0.0)
        SOC.loc[index[0]] = fixed_coefficient * battery.initial_SOC

        soc_np = np.matrix(SOC.values)
        users_pv_np = np.matrix(users_pv.values)
        demand_np = np.matrix(demand.values)
        for i in range(0, len(index) - 1):
            consumed_energy_pv = np.minimum(demand_np[i].sum() / n_inv, users_pv_np[i].sum())
            consumed_energy_store = np.minimum(
                np.minimum(
                    (demand_np[i].sum() / n_inv - consumed_energy_pv) / n_bat, np.maximum(soc_np[i].sum() - DOD, 0.0)
                ),
                discharge_p,
            )
            surplus = np.maximum(
                np.maximum(users_pv_np[i].sum() + soc_np[i].sum(), 0.0) - consumed_energy_pv - consumed_energy_store,
                0.0,
            )
            energy2SOC = np.minimum(surplus, bat_e)
            soc_np[i + 1] = fixed_coefficient.values * (np.minimum(energy2SOC, soc_np[i].sum() + charge_p))

        SOC = pd.DataFrame(soc_np)
        SOC = SOC.set_index(index)
        SOC.columns = user_name

        # First delivery from battery to inverter
        discharge = pd.DataFrame(
            ([fixed_coefficient.values * discharge_p] * len(index)), index=index, columns=user_name
        )
        available_SOC = np.minimum(np.maximum(SOC - fixed_coefficient * DOD, 0), discharge)
        store2inv1 = np.minimum(available_SOC, res_load / (n_bat * n_inv))
        res_load -= store2inv1 * n_inv * n_bat
        res_bat = available_SOC.subtract(store2inv1)

        # Second delivery from battery to inverter
        res_load = np.maximum(res_load, 0)
        res_bat = np.maximum(res_bat, 0)
        dyn_coeff_s_bat = res_bat.div(res_bat.sum(axis=1), axis=0).fillna(0)
        dyn_coeff_c_bat = (res_load.div(res_load.sum(axis=1), axis=0)).fillna(0)
        store2inv2 = np.minimum(dyn_coeff_c_bat.multiply(res_bat.sum(axis=1), axis=0), res_load / (n_bat * n_inv))
        sold2members_store = dyn_coeff_s_bat.multiply(store2inv2.sum(axis=1), axis=0)

        # From inverter to load
        inv2load = (pv2inv1 + pv2inv2) * n_inv + (store2inv1 + store2inv2) * n_inv * n_bat

        # Surplus
        res_load -= store2inv2 * n_inv * n_bat
        res_bat -= sold2members_store
        res_pv -= sold2members_pv

        # From grid to load
        grid2load = res_load

        # First delivery from pv to battery
        bat_limit = np.minimum(charge_p, bat_e - (SOC.sum(axis=1) - store2inv1.sum(axis=1) - store2inv2.sum(axis=1)))
        pv2store = np.minimum(pd.DataFrame(bat_limit).dot(pd.DataFrame(fixed_coefficient).T), res_pv)
        res_pv2store = np.maximum(res_pv - pv2store, 0)

        # Second delivery from pv to battery
        bat_limit -= pv2store.sum(axis=1)
        dyn_coeff_store_bat = res_pv2store.div(res_pv2store.sum(axis=1), axis=0).fillna(0)
        pv2store += np.minimum(dyn_coeff_store_bat.multiply(bat_limit, axis=0), res_pv2store)

        # From inverter to grid
        inv2grid = (res_pv - pv2store) * n_inv

        # Hourly dynamic coefficient
        dyn_coefficient = (
            (pv2inv1 + pv2inv2 + store2inv1 + store2inv2)
            .div((pv2inv1.sum(axis=1) + pv2inv2.sum(axis=1) + store2inv1.sum(axis=1) + store2inv2.sum(axis=1)), axis=0)
            .fillna(0)
        )

        pv2inv = pv2inv1 + pv2inv2
        store2inv = store2inv1 + store2inv2

        return (
            users_pv,
            pv2inv1,
            pv2inv2,
            pv2inv,
            store2inv1,
            store2inv2,
            store2inv,
            sold2members_pv,
            sold2members_store,
            grid2load,
            inv2grid,
            dyn_coefficient,
            SOC,
            inv2load,
            pv2store,
        )


demand,electricity_pool_price = import_data() #import data from file, to change for the ep workflow
demand=demand['2']
electricity_pool_price = pd.DataFrame(electricity_pool_price, columns=['pool']) # initialise the pool price, to change it in the costs_workflow
factor = pd.Series([1 for x in range(8760)]) #add the hourly factor, fill in case no data exists


resultats_res = PVbalanceindividual(demand, INCREASE_PRICE, electricity_pool_price, PV_FIELD_RES,
                                            BATTERY_RES, RATE_TYPE_RES, LATITUDE, LONGITUDE, SLOPE_RES, AZIMUT_RES,
                                            factor)
(pv_field,battery,energy_result_global_res, economic_results_res, summary_res, \
    summary_econ_res, summary_environmental_res, initial_PV_CO2_res, \
    hourlyfix,economic_results_variable,economic_incomes_variable) = resultats_res._pvbalance()
