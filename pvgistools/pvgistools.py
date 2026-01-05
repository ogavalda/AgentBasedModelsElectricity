import io
import logging

import pandas as pd
import requests

#logging.basicConfig(format='%(asctime)s-PVGISTools-%(levelname)s-%(message)s', level=logging.DEBUG)


def pvgis(lat, lon, peakpower, angle, aspect, loss=5, startyear=2014, pvtechchoice="crystSi", mountingplace="building", trackingtype=0, optimalinclination=0):
    """
    This interface produces the same output as the hourly solar radiation and PV power time series in the PVGIS(c) web interface.
    Source: 'https://ec.europa.eu/jrc/en/PVGIS/tools/hourly-radiation'

    PARAMETERS
    lat: Latitude, in decimal degrees, south is negative (º).
    lon: Longitude, in decimal degrees, west is negative (º).
    raddatabase: Name of the radiation database. Choices are: "PVGIS-CMSAF" for Europe and Africa, "PVGIS-SARAH" for Europe, Africa and Asia or "PVGIS-NSRDB" for the Americas between 60°N and 20°S.
    startyear: Starting year of the output of hourly values (Available from 2007 to 2015).
    pvcalculation: If "0" outputs only solar radiation calculations, if "1" outputs the estimation of hourly PV production as well.
    peakpower: Nominal power of the PV system, in kW.
    pvtechchoice: PV technology. Choices are: "crystSi", "CIS", "CdTe" and "Unknown".
    mountingplace: Type of mounting of the PV modules. Choices are: "free" for free-standing and "building" for building-integrated.
    loss: Sum of system losses (%).
    trackingtype: Type of suntracking used, 0=fixed, 1=single horizontal axis aligned north-south, 2=two-axis tracking, 3=vertical axis tracking, 4=single horizontal axis aligned east-west, 5=single inclined axis aligned north-south.
    angle: Inclination angle from horizontal plane. Not relevant for 2-axis tracking.
    aspect: Orientation (azimuth) angle of the (fixed) plane, 0=south, 90=west, -90=east. Not relevant for tracking planes.
    optimalinclination: Calculate the optimum inclination angle. Value of 1 for "yes". All other values (or no value) mean "no". Not relevant for 2-axis tracking.
    optimalangles: Calculate the optimum inclination AND orientation angles. Value of 1 for "yes". All other values (or no value) mean "no". Not relevant for tracking planes.

    OUTPUTS
    Returns a pandas dataframe with the outputs listed below.
    Time: Date&Time (UTC)
    P: PV system power (W)
    G(i): Global in-plane irradiance (W/m2)
    Gb(i): Direct in-plane irradiance(W/m2)
    Gd(i): Diffuse in-plane irradiance(W/m2)
    Gr(i): Reflected in-plane irradiance(W/m2)
    H_sun: Sun height (º)
    T2m: Air temperature(ºC)
    WS10m: Wind speed at 10m (m/s)
    Int: 1 means solar radiation values are reconstructed
    """

    url = "https://re.jrc.ec.europa.eu/api/seriescalc?lat="+str(lat)+"&lon="+str(lon)+"&startyear="+str(startyear)+"&endyear="+str(startyear)+"&pvcalculation=1&peakpower="+str(peakpower)+"&pvtechchoice=crystSi&mountingplace="+str(mountingplace)+"&loss="+str(loss)+"&trackingtype="+str(trackingtype)+"&angle="+str(angle)+"&aspect="+str(aspect)+"&optimalinclination="+str(optimalinclination)+"&components=1&outputformat=csv"
    
    logging.debug(url)

    try:
        req = requests.get(url=url)
        if req.status_code == 200:
            logging.info('Data request successful.')
            data = pd.read_csv(io.StringIO(req.content.decode('ASCII')), skiprows=10, skipfooter=12, engine='python')
            data.time = pd.to_datetime(data.time, format='%Y%m%d:%H%M')
            data['time'] = list(range(0, 8760))
            data.set_index('time', inplace=True)
        else:
            logging.warning('Data request failed under status code', response.status_code)
    except:
        logging.error('An exception occured')
    return data

def tmy(lat, lon):
    """
    This interface produces the same output as the Typical Meteorological Year (TMY) calculation in the PVGIS(c) web interface.
    Source: 'https://ec.europa.eu/jrc/en/PVGIS/tools/tmy'

    PARAMETERS
    lat: Latitude, in decimal degrees, south is negative.
    lon: Longitude, in decimal degrees, west is negative.

    OUTPUTS
    Returns a pandas dataframe with the outputs listed below.
    Time: Date&Time (UTC)
    T2m: Dry bulb (air) temperature (ºC)
    RH: Relative Humidity (%)
    G(h): Global horizontal irradiance (W/m2)
    Gb(n): Direct (beam) irradiance (W/m2)
    Gd(h): Diffuse horizontal irradiance (W/m2)
    IR(h): Infrared radiation downwards (W/m2)
    WS10m: Windspeed (m/s)
    WD10m: Wind direction (º)
    SP: Surface (air) pressure (Pa)

    """
    url = "https://re.jrc.ec.europa.eu/api/tmy?lat="+str(lat)+"&lon="+str(lon)

    logging.debug(url)

    try:
        req = requests.get(url=url)
        if req.status_code == 200:
            logging.info('Data request successful.')
            data = pd.read_csv(io.StringIO(req.content.decode('ASCII')),skiprows=17,skipfooter=11, engine='python', names=['time','T2m','RH','G(h)','Gb(n)','Gd(h)','IR(h)','WS10m','WD10m','SP'])
            data['time'] = list(range(0,8760))
            data.set_index('time', inplace=True)
        else:
            logging.warning('Data request failed under status code', response.status_code)
    except:
        logging.error('An exception occured')

    return data