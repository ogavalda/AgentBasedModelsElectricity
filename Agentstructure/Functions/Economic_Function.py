import numpy as np
import pandas as pd


def discounted_payback_period(rate, cash_flows=list()):
    cf_df = pd.DataFrame(cash_flows, columns=['UndiscountedCashFlows'])
    cf_df.index.name = 'Year'
    cf_df['DiscountedCashFlows'] = np.pv(rate=rate, pmt=0, nper=cf_df.index, fv=-cf_df['UndiscountedCashFlows'])
    cf_df['CumulativeDiscountedCashFlows'] = np.cumsum(cf_df['DiscountedCashFlows'])
    if cf_df.CumulativeDiscountedCashFlows[cf_df.index[-1]] >= 0:
        final_full_year = cf_df[cf_df.CumulativeDiscountedCashFlows < 0].index.values.max()
        fractional_yr = -cf_df.CumulativeDiscountedCashFlows[final_full_year] / cf_df.DiscountedCashFlows[
            final_full_year + 1]
        payback_period = final_full_year + fractional_yr
        return payback_period
    else:
        return None


def simplify_compensation_method_dynamic_with_battery(community, economic_parameters, demand, users_pv,
                                                      grid2load, inv2load, inv2grid, pv2inv1, pv2inv2, store2inv1,
                                                      store2inv2, sold2members_pv, sold2members_store, pv2store, SOC):
    kWp = community.PV_field.kWp
    kWp_cost = community.PV_field.kWp_cost
    pv_m_cost = community.PV_field.pv_maintenance_cost
    n_inv = community.PV_field.efficiency
    degradation = community.PV_field.yearly_module_degradation

    bat_e = community.battery.capacity
    bat_e_cost = community.battery.bat_maintenance_cost
    bat_p = community.battery.charge_power
    bat_p_cost = community.battery.bat_power_cost
    bat_m_cost = community.battery.bat_maintenance_cost
    initial_SOC = community.battery.initial_SOC
    n_bat = community.battery.efficiency


    electricity_price = community.electricity_price
    compensation_price = community.compensation_price
    fixed_coefficient = community.fixed_coefficient
    surplus_price = community.surplus_price

    inflation = economic_parameters.inflation
    IPC_electricity = economic_parameters.IPC_electricity
    years = economic_parameters.years
    rate = economic_parameters.rate

    CAPEX = (kWp * kWp_cost + bat_e * bat_e_cost + bat_p * bat_p_cost) * fixed_coefficient

    OPEX_maintenance = [np.append([- (pv_m_cost * kWp + bat_m_cost * bat_p) * j],
                                  -(pv_m_cost * kWp + bat_m_cost * bat_p) * j * np.power((1 + inflation),
                                                                                         range(1, years)))
                        for i, j in enumerate(fixed_coefficient)]
    
    monthy_index = grid2load.index.month

    monthly_grid2load_cost = grid2load.multiply(electricity_price).groupby(monthy_index).sum()

    grid2load_cost = monthly_grid2load_cost.sum()

    load_sv = inv2load.multiply(electricity_price).sum()

    monthly_grid_sv = [np.minimum((inv2grid[j].multiply(surplus_price[i]).groupby(monthy_index)).sum(),
                                  monthly_grid2load_cost[j])
                       if isinstance(surplus_price[i], float)
                       else np.minimum(surplus_price[i].iloc[:, 0].multiply(inv2grid[j],
                                                                            axis=0).groupby(monthy_index).sum(),
                                       monthly_grid2load_cost[j])
                       for i, j in enumerate(fixed_coefficient.index)]

    grid_sv = pd.Series([i.sum() for i in monthly_grid_sv], index=fixed_coefficient.index)

    max_unpaid_surplus = [(inv2grid[j].multiply(surplus_price[i]).groupby(monthy_index).sum())
                                if isinstance(surplus_price[i], float)
                                else (surplus_price[i].iloc[:, 0].multiply(inv2grid[j],
                                                                           axis=0).groupby(monthy_index).sum())
                                for i, j in enumerate(fixed_coefficient.index)]

    unpaid_surplus = pd.Series([i.sum() for i in max_unpaid_surplus], index=fixed_coefficient.index) - grid_sv

    balance_pv = sold2members_pv.sum() - pv2inv2.sum()

    balance_battery = sold2members_store.sum() - store2inv2.sum()

    balance_charge_discharge = (pv2store.sum() - store2inv1.sum() - store2inv2.sum() + initial_SOC * fixed_coefficient -
                                (SOC.iloc[-1] - store2inv1.iloc[-1] - store2inv2.iloc[-1]))

    balance = (balance_pv + balance_battery + balance_charge_discharge).multiply(compensation_price)

    OPEX_sv = [np.append([i + j + k], (i + j + k) * np.power((1 - degradation) * (1 + IPC_electricity), range(
        1, years))) for i, j, k in zip(load_sv, grid_sv, balance)]

    CashFlow = [i + j for i, j in zip(OPEX_maintenance, OPEX_sv)]

    cash_flow = [np.append([-i], j) for i, j in zip(CAPEX, CashFlow)]

    npv = [np.npv(rate, i) for i in cash_flow]

    irr = [np.irr(i) * 100 for i in cash_flow]

    payback_period = [discounted_payback_period(rate, i) for i in cash_flow]

    percent_self_consumed = inv2load.sum() / users_pv.sum().sum()

    percent_sold_to_grid = inv2grid.sum() / users_pv.sum().sum()

    battery_losses = (store2inv1.sum() + store2inv2.sum()) * (1 - n_bat) / users_pv.sum().sum()
    
    inverter_losses = (pv2inv1.sum() + pv2inv2.sum() +
                       (inv2grid.sum()/n_inv) + (store2inv1.sum() + store2inv2.sum()) * n_bat) * (
                              1 - n_inv) / users_pv.sum().sum()

    percent_losses = battery_losses + inverter_losses

    percent_demand = inv2load.sum() / demand.sum()

    percentile_25 = SOC.quantile(0.25)

    percentile_50 = SOC.quantile(0.5)

    percentile_75 = SOC.quantile(0.75)

    result = round(pd.DataFrame({
        'CAPEX [€]': CAPEX,
        'grid cost [€/year]': grid2load_cost,
        'savings [€/year]': load_sv,
        'income [€/year]': grid_sv,
        'unpaid surplus [€/year]': unpaid_surplus,
        'balance [€/year]': balance,
        'OPEX savings [€ / year]': [i[0] for i in OPEX_sv],
        'OPEX maintenance [€/year]': [i[0] for i in OPEX_maintenance],
        'cash flow [€/year]': [i[0] for i in CashFlow],
        'npv [€]': npv,
        'irr [%]': irr,
        'payback period [year]': payback_period,
        'covered demand [%]': percent_demand * 100,
        'self consumed [%]': percent_self_consumed * 100,
        'sold to grid [%]': percent_sold_to_grid * 100,
        'inverter losses[%]': inverter_losses * 100,
        'battery losses [%]': battery_losses * 100,
        'losses [%]': percent_losses * 100,
        'percentile 25 use of battery [kWh]': percentile_25,
        'percentile 50 use of battery [kWh]': percentile_50,
        'percentile 75 use of battery [kWh]': percentile_75}), 3)

    total_cash_flow = [sum(i) for i in zip(*cash_flow)]

    result.loc['TOTAL', :] = round(result.sum(), 3)
    result.loc['TOTAL', 'covered demand [%]'] = (inv2load.sum().sum() / demand.sum().sum()) * 100
    result.loc['TOTAL', 'npv [€]'] = np.npv(rate, total_cash_flow)
    result.loc['TOTAL', 'irr [%]'] = np.irr(total_cash_flow) * 100
    result.loc['TOTAL', 'payback period [year]'] = discounted_payback_period(rate, total_cash_flow)
    result.loc['TOTAL', 'percentile 25 use of battery [kWh]'] = SOC.sum(axis=1).quantile(0.25)
    result.loc['TOTAL', 'percentile 50 use of battery [kWh]'] = SOC.sum(axis=1).quantile(0.5)
    result.loc['TOTAL', 'percentile 75 use of battery [kWh]'] = SOC.sum(axis=1).quantile(0.75)


    return result


