# -*- coding: utf-8 -*-
# -*- Python Version: 2.7 -*-

"""Phius CO2-Emission Factor Library"""

# -- Phius+ 2018 (USA): per Phius CORE and Phius ZERO Final Modeling Protocol v1.1
# -- (p. 2, Standard USA table; WOOD 14.66 g/kBtu = 50.0 g/kWh).
factors_2018 = {
    "OIL": {"value": 309.9966, "unit": "g/kWh"},
    "NATURAL_GAS": {"value": 250.0171, "unit": "g/kWh"},
    "LPG": {"value": 270.0102, "unit": "g/kWh"},
    "HARD_COAL": {"value": 439.9864, "unit": "g/kWh"},
    "WOOD": {"value": 50.0, "unit": "g/kWh"},
    "ELECTRICITY_MIX": {"value": 680.0068, "unit": "g/kWh"},
    "ELECTRICITY_PV": {"value": 250.0171, "unit": "g/kWh"},
    "HARD_COAL_CGS_70_CHP": {"value": 239.9864, "unit": "g/kWh"},
    "HARD_COAL_CGS_35_CHP": {"value": 319.9932, "unit": "g/kWh"},
    "HARD_COAL_CGS_0_CHP": {"value": 409.9966, "unit": "g/kWh"},
    "GAS_CGS_70_CHP": {"value": -70.0102, "unit": "g/kWh"},
    "GAS_CGS_35_CHP": {"value": 129.9898, "unit": "g/kWh"},
    "GAS_CGS_0_CHP": {"value": 319.9932, "unit": "g/kWh"},
    "OIL_CGS_70_CHP": {"value": 100, "unit": "g/kWh"},
    "OIL_CGS_35_CHP": {"value": 250.0171, "unit": "g/kWh"},
    "OIL_CGS_0_CHP": {"value": 409.9966, "unit": "g/kWh"},
}

# -- Phius 2021 (USA): per Phius CORE and Phius ZERO Final Modeling Protocol v1.1
# -- (p. 3; WOOD 14.66 g/kBtu = 50.0 g/kWh).
factors_2021 = {
    "OIL": {"value": 309.9966, "unit": "g/kWh"},
    "NATURAL_GAS": {"value": 250.0171, "unit": "g/kWh"},
    "LPG": {"value": 270.0102, "unit": "g/kWh"},
    "HARD_COAL": {"value": 439.9864, "unit": "g/kWh"},
    "WOOD": {"value": 50.0, "unit": "g/kWh"},
    "ELECTRICITY_MIX": {"value": 680.0068, "unit": "g/kWh"},
    "ELECTRICITY_PV": {"value": 250.0171, "unit": "g/kWh"},
    "HARD_COAL_CGS_70_CHP": {"value": 239.9864, "unit": "g/kWh"},
    "HARD_COAL_CGS_35_CHP": {"value": 319.9932, "unit": "g/kWh"},
    "HARD_COAL_CGS_0_CHP": {"value": 409.9966, "unit": "g/kWh"},
    "GAS_CGS_70_CHP": {"value": -70.0102, "unit": "g/kWh"},
    "GAS_CGS_35_CHP": {"value": 129.9898, "unit": "g/kWh"},
    "GAS_CGS_0_CHP": {"value": 319.9932, "unit": "g/kWh"},
    "OIL_CGS_70_CHP": {"value": 100, "unit": "g/kWh"},
    "OIL_CGS_35_CHP": {"value": 250.0171, "unit": "g/kWh"},
    "OIL_CGS_0_CHP": {"value": 409.9966, "unit": "g/kWh"},
}

# -- Phius 2024 (USA): per Phius CORE and ZERO 2024 Final Modeling Protocol v24.1.1
# -- (p. 3; WOOD 14.66 g/kBtu = 50.0 g/kWh).
factors_2024 = {
    "OIL": {"value": 309.9966, "unit": "g/kWh"},
    "NATURAL_GAS": {"value": 250.0171, "unit": "g/kWh"},
    "LPG": {"value": 270.0102, "unit": "g/kWh"},
    "HARD_COAL": {"value": 439.9864, "unit": "g/kWh"},
    "WOOD": {"value": 50.0, "unit": "g/kWh"},
    "ELECTRICITY_MIX": {"value": 680.0068, "unit": "g/kWh"},
    "ELECTRICITY_PV": {"value": 250.0171, "unit": "g/kWh"},
    "HARD_COAL_CGS_70_CHP": {"value": 239.9864, "unit": "g/kWh"},
    "HARD_COAL_CGS_35_CHP": {"value": 319.9932, "unit": "g/kWh"},
    "HARD_COAL_CGS_0_CHP": {"value": 409.9966, "unit": "g/kWh"},
    "GAS_CGS_70_CHP": {"value": -70.0102, "unit": "g/kWh"},
    "GAS_CGS_35_CHP": {"value": 129.9898, "unit": "g/kWh"},
    "GAS_CGS_0_CHP": {"value": 319.9932, "unit": "g/kWh"},
    "OIL_CGS_70_CHP": {"value": 100, "unit": "g/kWh"},
    "OIL_CGS_35_CHP": {"value": 250.0171, "unit": "g/kWh"},
    "OIL_CGS_0_CHP": {"value": 409.9966, "unit": "g/kWh"},
}
