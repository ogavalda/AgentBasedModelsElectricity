from pvgistools.pvgistools import pvgis
from pvgistools.pvgistools import tmy


def main():
    pvgis(48.948862, 2.541134, peakpower=1, angle=45, aspect=0).to_csv(
        r'C:\Users\maria\Documents\TFG MECÁNICA\pvgis.csv', sep=',')
    tmy(48.948862, 2.541134).to_csv(r'C:\Users\maria\Documents\TFG MECÁNICA\tmy.csv', sep=',')


if __name__ == "__main__":
    main()