def Pool_dynamic_with_battery(community, economic_parameters, demand, users_pv,
                              grid2load, inv2load, inv2grid, pv2inv1, pv2inv2, store2inv1,
                              store2inv2, sold2members_pv, sold2members_store, pv2store, SOC):
    kWp = community.PV_field.kWp
    kWp_cost = community.PV_field.kWp_cost
    pv_m_cost = community.PV_field.pv_maintenance_cost
    n_inv = community.PV_field.efficiency
    degradation = community.PV_field.yearly_module_degradation

    bat_e = community.battery.capacity
    bat_e_cost = community.battery.bat_maintenance_cost
    bat_p = community.battery.charge_power
    bat_p_cost = community.battery.bat_power_cost
    bat_m_cost = community.battery.bat_maintenance_cost
    initial_SOC = community.battery.initial_SOC
    n_bat = community.battery.efficiency

    electricity_price = community.electricity_price
    compensation_price = community.compensation_price
    fixed_coefficient = community.fixed_coefficient
    surplus_price = community.surplus_price

    IPC_electricity = economic_parameters.IPC_electricity
    inflation = economic_parameters.inflation
    years = economic_parameters.years
    rate = economic_parameters.rate

    CAPEX = (kWp * kWp_cost + bat_e * bat_e_cost + bat_p * bat_p_cost) * fixed_coefficient

    OPEX_maintenance = [np.append([- (pv_m_cost * kWp + bat_m_cost * bat_p) * j],
                                  -(pv_m_cost * kWp + bat_m_cost * bat_p) * j * np.power((1 + inflation),
                                                                                         range(1, years)))
                        for i, j in enumerate(fixed_coefficient)]

    monthy_index = grid2load.index.month

    monthly_grid2load_cost = grid2load.multiply(electricity_price).groupby(monthy_index).sum()

    grid2load_cost = monthly_grid2load_cost.sum()

    load_sv = inv2load.multiply(electricity_price).sum()

    grid_sv = pd.DataFrame(inv2grid.values*surplus_price.values, columns=inv2grid.columns, index=inv2grid.index).sum()
    
    balance_pv = sold2members_pv.sum() - pv2inv2.sum()

    balance_battery = sold2members_store.sum() - store2inv2.sum()

    balance_charge_discharge = (pv2store.sum() - store2inv1.sum() - store2inv2.sum() + initial_SOC * fixed_coefficient -
                                (SOC.iloc[-1] - store2inv1.iloc[-1] - store2inv2.iloc[-1]))

    balance = (balance_pv + balance_battery + balance_charge_discharge).multiply(compensation_price)

    OPEX_sv = [np.append([i + j + k], (i + j + k) * np.power((1 - degradation) * (1 + IPC_electricity), range(
        1, years))) for i, j, k in zip(load_sv, grid_sv, balance)]

    CashFlow = [i + j for i, j in zip(OPEX_maintenance, OPEX_sv)]

    cash_flow = [np.append([-i], j) for i, j in zip(CAPEX, CashFlow)]

    npv = [np.npv(rate, i) for i in cash_flow]

    irr = [np.irr(i) * 100 for i in cash_flow]

    payback_period = [discounted_payback_period(rate, i) for i in cash_flow]

    percent_self_consumed = inv2load.sum() / users_pv.sum().sum()

    percent_sold_to_grid = inv2grid.sum() / users_pv.sum().sum()

    battery_losses = (store2inv1.sum() + store2inv2.sum()) * (1 - n_bat) / users_pv.sum().sum()

    inverter_losses = (pv2inv1.sum() + pv2inv2.sum() +
                       (inv2grid.sum()/n_inv) + (store2inv1.sum() + store2inv2.sum()) * n_bat) * (
                              1 - n_inv) / users_pv.sum().sum()

    percent_losses = battery_losses + inverter_losses
    
    percent_demand = inv2load.sum() / demand.sum()

    percentile_25 = SOC.quantile(0.25)

    percentile_50 = SOC.quantile(0.5)

    percentile_75 = SOC.quantile(0.75)

    result = round(pd.DataFrame({
        'CAPEX [€]': CAPEX,
        'grid cost [€/year]': grid2load_cost,
        'savings [€/year]': load_sv,
        'income [€/year]': grid_sv,
        'balance [€/year]': balance,
        'OPEX savings [€/year]': [i[0] for i in OPEX_sv],
        'OPEX maintenance [€/year]': [i[0] for i in OPEX_maintenance],
        'cash flow [€/year]': [i[0] for i in CashFlow],
        'npv [€]': npv,
        'irr [%]': irr,
        'payback period [year]': payback_period,
        'covered demand [%]': percent_demand * 100,
        'self consumed [%]': percent_self_consumed * 100,
        'sold to grid [%]': percent_sold_to_grid * 100,
        'inverter losses[%]': inverter_losses * 100,
        'battery losses [%]': battery_losses * 100,
        'losses [%]': percent_losses * 100,
        'percentile 25 use of battery [kWh]': percentile_25,
        'percentile 50 use of battery [kWh]': percentile_50,
        'percentile 75 use of battery [kWh]': percentile_75}), 3)

    total_cash_flow = [sum(i) for i in zip(*cash_flow)]

    result.loc['TOTAL', :] = round(result.sum(), 3)
    result.loc['TOTAL', 'covered demand [%]'] = (inv2load.sum().sum() / demand.sum().sum()) * 100
    result.loc['TOTAL', 'npv [€]'] = np.npv(rate, total_cash_flow)
    result.loc['TOTAL', 'irr [%]'] = np.irr(total_cash_flow) * 100
    result.loc['TOTAL', 'payback period [year]'] = discounted_payback_period(rate, total_cash_flow)
    result.loc['TOTAL', 'percentile 25 use of battery [kWh]'] = SOC.sum(axis=1).quantile(0.25)
    result.loc['TOTAL', 'percentile 50 use of battery [kWh]'] = SOC.sum(axis=1).quantile(0.5)
    result.loc['TOTAL', 'percentile 75 use of battery [kWh]'] = SOC.sum(axis=1).quantile(0.75)

   
    return result


