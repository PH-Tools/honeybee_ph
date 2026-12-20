# -*- coding: utf-8 -*-
# -*- Python Version: 2.7 -*-

"""Phius Source Energy Factor Library"""

# -- Phius+ 2018 (USA): ELECTRICITY_MIX 2.8 per Phius 2021 Standard Setting Documentation v1.1, section 4.3.2.2;
# -- other fuels per Phius CORE and Phius ZERO Final Modeling Protocol v1.1 (p. 2, Standard USA table).
factors_2018 = {
    "OIL": {"value": 1.1, "unit": "kWh/kWh"},
    "NATURAL_GAS": {"value": 1.1, "unit": "kWh/kWh"},
    "LPG": {"value": 1.1, "unit": "kWh/kWh"},
    "HARD_COAL": {"value": 1.1, "unit": "kWh/kWh"},
    "WOOD": {"value": 0.2, "unit": "kWh/kWh"},
    "ELECTRICITY_MIX": {"value": 2.8, "unit": "kWh/kWh"},
    "ELECTRICITY_PV": {"value": 0.7, "unit": "kWh/kWh"},
    "HARD_COAL_CGS_70_CHP": {"value": 0.8, "unit": "kWh/kWh"},
    "HARD_COAL_CGS_35_CHP": {"value": 1.1, "unit": "kWh/kWh"},
    "HARD_COAL_CGS_0_CHP": {"value": 1.5, "unit": "kWh/kWh"},
    "GAS_CGS_70_CHP": {"value": 0.7, "unit": "kWh/kWh"},
    "GAS_CGS_35_CHP": {"value": 1.1, "unit": "kWh/kWh"},
    "GAS_CGS_0_CHP": {"value": 1.5, "unit": "kWh/kWh"},
    "OIL_CGS_70_CHP": {"value": 0.8, "unit": "kWh/kWh"},
    "OIL_CGS_35_CHP": {"value": 1.1, "unit": "kWh/kWh"},
    "OIL_CGS_0_CHP": {"value": 1.5, "unit": "kWh/kWh"},
}

# -- Phius 2021 (USA): ELECTRICITY_MIX 1.832 per Phius Certification Guidebook v3.2, section 6.2.3;
# -- other fuels per Phius CORE and Phius ZERO Final Modeling Protocol v1.1 (p. 3).
factors_2021 = {
    "OIL": {"value": 1.1, "unit": "kWh/kWh"},
    "NATURAL_GAS": {"value": 1.1, "unit": "kWh/kWh"},
    "LPG": {"value": 1.1, "unit": "kWh/kWh"},
    "HARD_COAL": {"value": 1.1, "unit": "kWh/kWh"},
    "WOOD": {"value": 0.2, "unit": "kWh/kWh"},
    "ELECTRICITY_MIX": {"value": 1.832, "unit": "kWh/kWh"},
    "ELECTRICITY_PV": {"value": 0.7, "unit": "kWh/kWh"},
    "HARD_COAL_CGS_70_CHP": {"value": 0.8, "unit": "kWh/kWh"},
    "HARD_COAL_CGS_35_CHP": {"value": 1.1, "unit": "kWh/kWh"},
    "HARD_COAL_CGS_0_CHP": {"value": 1.5, "unit": "kWh/kWh"},
    "GAS_CGS_70_CHP": {"value": 0.7, "unit": "kWh/kWh"},
    "GAS_CGS_35_CHP": {"value": 1.1, "unit": "kWh/kWh"},
    "GAS_CGS_0_CHP": {"value": 1.5, "unit": "kWh/kWh"},
    "OIL_CGS_70_CHP": {"value": 0.8, "unit": "kWh/kWh"},
    "OIL_CGS_35_CHP": {"value": 1.1, "unit": "kWh/kWh"},
    "OIL_CGS_0_CHP": {"value": 1.5, "unit": "kWh/kWh"},
}

# -- Phius 2024 (USA): ELECTRICITY_MIX 2.014 per Phius 2024 Certification Guidebook v25.1.0 / v26.1.2, section 1.4.4.2;
# -- other fuels per Phius CORE and ZERO 2024 Final Modeling Protocol v24.1.1 (p. 3).
factors_2024 = {
    "OIL": {"value": 1.1, "unit": "kWh/kWh"},
    "NATURAL_GAS": {"value": 1.1, "unit": "kWh/kWh"},
    "LPG": {"value": 1.1, "unit": "kWh/kWh"},
    "HARD_COAL": {"value": 1.1, "unit": "kWh/kWh"},
    "WOOD": {"value": 0.2, "unit": "kWh/kWh"},
    "ELECTRICITY_MIX": {"value": 2.014, "unit": "kWh/kWh"},
    "ELECTRICITY_PV": {"value": 0.7, "unit": "kWh/kWh"},
    "HARD_COAL_CGS_70_CHP": {"value": 0.8, "unit": "kWh/kWh"},
    "HARD_COAL_CGS_35_CHP": {"value": 1.1, "unit": "kWh/kWh"},
    "HARD_COAL_CGS_0_CHP": {"value": 1.5, "unit": "kWh/kWh"},
    "GAS_CGS_70_CHP": {"value": 0.7, "unit": "kWh/kWh"},
    "GAS_CGS_35_CHP": {"value": 1.1, "unit": "kWh/kWh"},
    "GAS_CGS_0_CHP": {"value": 1.5, "unit": "kWh/kWh"},
    "OIL_CGS_70_CHP": {"value": 0.8, "unit": "kWh/kWh"},
    "OIL_CGS_35_CHP": {"value": 1.1, "unit": "kWh/kWh"},
    "OIL_CGS_0_CHP": {"value": 1.5, "unit": "kWh/kWh"},
}
