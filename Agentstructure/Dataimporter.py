"""
Prioritize the measures per building. Should also be applied to public space
SPDX - License - Identifier: LGPL - 3.0 - or -later
Copyright © 2025 Oriol Gavaldà
Project Coder Oriol Gavalda oriol.gavalda@concordia.ca
"""
from pathlib import Path
from Agentstructure.Classes import *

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
  data = pd.read_csv(filename, delimiter=',')
  index_data = pd.date_range(start='01-01-2019', end='31-12-2019 23:00', freq='h')
  partial_demand = data.set_index(index_data)
  electricity_pool_price = pd.read_csv(file_path,delimiter=',').set_index(index)
  electricity_pool_price =electricity_pool_price*2
  demand = partial_demand
  demand=demand.drop(['Datahora'],axis=1)
  return demand, electricity_pool_price