def simplify_compensation_method_dynamic_without_battery(community, economic_parameters, demand, users_pv, grid2load,
                                                         inv2load, inv2grid, pv2inv1, pv2inv2, sold2members_pv):
    kWp = community.PV_field.kWp
    kWp_cost = community.PV_field.kWp_cost
    pv_m_cost = community.PV_field.pv_maintenance_cost
    n_inv = community.PV_field.efficiency
    degradation = community.PV_field.yearly_module_degradation

    electricity_price = community.electricity_price
    compensation_price = community.compensation_price
    fixed_coefficient = community.fixed_coefficient
    surplus_price = community.surplus_price

    IPC_electricity = economic_parameters.IPC_electricity
    inflation = economic_parameters.inflation
    years = economic_parameters.years
    rate = economic_parameters.rate

    CAPEX = (kWp * kWp_cost) * fixed_coefficient

    OPEX_maintenance = [np.append([- (pv_m_cost * kWp) * j], -(pv_m_cost * kWp) * j * np.power((1 + inflation),
                                                                                               range(1, years)))
                        for i, j in enumerate(fixed_coefficient)]

    monthy_index = grid2load.index.month

    monthly_grid2load_cost = grid2load.multiply(electricity_price).groupby(monthy_index).sum()

    grid2load_cost = monthly_grid2load_cost.sum()

    load_sv = inv2load.multiply(electricity_price).sum()

    monthly_grid_sv = [np.minimum((inv2grid[j].multiply(surplus_price[i]).groupby(monthy_index)).sum(),
                                  monthly_grid2load_cost[j])
                       if isinstance(surplus_price[i], float)
                       else np.minimum(surplus_price[i].iloc[:, 0].multiply(inv2grid[j],
                                                                            axis=0).groupby(monthy_index).sum(),
                                       monthly_grid2load_cost[j])
                       for i, j in enumerate(fixed_coefficient.index)]

    grid_sv = pd.Series([i.sum() for i in monthly_grid_sv], index=fixed_coefficient.index)

    max_unpaid_surplus = [(inv2grid[j].multiply(surplus_price[i]).groupby(monthy_index).sum())
                                if isinstance(surplus_price[i], float)
                                else (surplus_price[i].iloc[:, 0].multiply(inv2grid[j],
                                                                           axis=0).groupby(monthy_index).sum())
                                for i, j in enumerate(fixed_coefficient.index)]

    unpaid_surplus = pd.Series([i.sum() for i in max_unpaid_surplus], index=fixed_coefficient.index) - grid_sv

    balance = (sold2members_pv.sum() - pv2inv2.sum()).multiply(compensation_price)

    OPEX_sv = [np.append([i + j + k], (i + j + k) * np.power((1 - degradation) * (1 + IPC_electricity), range(
        1, years))) for i, j, k in zip(load_sv, grid_sv, balance)]

    OPEX = [i + j for i, j in zip(OPEX_maintenance, OPEX_sv)]

    cash_flow = [np.append([-i], j) for i, j in zip(CAPEX, OPEX)]

    npv = [np.npv(rate, i) for i in cash_flow]

    irr = [np.irr(i) * 100 for i in cash_flow]

    payback_period = [discounted_payback_period(rate, i) for i in cash_flow]

    percent_self_consumed = inv2load.sum() / users_pv.sum().sum()

    percent_sold_to_grid = inv2grid.sum() / users_pv.sum().sum()

    inverter_losses = (pv2inv1.sum() + pv2inv2.sum() + (inv2grid.sum()/n_inv)) * (1 - n_inv) / users_pv.sum().sum()

    percent_demand = inv2load.sum() / demand.sum()

    result = round(pd.DataFrame({
        'CAPEX [€]': CAPEX,
        'grid cost [€/year]': grid2load_cost,
        'savings [€/year]': load_sv,
        'income [€/year]': grid_sv,
        'unpaid surplus [€/year]': unpaid_surplus,
        'balance [€/year]': balance,
        'OPEX savings [€/year]': [i[0] for i in OPEX_sv],
        'OPEX maintenance [€/year]': [i[0] for i in OPEX_maintenance],
        'cash flow [€/year]': [i[0] for i in OPEX],
        'npv [€]': npv,
        'irr [%]': irr,
        'payback period [year]': payback_period,
        'covered demand [%]': percent_demand * 100,
        'self consumed [%]': percent_self_consumed * 100,
        'sold to grid [%]': percent_sold_to_grid * 100,
        'inverter losses[%]': inverter_losses * 100
    }), 3)

    total_cash_flow = [sum(i) for i in zip(*cash_flow)]

    result.loc['TOTAL', :] = round(result.sum(), 3)
    result.loc['TOTAL', 'covered demand [%]'] = (inv2load.sum().sum() / demand.sum().sum())* 100
    result.loc['TOTAL', 'npv [€]'] = np.npv(rate, total_cash_flow)
    result.loc['TOTAL', 'irr [%]'] = np.irr(total_cash_flow) * 100
    result.loc['TOTAL', 'payback period [year]'] = discounted_payback_period(rate, total_cash_flow)
    result.loc['TOTAL', 'self consumed [%]'] = (inv2load.sum().sum() / users_pv.sum().sum()) * 100
    result.loc['TOTAL', 'sold to grid [%]'] = (inv2grid.sum().sum() / users_pv.sum().sum()) * 100
    result.loc['TOTAL', 'inverter losses[%]'] =  (((pv2inv1.sum() + pv2inv2.sum() + (inv2grid.sum()/n_inv))).sum() * (1 - n_inv) / users_pv.sum().sum()) * 100
    result.loc['TOTAL', 'balance [€/year]'] = ((sold2members_pv -  pv2inv2).sum() * compensation_price).sum() 


    return result


