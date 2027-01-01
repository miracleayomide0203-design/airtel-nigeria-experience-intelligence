"""Shared constants for the Airtel Nigeria Experience & Value Intelligence project. Public figures are real; LGA, site and customer detail is modelled."""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW, PROC, DB, MODELS, DOCS, REPORTS = (ROOT / p for p in ["data/raw", "data/processed", "database", "models", "docs", "reports"])
SEED = 27
MONTHS = pd.period_range("2024-01", "2026-12", freq="M")
DAYS = pd.date_range("2024-01-01", "2026-12-31", freq="D")
AUTHOR = "Olumuyiwa Ayomide Olorunfemi"
OPERATOR = "Airtel Nigeria"
PRODUCT = "AirtelNigeriaExperience"

# Airtel Nigeria customers (millions, Airtel Africa filings): Dec-24 52.1, Mar-25 53.3, Sep-25 53.6, Dec-25 56.2, Mar-26 58.3, Sep-26 61.7.
# Jan-Sep 2024 and Dec 2026 are modelled (NIN-SIM barring dip in 2024; run-rate growth after Sep 2026).
SUBS_ANCHORS = {"2024-01": 51.6, "2024-04": 49.9, "2024-09": 51.3, "2024-12": 52.1, "2025-03": 53.3, "2025-09": 53.6, "2025-12": 56.2,
                "2026-03": 58.3, "2026-09": 61.7, "2026-12": 63.3}
REAL_SUBS_MONTHS = {"2024-12", "2025-03", "2025-09", "2025-12", "2026-03", "2026-09"}
# NCC active lines for Airtel (millions); months not listed are interpolated
NCC_LINES = {"2024-01": 63.0, "2024-03": 63.40, "2024-04": 62.93, "2025-04": 58.59, "2025-12": 60.89, "2026-03": 63.60, "2026-06": 66.12,
             "2026-07": 66.76, "2026-08": 67.42, "2026-09": 68.04, "2026-10": 68.88, "2026-12": 69.9}
REAL_NCC_MONTHS = {"2024-03", "2024-04", "2025-04", "2025-12", "2026-03", "2026-06", "2026-07", "2026-08", "2026-09", "2026-10"}
FX_ANCHORS = {"2024-01": 1050, "2024-02": 1550, "2024-04": 1300, "2024-06": 1480, "2024-09": 1630, "2024-11": 1690, "2024-12": 1535, "2025-04": 1600,
              "2025-09": 1500, "2025-12": 1450, "2026-01": 1446, "2026-03": 1399, "2026-05": 1375, "2026-06": 1366, "2026-07": 1380, "2026-08": 1365,
              "2026-09": 1329, "2026-10": 1350, "2026-11": 1385, "2026-12": 1397}
N_SITES = 17000
N_5G_SITES_DEC26 = 1500
# ARPU (NGN / month) = Airtel-reported US$ ARPU x period FX where reported; between anchors interpolated. Revenue itself is calibrated to reported quarters.
ARPU_ANCHORS = {"2024-01": 2350, "2024-06": 2550, "2024-11": 2766, "2025-02": 2888, "2025-03": 3150, "2025-08": 3519, "2025-11": 3786, "2026-02": 3976, "2026-08": 3822, "2026-12": 3900}
# Diesel NGN/litre: NBS Automotive Gas Oil price watch where published, market tracker otherwise (same series as TowerSight).
DIESEL_ANCHORS = {"2024-01": 1150, "2024-02": 1257, "2024-05": 1404, "2024-06": 1463, "2024-07": 1379, "2024-11": 1447, "2025-01": 1502,
                  "2025-02": 1501, "2025-04": 1722, "2025-05": 1758, "2025-06": 1814, "2025-07": 1789, "2025-09": 1278, "2025-10": 1399,
                  "2025-11": 1410, "2025-12": 1402, "2026-01": 1362, "2026-02": 1420, "2026-03": 1648, "2026-04": 2475, "2026-05": 3277,
                  "2026-06": 1590, "2026-07": 1500, "2026-08": 1660, "2026-09": 1800, "2026-10": 1820, "2026-11": 1840, "2026-12": 1850}

COMP_START = pd.Timestamp("2025-11-01")  # NCC framework covers qualifying failures from Nov 2025, enforced from Apr 2026
CSSR_MIN, DCR_MAX, BREACH_DAYS = 98.0, 1.0, 3  # >48 hours = three or more consecutive daily breaches
QOS_FINE, QOS_FINE_DAY = 5.0e6, 0.5e6
CARE_COST_PER_COMPLAINT = 1800.0
FIVE_G_STATES = ["Lagos", "FCT", "Rivers", "Kano", "Oyo"]

