from datetime import timedelta
import pandas as pd


def create_index_with_time_change(start, end, first_hours=None, second_hours=None, first_date=None, second_date=None):
    if first_hours is None or second_hours is None or first_date is None or second_date is None:
        index = pd.date_range(start=start, end=str(end) + ' 23:00:00', freq='H')
    else:
        index_1 = pd.date_range(start=start, end=first_date, freq='H')
        index_2 = pd.date_range(start=index_1[-1] + timedelta(hours=1 + first_hours),
                                end=second_date, freq='H')
        index_3 = pd.date_range(start=index_2[-1] + timedelta(hours=1 + second_hours),
                                end=end + ' 23:00:00', freq='H')
        index = index_1.append(index_2).append(index_3)
    return index


def rate_2(index, peak_ini_summer, peak_ini_winter,
           peak_end_summer, peak_end_winter, valley_price_summer, valley_price_winter,
           peak_price_summer, peak_price_winter):
    season = pd.Series(index=index).fillna(0)
    valley_or_peak = pd.Series(index=index).fillna(0)
    electricity_price = pd.Series(index=index).fillna(0)

    season[str(index.year[0]) + '-06-22': str(index.year[0]) + '-12-21'] = 'summer'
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
    season = pd.Series(index=index).fillna(0)
    valley_or_peak = pd.Series(index=index).fillna(0)
    electricity_price = pd.Series(index=index).fillna(0)

    season[str(index.year[0]) + '-06-22': str(index.year[0]) + '-12-21'] = 'summer'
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


def total_production_from_radiation(index, lat, lon, kWp, angle, aspect, Path):
    
    from pvgistools.pvgistools import pvgis

    pv_df = pvgis(lat=lat, lon=lon, peakpower=kWp, angle=angle, aspect=aspect)
    pv_df.to_csv(Path, sep=',')
    pv = pv_df['P'] / 1000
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

    print('Excel exportado')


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

    print('Excel exportado')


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

    print('Excel exportado')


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

    print('Excel exportado')