def Pool_dynamic_without_battery(community, economic_parameters, demand, users_pv, grid2load, inv2load, inv2grid,
                                 pv2inv1, pv2inv2, sold2members_pv):
    kWp = community.PV_field.kWp
    kWp_cost = community.PV_field.kWp_cost
    pv_m_cost = community.PV_field.pv_maintenance_cost
    n_inv = community.PV_field.efficiency
    degradation = community.PV_field.yearly_module_degradation

    electricity_price = community.electricity_price
    compensation_price = community.compensation_price
    fixed_coefficient = community.fixed_coefficient
    surplus_price = community.surplus_price

    IPC_electricity = economic_parameters.IPC_electricity
    inflation = economic_parameters.inflation
    years = economic_parameters.years
    rate = economic_parameters.rate

    CAPEX = (kWp * kWp_cost) * fixed_coefficient

    OPEX_maintenance = [np.append([- (pv_m_cost * kWp) * j], -(pv_m_cost * kWp) * j * np.power((1 + inflation),
                                                                                               range(1, years)))
                        for i, j in enumerate(fixed_coefficient)]

    monthy_index = grid2load.index.month

    monthly_grid2load_cost = grid2load.multiply(electricity_price).groupby(monthy_index).sum()

    grid2load_cost = monthly_grid2load_cost.sum()

    load_sv = inv2load.multiply(electricity_price).sum()

    grid_sv = pd.DataFrame(inv2grid.values*surplus_price.values, columns=inv2grid.columns, index=inv2grid.index).sum()
    
    balance = (sold2members_pv -  pv2inv2).sum() * compensation_price
        
    OPEX_sv = [np.append([i + j + k], (i + j + k) * np.power((1 - degradation) * (1 + IPC_electricity), range(
        1, years))) for i, j, k in zip(load_sv, grid_sv, balance)]

    CashFlow = [i + j for i, j in zip(OPEX_maintenance, OPEX_sv)]

    cash_flow = [np.append([-i], j) for i, j in zip(CAPEX, CashFlow)]

    npv = [np.npv(rate, i) for i in cash_flow]

    irr = [np.irr(i) * 100 for i in cash_flow]
    
    payback_period = [discounted_payback_period(rate, i) for i in cash_flow]

    percent_self_consumed = inv2load.sum() / users_pv.sum().sum()

    percent_sold_to_grid = inv2grid.sum() / users_pv.sum().sum()

    inverter_losses = (pv2inv1.sum() + pv2inv2.sum() + (inv2grid.sum()/n_inv)) * (1 - n_inv) / users_pv.sum().sum()

    percent_demand = inv2load.sum() / demand.sum()

    result = round(pd.DataFrame({
        'CAPEX [€]': CAPEX,
        'grid cost [€/year]': grid2load_cost,
        'savings [€/year]': load_sv,
        'income [€/year]': grid_sv,
        'balance [€/year]': balance,
        'OPEX savings [€/year]': [i[0] for i in OPEX_sv],
        'OPEX maintenance [€/year]': [i[0] for i in OPEX_maintenance],
        'cash flow [€/year]': [i[0] for i in CashFlow],
        'npv [€]': npv,
        'irr [%]': irr,
        'payback period [year]': payback_period,
        'covered demand [%]': percent_demand * 100,
        'self consumed [%]': percent_self_consumed * 100,
        'sold to grid [%]': percent_sold_to_grid * 100,
        'inverter losses[%]': inverter_losses * 100
    }), 3)

    total_cash_flow = [sum(i) for i in zip(*cash_flow)]

    result.loc['TOTAL', :] = round(result.sum(), 3)
    result.loc['TOTAL', 'covered demand [%]'] = (inv2load.sum().sum() / demand.sum().sum())* 100
    result.loc['TOTAL', 'npv [€]'] = np.npv(rate, total_cash_flow)
    result.loc['TOTAL', 'irr [%]'] = np.irr(total_cash_flow) * 100
    result.loc['TOTAL', 'payback period [year]'] = discounted_payback_period(rate, total_cash_flow)
    result.loc['TOTAL', 'self consumed [%]'] = (inv2load.sum().sum() / users_pv.sum().sum())* 100
    result.loc['TOTAL', 'sold to grid [%]'] = (inv2grid.sum().sum() / users_pv.sum().sum())* 100
    result.loc['TOTAL', 'inverter losses[%]'] = (((pv2inv1.sum() + pv2inv2.sum() + (inv2grid.sum()/n_inv)) * (1 - n_inv) / users_pv.sum().sum()).sum())* 100
    result.loc['TOTAL', 'balance [€/year]'] = ((sold2members_pv -  pv2inv2).sum() * compensation_price).sum()

    return result


