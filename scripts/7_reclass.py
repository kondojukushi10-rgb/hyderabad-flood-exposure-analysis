import os
import csv
from qgis.core import (
    QgsRasterLayer,
    QgsProject
)

from qgis.analysis import (
    QgsRasterCalculator,
    QgsRasterCalculatorEntry
)
# =========================================================
# INPUTS
# =========================================================
base = r"E:\Geospatial_Technology\Capstones\Capstone3\Project1_C3\Processed\Model_Input"
out_folder = os.path.join(base, "Reclassified")
os.makedirs(out_folder, exist_ok=True)

# ---------------------------------------------------------
# RECLASS RULE SOURCE
# use_excel = True  -> reads from Excel workbook
# use_excel = False -> reads from individual CSV files
# ---------------------------------------------------------
use_excel = True

excel_path = os.path.join(base, "Risk_Classes.xlsx")

# =========================================================
# INPUT RASTERS
# =========================================================
rasters = {
    "Elevation": os.path.join(base, "Elevation.tif"),
    "Slope": os.path.join(base, "Slope.tif"),
    "DistanceToRiver": os.path.join(base, "DistanceToRiver.tif"),
    "Rainfall": os.path.join(base, "Rainfall.tif"),
    "FlowAccumulation": os.path.join(base, "FlowAccumulation.tif"),
    "LULC": os.path.join(base, "LULC.tif")
}

continuous_names = [
    "Elevation",
    "Slope",
    "DistanceToRiver",
    "Rainfall",
    "FlowAccumulation"
]

# =========================================================
# READ RULES FROM EXCEL
# =========================================================
def read_excel_continuous_rules(workbook_path, sheet_name):
    from openpyxl import load_workbook

    wb = load_workbook(workbook_path, data_only=True)
    ws = wb[sheet_name]

    rules = []
    header = [str(c.value).strip() if c.value is not None else "" for c in ws[1]]

    from_idx = header.index("From") + 1
    to_idx = header.index("To") + 1
    risk_idx = header.index("RiskScore") + 1

    for row in range(2, ws.max_row + 1):
        from_val = ws.cell(row, from_idx).value
        to_val = ws.cell(row, to_idx).value
        risk_val = ws.cell(row, risk_idx).value

        if from_val is None or to_val is None or risk_val is None:
            continue

        rules.append((float(from_val), float(to_val), int(risk_val)))

    return rules

def read_excel_lulc_rules(workbook_path, sheet_name):
    from openpyxl import load_workbook

    wb = load_workbook(workbook_path, data_only=True)
    ws = wb[sheet_name]

    rules = {}
    header = [str(c.value).strip() if c.value is not None else "" for c in ws[1]]

    value_idx = header.index("Value") + 1
    risk_idx = header.index("RiskScore") + 1

    for row in range(2, ws.max_row + 1):
        val = ws.cell(row, value_idx).value
        risk_val = ws.cell(row, risk_idx).value

        if val is None or risk_val is None:
            continue

        rules[int(val)] = int(risk_val)

    return rules



# =========================================================
# VALIDATION
# =========================================================
def validate_continuous_rules(rules, raster_name):
    if not rules:
        raise Exception(f"No rules found for {raster_name}")

    for i, (from_val, to_val, risk) in enumerate(rules):
        if from_val >= to_val:
            raise Exception(f"{raster_name}: invalid range {from_val} to {to_val}")
        if risk not in [1, 2, 3, 4, 5]:
            raise Exception(f"{raster_name}: invalid RiskScore {risk}")

        if i > 0:
            prev_to = rules[i - 1][1]
            if from_val != prev_to:
                print(f"Warning: {raster_name} range gap/overlap near {prev_to} -> {from_val}")

def validate_lulc_rules(rules):
    if not rules:
        raise Exception("No LULC rules found")

    for val, risk in rules.items():
        if risk not in [1, 2, 3, 4, 5]:
            raise Exception(f"LULC: invalid RiskScore {risk} for value {val}")

# =========================================================
# RASTER HELPERS
# =========================================================
def load_raster(path, name):
    if not os.path.exists(path):
        raise Exception(f"{name} raster file not found: {path}")

    layer = QgsRasterLayer(path, name)
    if not layer.isValid():
        raise Exception(f"{name} raster is invalid: {path}")

    return layer

def build_continuous_expression(ref_name, rules):
    parts = []
    for from_val, to_val, risk in rules:
        parts.append(
            f'(({ref_name}@1 >= {from_val}) AND ({ref_name}@1 < {to_val})) * {risk}'
        )
    return " + ".join(parts)

def build_lulc_expression(ref_name, rules):
    parts = []
    for val, risk in rules.items():
        parts.append(f'(({ref_name}@1 = {val}) * {risk})')
    return " + ".join(parts)

def run_reclass(layer, layer_name, expression, output_path):
    
    entry = QgsRasterCalculatorEntry()
    entry.ref = f"{layer_name}@1"
    entry.raster = layer
    entry.bandNumber = 1

    calc = QgsRasterCalculator(
        expression,
        output_path,
        "GTiff",
        layer.extent(),
        layer.width(),
        layer.height(),
        [entry]
    )

    result = calc.processCalculation()

    if result == 0:
        print(f"{layer_name} reclassified successfully -> {output_path}")
        out_layer = QgsRasterLayer(output_path, f"{layer_name}_Reclass")
        if out_layer.isValid():
            QgsProject.instance().addMapLayer(out_layer)
        else:
            print(f"{layer_name}_Reclass created but could not be loaded.")
    else:
        print(f"{layer_name} reclassification failed with code: {result}")

# =========================================================
# GET RULES
# =========================================================
def get_continuous_rules(name):
    if use_excel:
        return read_excel_continuous_rules(excel_path, name)
    else:
        csv_path = os.path.join(csv_folder, f"{name}.csv")
        return read_csv_continuous_rules(csv_path)

def get_lulc_rules():
    if use_excel:
        return read_excel_lulc_rules(excel_path, "LULC")
    else:
        csv_path = os.path.join(csv_folder, "LULC.csv")
        return read_csv_lulc_rules(csv_path)

# =========================================================
# MAIN
# =========================================================
print("\n====================================")
print("STARTING RECLASSIFICATION FROM RULES")
print("====================================")

if use_excel:
    print(f"Reading rules from Excel: {excel_path}")
else:
    print(f"Reading rules from CSV folder: {csv_folder}")

for name, path in rasters.items():
    print(f"\nProcessing: {name}")

    layer = load_raster(path, name)
    QgsProject.instance().addMapLayer(layer)

    out_path = os.path.join(out_folder, f"{name}_Reclass.tif")

    if name in continuous_names:
        rules = get_continuous_rules(name)
        validate_continuous_rules(rules, name)

        print("Rules:", rules)
        expr = build_continuous_expression(name, rules)
        print("Expression:")
        print(expr)

        run_reclass(layer, name, expr, out_path)

    elif name == "LULC":
        rules = get_lulc_rules()
        validate_lulc_rules(rules)

        print("LULC Rules:", rules)
        expr = build_lulc_expression(name, rules)
        print("Expression:")
        print(expr)

        run_reclass(layer, name, expr, out_path)

print("\n====================================")
print("ALL RECLASSIFICATION COMPLETED")
print("====================================")