LGAS = {
    "Abia": ["Aba North", "Aba South", "Umuahia North", "Umuahia South", "Ohafia"],
    "Adamawa": ["Yola North", "Yola South", "Mubi North", "Numan"],
    "Akwa Ibom": ["Uyo", "Eket", "Ikot Ekpene", "Oron"],
    "Anambra": ["Awka South", "Onitsha North", "Onitsha South", "Nnewi North", "Idemili North"],
    "Bauchi": ["Bauchi", "Katagum", "Misau"],
    "Bayelsa": ["Yenagoa", "Ogbia", "Brass"],
    "Benue": ["Makurdi", "Gboko", "Otukpo"],
    "Borno": ["Maiduguri", "Jere", "Biu", "Konduga"],
    "Cross River": ["Calabar Municipal", "Calabar South", "Ikom", "Ogoja"],
    "Delta": ["Warri South", "Uvwie", "Oshimili South", "Ughelli North", "Sapele"],
    "Ebonyi": ["Abakaliki", "Afikpo North", "Ebonyi"],
    "Edo": ["Oredo", "Egor", "Ikpoba-Okha", "Esan West"],
    "Ekiti": ["Ado-Ekiti", "Ikere", "Ijero"],
    "Enugu": ["Enugu North", "Enugu South", "Enugu East", "Nsukka"],
    "FCT": ["Municipal Area Council", "Bwari", "Gwagwalada", "Kuje"],
    "Gombe": ["Gombe", "Akko", "Billiri"],
    "Imo": ["Owerri Municipal", "Owerri North", "Owerri West", "Orlu", "Okigwe"],
    "Jigawa": ["Dutse", "Hadejia", "Kazaure"],
    "Kaduna": ["Kaduna North", "Kaduna South", "Chikun", "Zaria", "Igabi"],
    "Kano": ["Kano Municipal", "Fagge", "Nassarawa", "Tarauni", "Ungogo", "Kumbotso", "Gwale"],
    "Katsina": ["Katsina", "Daura", "Funtua"],
    "Kebbi": ["Birnin Kebbi", "Argungu", "Yauri"],
    "Kogi": ["Lokoja", "Okene", "Idah"],
    "Kwara": ["Ilorin West", "Ilorin East", "Ilorin South", "Offa"],
    "Lagos": ["Agege", "Ajeromi-Ifelodun", "Alimosho", "Amuwo-Odofin", "Apapa", "Badagry", "Epe", "Eti-Osa", "Ibeju-Lekki", "Ifako-Ijaiye",
              "Ikeja", "Ikorodu", "Kosofe", "Lagos Island", "Lagos Mainland", "Mushin", "Ojo", "Oshodi-Isolo", "Shomolu", "Surulere"],
    "Nasarawa": ["Lafia", "Keffi", "Karu"],
    "Niger": ["Chanchaga", "Bida", "Suleja"],
    "Ogun": ["Abeokuta South", "Abeokuta North", "Ado-Odo/Ota", "Ijebu Ode", "Sagamu"],
    "Ondo": ["Akure South", "Akure North", "Ondo West", "Owo"],
    "Osun": ["Osogbo", "Olorunda", "Ife Central", "Ilesa East"],
    "Oyo": ["Ibadan North", "Ibadan South-West", "Ibadan North-East", "Ogbomosho North", "Oyo East", "Egbeda"],
    "Plateau": ["Jos North", "Jos South", "Barkin Ladi"],
    "Rivers": ["Port Harcourt", "Obio/Akpor", "Eleme", "Ikwerre", "Oyigbo", "Bonny"],
    "Sokoto": ["Sokoto North", "Sokoto South", "Wamako"],
    "Taraba": ["Jalingo", "Wukari", "Takum"],
    "Yobe": ["Damaturu", "Potiskum", "Nguru"],
    "Zamfara": ["Gusau", "Kaura Namoda", "Talata Mafara"],
}
# Relative subscriber weight by state (synthetic, population and urbanisation shaped)
STATE_W = {"Lagos": 12.0, "Kano": 7.0, "Oyo": 5.4, "Ogun": 4.8, "FCT": 5.2, "Rivers": 5.2, "Kaduna": 4.4, "Delta": 3.6, "Anambra": 3.6,
           "Edo": 3.0, "Enugu": 2.8, "Imo": 2.8, "Akwa Ibom": 2.6, "Abia": 2.4, "Katsina": 2.6, "Plateau": 2.0, "Kwara": 2.0, "Osun": 2.2,
           "Ondo": 2.2, "Niger": 2.0, "Benue": 2.2, "Bauchi": 2.0, "Borno": 1.6, "Sokoto": 1.6, "Kogi": 1.8, "Cross River": 1.8,
           "Nasarawa": 1.6, "Adamawa": 1.6, "Jigawa": 1.6, "Kebbi": 1.3, "Zamfara": 1.2, "Gombe": 1.2, "Yobe": 0.9, "Taraba": 1.1,
           "Ekiti": 1.4, "Ebonyi": 1.4, "Bayelsa": 1.2}
METRO = {"Aba North", "Aba South", "Uyo", "Onitsha North", "Onitsha South", "Awka South", "Maiduguri", "Calabar Municipal", "Warri South",
         "Uvwie", "Oredo", "Egor", "Enugu North", "Enugu South", "Municipal Area Council", "Bwari", "Owerri Municipal", "Kaduna North",
         "Kaduna South", "Kano Municipal", "Fagge", "Nassarawa", "Tarauni", "Ilorin West", "Port Harcourt", "Obio/Akpor", "Ibadan North",
         "Ibadan South-West", "Ibadan North-East", "Jos North", "Abeokuta South", "Ado-Odo/Ota", "Akure South", "Osogbo", "Sokoto North",
         "Agege", "Ajeromi-Ifelodun", "Alimosho", "Amuwo-Odofin", "Apapa", "Eti-Osa", "Ifako-Ijaiye", "Ikeja", "Ikorodu", "Kosofe",
         "Lagos Island", "Lagos Mainland", "Mushin", "Ojo", "Oshodi-Isolo", "Shomolu", "Surulere", "Chikun", "Karu", "Lafia"}
RIVERINE = {"Bayelsa", "Rivers", "Delta", "Kogi", "Niger", "Benue", "Anambra", "Lagos", "Cross River", "Adamawa", "Jigawa", "Kebbi"}


def interp(anchors, idx=MONTHS):
    s = pd.Series({pd.Period(k, "M"): v for k, v in anchors.items()}).reindex(idx)
    return s.astype(float).interpolate(limit_direction="both")