def simplify_compensation_method_fixed_with_battery(community, economic_parameters, demand, users_pv, grid2load,
                                                    inv2load, inv2grid, pv2inv, store2inv, SOC):
    kWp = community.PV_field.kWp
    kWp_cost = community.PV_field.kWp_cost
    pv_m_cost = community.PV_field.pv_maintenance_cost
    n_inv = community.PV_field.efficiency
    degradation = community.PV_field.yearly_module_degradation

    bat_e = community.battery.capacity
    bat_e_cost = community.battery.bat_capacity_cost
    bat_p = community.battery.charge_power
    bat_p_cost = community.battery.bat_power_cost
    bat_m_cost = community.battery.bat_maintenance_cost
    n_bat = community.battery.efficiency
    DOD = community.battery.DOD
    initial_SOC = community.battery.initial_SOC

    electricity_price = community.electricity_price
    fixed_coefficient = community.fixed_coefficient
    surplus_price = community.surplus_price

    IPC_electricity = economic_parameters.IPC_electricity
    inflation = economic_parameters.inflation
    years = economic_parameters.years
    rate = economic_parameters.rate

    CAPEX = (kWp * kWp_cost) * fixed_coefficient + (bat_e * bat_e_cost + bat_p * bat_p_cost)

    OPEX_maintenance = [np.append([- (pv_m_cost * kWp * j + bat_m_cost[i] * bat_p[i])],
                                  - (pv_m_cost * kWp * j + bat_m_cost[i] * bat_p[i]) * np.power((1 + inflation),
                                                                                                range(1, years))) for
                        i, j in enumerate(fixed_coefficient)]

    monthy_index = grid2load.index.month

    monthly_grid2load_cost = grid2load.multiply(electricity_price).groupby(monthy_index).sum()
    
    grid2load_cost = monthly_grid2load_cost.sum()

    load_sv = inv2load.multiply(electricity_price).sum()

    monthly_grid_sv = [np.minimum((inv2grid[j].multiply(surplus_price[i]).groupby(monthy_index)).sum(),
                                  monthly_grid2load_cost[j])
                       if isinstance(surplus_price[i], float)
                       else np.minimum(surplus_price[i].iloc[:, 0].multiply(inv2grid[j],
                                                                            axis=0).groupby(monthy_index).sum(),
                                       monthly_grid2load_cost[j])
                       for i, j in enumerate(fixed_coefficient.index)]

    grid_sv = pd.Series([i.sum() for i in monthly_grid_sv], index=fixed_coefficient.index)

    max_unpaid_surplus = [(inv2grid[j].multiply(surplus_price[i]).groupby(monthy_index).sum())
                                if isinstance(surplus_price[i], float)
                                else (surplus_price[i].iloc[:, 0].multiply(inv2grid[j],
                                                                           axis=0).groupby(monthy_index).sum())
                                for i, j in enumerate(fixed_coefficient.index)]

    unpaid_surplus = pd.Series([i.sum() for i in max_unpaid_surplus], index=fixed_coefficient.index) - grid_sv

    OPEX_sv = [np.append([i + j], (i + j) * np.power((1 - degradation) * (1 + IPC_electricity), range(
        1, years))) for i, j in zip(load_sv, grid_sv)]

    CashFlow = [i + j for i, j in zip(OPEX_maintenance, OPEX_sv)]

    cash_flow = [np.append([-i], j) for i, j in zip(CAPEX, CashFlow)]

    npv = [np.npv(rate, i) for i in cash_flow]

    irr = [np.irr(i) * 100 for i in cash_flow]
    
    payback_period = [discounted_payback_period(rate, i) for i in cash_flow]

    battery_losses = (store2inv.sum()- (initial_SOC - DOD)) * (1 - n_bat) / users_pv.sum()

    inverter_losses = (pv2inv.sum() + (inv2grid.sum()/n_inv) + (store2inv.sum()- (initial_SOC - DOD)) * n_bat) * (1 - n_inv) / users_pv.sum()
    
    percent_self_consumed = inv2load.sum() / users_pv.sum()

    percent_sold_to_grid = inv2grid.sum() / users_pv.sum()

    percent_losses = battery_losses + inverter_losses

    percent_demand = inv2load.sum() / demand.sum()

    percentile_25 = SOC.quantile(0.25)

    percentile_50 = SOC.quantile(0.5)

    percentile_75 = SOC.quantile(0.75)
    
    result = round(pd.DataFrame({
        'CAPEX [€]': CAPEX,
        'grid cost [€/year]': grid2load_cost,
        'savings [€/year]': load_sv,
        'income [€/year]': grid_sv,
        'unpaid surplus [€/year]': unpaid_surplus,
        'OPEX savings [€/year]': [i[0] for i in OPEX_sv],
        'OPEX maintenance [€/year]': [i[0] for i in OPEX_maintenance],
        'cash flow [€/year]': [i[0] for i in CashFlow],
        'npv [€]': npv,
        'irr [%]': irr,
        'payback period [year]': payback_period,
        'covered demand [%]': percent_demand * 100,
        'self consumed [%]': percent_self_consumed * 100,
        'sold to grid [%]': percent_sold_to_grid * 100,
        'inverter losses[%]': inverter_losses * 100,
        'battery losses [%]': battery_losses * 100,
        'losses [%]': percent_losses,
        'percentile 25 use of battery [kWh]': percentile_25,
        'percentile 50 use of battery [kWh]': percentile_50,
        'percentile 75 use of battery [kWh]': percentile_75}), 3)
        
    total_cash_flow = [sum(i) for i in zip(*cash_flow)]

    result.loc['TOTAL', :] = round(result.sum(), 3)
    result.loc['TOTAL', 'covered demand [%]'] = (inv2load.sum().sum() / demand.sum().sum())* 100
    result.loc['TOTAL', 'npv [€]'] = np.npv(rate, total_cash_flow)
    result.loc['TOTAL', 'irr [%]'] = np.irr(total_cash_flow) * 100
    result.loc['TOTAL', 'payback period [year]'] = discounted_payback_period(rate, total_cash_flow)
    result.loc['TOTAL', 'self consumed [%]'] = (inv2load.sum().sum() / users_pv.sum().sum())* 100
    result.loc['TOTAL', 'sold to grid [%]'] = (inv2grid.sum().sum() / users_pv.sum().sum())* 100
    result.loc['TOTAL', 'battery losses [%]'] = ((((store2inv.sum()- (initial_SOC - DOD)) * (1 - n_bat)) / users_pv.sum().sum()).sum()) * 100
    result.loc['TOTAL', 'inverter losses[%]'] = (((pv2inv.sum() + (inv2grid.sum()/n_inv) + (store2inv.sum() - (initial_SOC - DOD)) * n_bat) * (1 - n_inv) / users_pv.sum().sum()).sum())* 100
    result.loc['TOTAL', 'losses [%]'] = result.loc['TOTAL', 'inverter losses[%]'] + result.loc['TOTAL', 'battery losses [%]']

    return result


