from pathlib import Path
from Agentstructure.Classes import *
import math
class PVbalanceindividual:
  def __init__(self, demand, increaseprice, electricity_pool_price, pv_field, battery, rate_type,
               latitude, longitude, slope, azimut):
    self._demand = demand
    self._increaseprice = increaseprice
    self._electricity_pool = electricity_pool_price
    self._pv_field = pv_field
    self._battery = battery
    self._rate_type = rate_type
    self._latitude=latitude
    self._longitude=longitude
    self._slope = slope
    self._azimuth = azimut
    self._YEARS = 20
    self._DISCOUNTRATE = 0.05
    self._INCREASE_PRICE = 0.03
    self._INCREASE_ELECTRICITY_PRICE = 0.05

  def _pvcalc(self):
    kWp_c=-113.5*math.log(self._pv_field)+2426.5
    index = create_index_with_time_change(start='01-01-2019',
                                      end='31-12-2019',
                                      first_hours=1,
                                      second_hours=-1,
                                      first_date='31-03-2019 2:00:00',
                                      second_date='27-10-2019 2:00:00')
    rate = ElectricRate(index,
                        rate_type=self._rate_type,
                        PeakIniSummer=13,
                        PeakIniWinter=12,
                        PeakEndSummer=23,
                        PeakEndWinter=22,
                        PeakPriceSummer=0.2163,
                        PeakPriceWinter=0.2163,
                        ValleyPriceSummer=0.2163,
                        ValleyPriceWinter=0.2163,
                        SuperValleyIniSummer=None,
                        SuperValleyIniWinter=None,
                        SuperValleyEndSummer=None,
                        SuperValleyEndWinter=None,
                        SuperValleyPriceSummer=None,
                        SuperValleyPriceWinter=None).electricity_price
    PV_field = PVField(efficiency=0.98,
                       kWp_cost=kWp_c,
                       pv_maintenance_cost=10,
                       yearly_module_degradation=0.01,
                       kWp = self._pv_field)
    pvstring = total_production_from_radiation(index=index,
                                               lat=self._latitude,
                                               lon=self._longitude,
                                               kWp=self._pv_field,
                                               angle=self._slope,
                                               aspect=self._azimuth,
                                               Path=r'C:\Users\JGAVALDA\Downloads\pvgis.csv')
    n_users = 1
    user_name = ['user1']
    users_fixed_coefficient = [1]
    rate = [rate]
    users = [Users(name=user_name[i],
                   fixed_coefficient=users_fixed_coefficient[i],
                   electricity_price=rate[i],
                   surplus_price=self._electricity_pool
                   ) for i in range(n_users)]
    community = Community(users=users,
                          PV_field=PV_field,
                          Pool=True)
    energy_result_global = community.Fixed_Coefficient_SelfConsumption(index=index,
                                                            pv=pvstring,
                                                            demand=(self._demand))
    energy_result_global['grid2load'].fillna(0,inplace=True)
    electrical_market = self._electricity_pool['pool']*(1+self._increaseprice)
    electrical_market = pd.DataFrame(electrical_market)
    electrical_market.columns = ['pool']
    economic_results = pd.DataFrame()
    hombre = energy_result_global['grid2load']['user1']
    economic_results[0] = energy_result_global['grid2load']['user1']*electrical_market['pool']-(energy_result_global['inv2grid']['user1']*electrical_market['pool'])
    economic_results[1] = energy_result_global['demand']['user1']*electrical_market['pool']
    economic_results.columns = ['WithPV', 'WithoutPV']
    summary = pd.DataFrame(index=user_name, columns=energy_result_global.keys())
    summary_econ = pd.DataFrame(index=user_name, columns=economic_results.keys())
    for i in energy_result_global.keys():
        summary[i] = round(energy_result_global[i].sum(),4)
    for i in economic_results.keys():
        summary_econ[i] = round(economic_results[i].sum(),4)
    LCOE = (kWp_c+summary_econ['WithPV'].values[0]*(1-(1/(1+self._DISCOUNTRATE))**self._YEARS)
            /(1-(1/(1+self._DISCOUNTRATE))))/(summary['demand'].values[0]*((1-(1/(1+self._DISCOUNTRATE))
                                                                            **self._YEARS)/(1-(1/(1+self._DISCOUNTRATE)))))
    LCOEbase = (summary_econ['WithoutPV'].values[0]*(1-(1/(1+self._DISCOUNTRATE))**self._YEARS)/
                (1-(1/(1+self._DISCOUNTRATE))))/(summary['demand'].values[0]*(1-(1/(1+0.05))**self._YEARS)
                                                 /(1-(1/(1+self._DISCOUNTRATE))))

    return summary, summary_econ, LCOE, LCOEbase

demand = pd.DataFrame()
index = create_index_with_time_change(start='01-01-2019',
                                      end='31-12-2019',
                                      first_hours=1,
                                      second_hours=-1,
                                      first_date='31-03-2019 2:00:00',
                                      second_date='27-10-2019 2:00:00')
file_path = (Path(__file__).parent/'electricitypoolprice.csv')
file_path_2 = (Path(__file__).parent/'ES0031405905047001NF0F_prova.csv')
filename = file_path_2
data = pd.read_csv(filename, delimiter=',', usecols=['Fecha', 'Hora', 'Residencial', 'Industrial','Terciari'])
first_value = data.iloc[0, 0].split('/')
last_value = data.iloc[-1, 0].split('/')
start = first_value[1] + '-' + first_value[0] + '-' + first_value[2]
end = last_value[1] + '-' + last_value[0] + '-' + last_value[2] + ' 23:00:00'
index_data = pd.date_range(start=start, end=end, freq='H')
partial_demand = data[['Residencial']].set_index(index_data)
electricity_pool_price = pd.read_csv(file_path).set_index(index)
demand = pd.concat([demand, partial_demand])
demand.columns = ['user1']
demand['user1'] = pd.to_numeric(demand['user1'])
demand = pd.DataFrame(demand['user1'], index=index).fillna(0)
partial_demandind = data[['Industrial']].set_index(index_data)
demandind = partial_demandind
demandind.columns = ['user1']
demandind['user1'] = pd.to_numeric(demandind['user1'])
demandind = pd.DataFrame(demandind['user1'], index=index).fillna(0)
partial_demandter = data[['Terciari']].set_index(index_data)
demandter = partial_demandter
demandter.columns = ['user1']
demandter['user1'] = pd.to_numeric(demandter['user1'])
demandter = pd.DataFrame(demandter['user1'], index=index).fillna(0)

TOTAL = PVbalanceindividual(demandter, 0.05, electricity_pool_price, 1.5, 0, 2,
               43, -2, 20, 10)
summary, summary_econ, LCOE, LCOEbase = TOTAL._pvcalc()
print(LCOE)