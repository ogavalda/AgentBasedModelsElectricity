import pandas as pd
import numpy as np
from datetime import timedelta


def FixedCoefficientSelfConsumption(community, index_TC, user_name, pv, demand):
    fixed_coefficient = community.fixed_coefficient
    n_inv = community.PV_field.efficiency
    battery = community.battery

    index = pd.date_range(start=index_TC[0], end=index_TC[-1], freq='H')

    pv.index = index
    demand.index = index
    users_pv = pd.DataFrame(index=index, columns=user_name)
    for i in user_name:
        users_pv[i] = pd.Series(fixed_coefficient[i] * pv)
        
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

        # Calculation of state of charge
        SOC = pd.DataFrame(index=index, columns=user_name).fillna(0)
        SOC.loc[index[0]] = battery.initial_SOC
        for i in index[:-1]:
            consumed_energy_pv = np.minimum(demand.loc[i] / n_inv, users_pv.loc[i])

            consumed_energy_bat = np.minimum(np.minimum((demand.loc[i] / n_inv - consumed_energy_pv) / n_bat,
                                                        np.maximum(SOC.loc[i] - DOD, 0)), discharge_p)

            surplus = np.maximum(np.maximum(users_pv.loc[i] + SOC.loc[i],
                                            0) - consumed_energy_pv - consumed_energy_bat, 0)

            energy2SOC = np.minimum(surplus, bat_e)

            SOC.loc[i + timedelta(hours=1)] = np.minimum(energy2SOC, SOC.loc[i] + charge_p)

        # From pv to inverter
        pv2inv = np.minimum(users_pv, demand.divide(n_inv))
        
        # From store to inverter
        available = np.maximum(SOC - DOD, 0)
        nedeed = np.minimum(available, (demand/n_inv - pv2inv)/n_bat)
        discharge_p_limit = pd.DataFrame([discharge_p.values for i in index], index=index, columns=user_name)
        store2inv = np.minimum(nedeed, discharge_p_limit)

        # From inverter to load
        inv2load = pv2inv.multiply(n_inv) + store2inv.multiply(n_inv * n_bat)

        # From grid to load
        grid2load = np.maximum(demand.subtract(inv2load), 0)

        res_pv = np.maximum(users_pv.subtract(pv2inv), 0)
        res_store = np.maximum(SOC.subtract(store2inv), 0)

        # From pv to inverter & From inverter to grid 
        inv2grid = np.maximum(res_pv + res_store - SOC.shift(-1).fillna(0), 0) * n_inv
   
        # From pv to store
        pv2store = np.maximum(res_pv - inv2grid/n_inv, 0)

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
                'grid2load': grid2load, 'SOC': SOC, 'inv2load': inv2load,
                'inv2grid': inv2grid, 'pv2store': pv2store}