def pool_method_fixed_with_battery(community, economic_parameters, demand, users_pv, grid2load,
                                   inv2load, inv2grid, pv2inv, store2inv, SOC):
    kWp = community.PV_field.kWp
    kWp_cost = community.PV_field.kWp_cost
    pv_m_cost = community.PV_field.pv_maintenance_cost
    n_inv = community.PV_field.efficiency
    degradation = community.PV_field.yearly_module_degradation

    bat_e = community.battery.capacity
    bat_e_cost = community.battery.bat_capacity_cost
    bat_p = community.battery.charge_power
    bat_p_cost = community.battery.bat_power_cost
    bat_m_cost = community.battery.bat_maintenance_cost
    n_bat = community.battery.efficiency

    electricity_price = community.electricity_price
    fixed_coefficient = community.fixed_coefficient
    surplus_price = community.surplus_price

    IPC_electricity = economic_parameters.IPC_electricity
    inflation = economic_parameters.inflation
    years = economic_parameters.years
    rate = economic_parameters.rate

    CAPEX = (kWp * kWp_cost) * fixed_coefficient + (bat_e * bat_e_cost + bat_p * bat_p_cost)

    OPEX_maintenance = [np.append([- (pv_m_cost * kWp * j + bat_m_cost[i] * bat_p[i])],
                                  - (pv_m_cost * kWp * j + bat_m_cost[i] * bat_p[i]) * np.power((1 + inflation),
                                                                                                range(1, years))) for
                        i, j in enumerate(fixed_coefficient)]

    monthy_index = grid2load.index.month

    monthly_grid2load_cost = grid2load.multiply(electricity_price).groupby(monthy_index).sum()

    grid2load_cost = monthly_grid2load_cost.sum()

    load_sv = inv2load.multiply(electricity_price).sum()

    grid_sv = pd.DataFrame(inv2grid.values*surplus_price.values, columns=inv2grid.columns, index=inv2grid.index).sum()

    OPEX_sv = [np.append([i + j], (i + j) * np.power((1 - degradation) * (1 + IPC_electricity), range(
        1, years))) for i, j in zip(load_sv, grid_sv)]

    CashFlow = [i + j for i, j in zip(OPEX_maintenance, OPEX_sv)]

    cash_flow = [np.append([-i], j) for i, j in zip(CAPEX, CashFlow)]

    npv = [np.npv(rate, i) for i in cash_flow]

    irr = [np.irr(i) * 100 for i in cash_flow]

    payback_period = [discounted_payback_period(rate, i) for i in cash_flow]

    percentile_25 = SOC.quantile(0.25)
  
    percentile_50 = SOC.quantile(0.5)

    percentile_75 = SOC.quantile(0.75)

    percent_self_consumed = inv2load.sum() / users_pv.sum()

    percent_sold_to_grid = inv2grid.sum() / users_pv.sum()

    battery_losses = store2inv.sum() * (1 - n_bat) / users_pv.sum()

    inverter_losses = (pv2inv.sum() + (inv2grid.sum()/n_inv) + store2inv.sum() * n_bat) * (1 - n_inv) / users_pv.sum()

    percent_losses = battery_losses + inverter_losses

    percent_demand = inv2load.sum() / demand.sum()

    result = round(pd.DataFrame({
        'CAPEX [€]': CAPEX,
        'grid cost [€/year]': grid2load_cost,
        'savings [€/year]': load_sv,
        'income [€/year]': grid_sv,
        'OPEX savings [€/year]': [i[0] for i in OPEX_sv],
        'OPEX maintenance [€/year]': [i[0] for i in OPEX_maintenance],
        'cash flow [€/year]': [i[0] for i in CashFlow],
        'npv [€]': npv,
        'irr [%]': irr,
        'payback period [year]': payback_period,
        'covered demand [%]': percent_demand * 100,
        'self consumed [%]': percent_self_consumed * 100,
        'sold to grid [%]': percent_sold_to_grid * 100,
        'inverter losses[%]': inverter_losses * 100,
        'battery losses [%]': battery_losses * 100,
        'losses [%]': percent_losses,
        'percentile 25 use of battery [kWh]': percentile_25,
        'percentile 50 use of battery [kWh]': percentile_50,
        'percentile 75 use of battery [kWh]': percentile_75}), 3)

    total_cash_flow = [sum(i) for i in zip(*cash_flow)]

    result.loc['TOTAL', :] = round(result.sum(), 3)
    result.loc['TOTAL', 'covered demand [%]'] = (inv2load.sum().sum() / demand.sum().sum())* 100
    result.loc['TOTAL', 'npv [€]'] = np.npv(rate, total_cash_flow)
    result.loc['TOTAL', 'irr [%]'] = np.irr(total_cash_flow) * 100
    result.loc['TOTAL', 'payback period [year]'] = discounted_payback_period(rate, total_cash_flow)
    result.loc['TOTAL', 'self consumed [%]'] = (inv2load.sum().sum() / users_pv.sum().sum())* 100
    result.loc['TOTAL', 'sold to grid [%]'] = (inv2grid.sum().sum() / users_pv.sum().sum())* 100
    result.loc['TOTAL', 'inverter losses[%]'] = (((pv2inv.sum() + (inv2grid.sum()/n_inv) + store2inv.sum() * n_bat) * (1 - n_inv) / users_pv.sum().sum()).sum())* 100
    result.loc['TOTAL', 'battery losses [%]'] = ((store2inv.sum() * (1 - n_bat) / users_pv.sum().sum()).sum())* 100
    result.loc['TOTAL', 'losses [%]'] = result.loc['TOTAL', 'battery losses [%]'] + result.loc['TOTAL', 'inverter losses[%]']


    return result


