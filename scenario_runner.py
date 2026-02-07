import importlib
import runpy
import shutil
from pathlib import Path

import Integrated_code

# ============================================================
# SCENARIO DEFINITIONS
# ============================================================


SCENARIOS = {
    "baselinelowCO2": {
        "PV_FIELD_RES": 3,
        "BATTERY_RES": 0,
        "BATERIA_CENTRAL": 0,
        "EMBODIED_ENERGY_PV": 500,
        "EMBODIED_ENERGY_BATTERY" : 119,  
    },
    "baselinewithbatlowCO2": {
        "PV_FIELD_RES": 3,
        "BATTERY_RES": 9,
        "BATERIA_CENTRAL": 0,
        "EMBODIED_ENERGY_PV" : 500,
        "EMBODIED_ENERGY_BATTERY" : 119,
    },
    "baselinewithcentralbatlowCO2": {
        "PV_FIELD_RES": 3,
        "BATTERY_RES": 9,
        "BATERIA_CENTRAL": 3,
        "EMBODIED_ENERGY_PV" : 500,
        "EMBODIED_ENERGY_BATTERY" : 119,
    },
    "small_pvlowCO2": {
        "PV_FIELD_RES": 1.5,
        "BATTERY_RES": 0,
        "BATERIA_CENTRAL": 0,
        "EMBODIED_ENERGY_PV" : 500,
        "EMBODIED_ENERGY_BATTERY" : 119,
    },
    "small_pvwithbatlowCO2": {
        "PV_FIELD_RES": 1.5,
        "BATTERY_RES": 4.5,
        "BATERIA_CENTRAL": 0,
        "EMBODIED_ENERGY_PV" : 500,
        "EMBODIED_ENERGY_BATTERY" : 119,
    },
    "small_pvwithcentralbatlowCO2": {
        "PV_FIELD_RES": 1.5,
        "BATTERY_RES": 4.5,
        "BATERIA_CENTRAL": 3,
        "EMBODIED_ENERGY_PV" : 500,
        "EMBODIED_ENERGY_BATTERY" : 119,
    },
    "baselinehighCO2": {
        "PV_FIELD_RES": 3,
        "BATTERY_RES": 0,
        "BATERIA_CENTRAL": 0,
        "EMBODIED_ENERGY_PV" : 2160,
        "EMBODIED_ENERGY_BATTERY" : 200,   
    },
    "baselinewithbathighCO2": {
        "PV_FIELD_RES": 3,
        "BATTERY_RES": 9,
        "BATERIA_CENTRAL": 0,
        "EMBODIED_ENERGY_PV" : 2160,
        "EMBODIED_ENERGY_BATTERY" : 200, 
    },
    "baselinewithcentralbathighCO2": {
        "PV_FIELD_RES": 3,
        "BATTERY_RES": 9,
        "BATERIA_CENTRAL": 3,
        "EMBODIED_ENERGY_PV" : 2160,
        "EMBODIED_ENERGY_BATTERY" : 200, 
    },
    "small_pvhighCO2": {
        "PV_FIELD_RES": 1.5,
        "BATTERY_RES": 0,
        "BATERIA_CENTRAL": 0,
        "EMBODIED_ENERGY_PV" : 2160,
        "EMBODIED_ENERGY_BATTERY" : 200, 
    },
    "small_pvwithbathighCO2": {
        "PV_FIELD_RES": 1.5,
        "BATTERY_RES": 4.5,
        "BATERIA_CENTRAL": 0,
        "EMBODIED_ENERGY_PV" : 2160,
        "EMBODIED_ENERGY_BATTERY" : 200, 
    },
    "small_pvwithcentralbathighCO2": {
        "PV_FIELD_RES": 1.5,
        "BATTERY_RES": 4.5,
        "BATERIA_CENTRAL": 3,
        "EMBODIED_ENERGY_PV" : 2160,
        "EMBODIED_ENERGY_BATTERY" : 200, 
    },
}


# ============================================================
# SCENARIO RUNNER
# ============================================================
# ============================================================
# PATHS
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parent
MAIN_PY = PROJECT_ROOT / "main_int.py"
GLOBAL_OUTPUT_DIR = PROJECT_ROOT / "output"


# ============================================================
# SCENARIO RUNNER
# ============================================================

def run_scenario(scenario_name: str, constants: dict):
    print(f"\n=== Running scenario: {scenario_name} ===")

    # --------------------------------------------------------
    # 1) Reload Integrated_code for clean globals
    # --------------------------------------------------------
    importlib.reload(Integrated_code)

    # --------------------------------------------------------
    # 2) Override constants
    # --------------------------------------------------------
    for key, value in constants.items():
        if not hasattr(Integrated_code, key):
            raise AttributeError(
                f"Constant '{key}' not found in Integrated_code.py"
            )
        setattr(Integrated_code, key, value)

    # --------------------------------------------------------
    # 3) Clean global output directory (important!)
    # --------------------------------------------------------
    if GLOBAL_OUTPUT_DIR.exists():
        shutil.rmtree(GLOBAL_OUTPUT_DIR)
    GLOBAL_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # --------------------------------------------------------
    # 4) Run main.py EXACTLY as-is
    # --------------------------------------------------------
    runpy.run_path(str(MAIN_PY), run_name="__main__")

    # --------------------------------------------------------
    # 5) Move outputs to scenario folder
    # --------------------------------------------------------
    scenario_output_dir = PROJECT_ROOT / "scenarios" / scenario_name
    scenario_output_dir.mkdir(parents=True, exist_ok=True)

    shutil.move(
        str(GLOBAL_OUTPUT_DIR),
        str(scenario_output_dir / "output"),
    )

    print(f"=== Finished scenario: {scenario_name} ===")


# ============================================================
# ENTRY POINT
# ============================================================

if __name__ == "__main__":
    for scenario_name, constants in SCENARIOS.items():
        run_scenario(scenario_name, constants)