def simplify_compensation_method_fixed_without_battery(community, economic_parameters, demand, users_pv, grid2load,
                                                       inv2load, inv2grid, pv2inv):
    kWp = community.PV_field.kWp
    kWp_cost = community.PV_field.kWp_cost
    pv_m_cost = community.PV_field.pv_maintenance_cost
    n_inv = community.PV_field.efficiency
    degradation = community.PV_field.yearly_module_degradation

    electricity_price = community.electricity_price
    fixed_coefficient = community.fixed_coefficient
    surplus_price = community.surplus_price

    IPC_electricity = economic_parameters.IPC_electricity
    inflation = economic_parameters.inflation
    years = economic_parameters.years
    rate = economic_parameters.rate

    CAPEX = (kWp * kWp_cost) * fixed_coefficient

    OPEX_maintenance = [
        np.append([-pv_m_cost * kWp * j], -(pv_m_cost * kWp) * j * np.power((1 + inflation), range(1, years)))
        for i, j in enumerate(fixed_coefficient)]

    monthy_index = grid2load.index.month

    monthly_grid2load_cost = grid2load.multiply(electricity_price).groupby(monthy_index).sum()

    grid2load_cost = monthly_grid2load_cost.sum()

    load_sv = inv2load.multiply(electricity_price).sum()

    monthly_grid_sv = [np.minimum((inv2grid[j].multiply(surplus_price[i]).groupby(monthy_index)).sum(),
                                  monthly_grid2load_cost[j])
                       if isinstance(surplus_price[i], float)
                       else np.minimum(surplus_price[i].iloc[:, 0].multiply(inv2grid[j],
                                                                            axis=0).groupby(monthy_index).sum(),
                                       monthly_grid2load_cost[j])
                       for i, j in enumerate(fixed_coefficient.index)]

    grid_sv = pd.Series([i.sum() for i in monthly_grid_sv], index=fixed_coefficient.index)

    max_unpaid_surplus = [(inv2grid[j].multiply(surplus_price[i]).groupby(monthy_index).sum())
                                if isinstance(surplus_price[i], float)
                                else (surplus_price[i].iloc[:, 0].multiply(inv2grid[j],
                                                                           axis=0).groupby(monthy_index).sum())
                                for i, j in enumerate(fixed_coefficient.index)]

    unpaid_surplus = pd.Series([i.sum() for i in max_unpaid_surplus], index=fixed_coefficient.index) - grid_sv

    OPEX_sv = [np.append([i + j], (i + j) * np.power((1 - degradation) * (1 + IPC_electricity), range(
        1, years))) for i, j in zip(load_sv, grid_sv)]

    CashFlow = [i + j for i, j in zip(OPEX_maintenance, OPEX_sv)]

    cash_flow = [np.append([-i], j) for i, j in zip(CAPEX, CashFlow)]

    npv = [np.npv(rate, i) for i in cash_flow]

    irr = [np.irr(i) * 100 for i in cash_flow]

    payback_period = [discounted_payback_period(rate, i) for i in cash_flow]

    percent_self_consumed = inv2load.sum() / users_pv.sum()

    percent_sold_to_grid = inv2grid.sum() / users_pv.sum()

    inverter_losses = (pv2inv.sum() + (inv2grid.sum()/n_inv)) * (1 - n_inv) / users_pv.sum()

    percent_demand = inv2load.sum() / demand.sum()

    result = round(pd.DataFrame({
        'CAPEX [€]': CAPEX,
        'grid cost [€/year]': grid2load_cost,
        'savings [€/year]': load_sv,
        'income [€/year]': grid_sv,
        'unpaid surplus [€/year]': unpaid_surplus,
        'OPEX savings [€/year]': [i[0] for i in OPEX_sv],
        'OPEX maintenance [€/year]': [i[0] for i in OPEX_maintenance],
        'cash flow [€/year]': [i[0] for i in CashFlow],
        'npv [€]': npv,
        'irr [%]': irr,
        'payback period [year]': payback_period,
        'covered demand [%]': percent_demand * 100,
        'self consumed [%]': percent_self_consumed * 100,
        'sold to grid [%]': percent_sold_to_grid * 100,
        'inverter losses[%]': inverter_losses * 100
    }), 3)

    total_cash_flow = [sum(i) for i in zip(*cash_flow)]

    result.loc['TOTAL', :] = round(result.sum(), 3)
    result.loc['TOTAL', 'covered demand [%]'] = (inv2load.sum().sum() / demand.sum().sum()) * 100
    result.loc['TOTAL', 'npv [€]'] = np.npv(rate, total_cash_flow)
    result.loc['TOTAL', 'irr [%]'] = np.irr(total_cash_flow) * 100
    result.loc['TOTAL', 'payback period [year]'] = discounted_payback_period(rate, total_cash_flow)
    result.loc['TOTAL', 'self consumed [%]'] = inv2load.sum().sum()* 100 / users_pv.sum().sum() 
    result.loc['TOTAL', 'sold to grid [%]'] = inv2grid.sum().sum()* 100 / users_pv.sum().sum()
    result.loc['TOTAL', 'inverter losses[%]'] = ((pv2inv.sum() + (inv2grid.sum()/n_inv))* 100 * (1 - n_inv) / users_pv.sum().sum()).sum()
    
    return result


def Pool_fixed_without_battery(community, economic_parameters, demand, users_pv, grid2load,
                               inv2load, inv2grid, pv2inv):
    kWp = community.PV_field.kWp
    kWp_cost = community.PV_field.kWp_cost
    pv_m_cost = community.PV_field.pv_maintenance_cost
    n_inv = community.PV_field.efficiency
    degradation = community.PV_field.yearly_module_degradation

    electricity_price = community.electricity_price
    fixed_coefficient = community.fixed_coefficient
    surplus_price = community.surplus_price
    
    IPC_electricity = economic_parameters.IPC_electricity
    inflation = economic_parameters.inflation
    years = economic_parameters.years
    rate = economic_parameters.rate

    CAPEX = (kWp * kWp_cost) * fixed_coefficient

    OPEX_maintenance = [
        np.append([-pv_m_cost * kWp * j], -(pv_m_cost * kWp) * j * np.power((1 + inflation), range(1, years)))
        for i, j in enumerate(fixed_coefficient)]
   
    monthy_index = grid2load.index.month
    
    monthly_grid2load_cost = grid2load.multiply(electricity_price).groupby(monthy_index).sum()
    
    grid2load_cost = monthly_grid2load_cost.sum()

    load_sv = inv2load.multiply(electricity_price).sum()
    
    grid_sv = pd.DataFrame(inv2grid.values*surplus_price.values, columns=inv2grid.columns, index=inv2grid.index).sum()

    OPEX_sv_0 = load_sv + grid_sv
    
    OPEX_sv = [np.append([i + j], (i + j) * np.power((1 - degradation) * (1 + IPC_electricity), range(
        1, years))) for i, j in zip(load_sv, grid_sv)]

    CashFlow = [i + j for i, j in zip(OPEX_maintenance, OPEX_sv)]

    cash_flow = [np.append([-i], j) for i, j in zip(CAPEX, CashFlow)]

    npv = [np.npv(rate, i) for i in cash_flow]

    irr = [np.irr(i) * 100 for i in cash_flow]

    payback_period = [discounted_payback_period(rate, i) for i in cash_flow]

    percent_self_consumed = round((inv2load.sum() / users_pv.sum()) + ((pv2inv.sum()/n_inv) * (1 - n_inv) / users_pv.sum()),3)

    percent_sold_to_grid = round(inv2grid.sum() / users_pv.sum() +  ((inv2grid.sum()/n_inv) * (1 - n_inv) / users_pv.sum()),3)

    #inverter_losses = (pv2inv.sum() + (inv2grid.sum()/n_inv)) * (1 - n_inv) / users_pv.sum()
    

    percent_demand = inv2load.sum() / demand.sum()

    result = round(pd.DataFrame({
        'CAPEX [€]': CAPEX,
        'grid cost [€/year]': grid2load_cost,
        'savings [€/year]': load_sv,
        'income [€/year]': grid_sv,
        'OPEX savings [€/year]': [i[0] for i in OPEX_sv],
        'OPEX maintenance [€/year]': [i[0] for i in OPEX_maintenance],
        'cash flow [€/year]': [i[0] for i in CashFlow],
        'npv [€]': npv,
        'irr [%]': irr,
        'payback period [year]': payback_period,
        'covered demand [%]': percent_demand * 100,
        'self consumed [%]': percent_self_consumed * 100,
        'sold to grid [%]': percent_sold_to_grid * 100,
        #'inverter losses[%]': inverter_losses * 100
    }), 3)

    total_cash_flow = [sum(i) for i in zip(*cash_flow)]

    result.loc['TOTAL', :] = round(result.sum(), 3)
    result.loc['TOTAL', 'covered demand [%]'] = (inv2load.sum().sum() / demand.sum().sum())* 100
    result.loc['TOTAL', 'npv [€]'] = np.npv(rate, total_cash_flow)
    result.loc['TOTAL', 'irr [%]'] = np.irr(total_cash_flow) * 100
    result.loc['TOTAL', 'payback period [year]'] = discounted_payback_period(rate, total_cash_flow)
    #result.loc['TOTAL', 'inverter losses[%]'] = (((pv2inv.sum() + (inv2grid.sum()/n_inv)) * (1 - n_inv) / users_pv.sum().sum()).sum())* 100

    return result
