import os

from qgis.core import (
    QgsRasterLayer,
    QgsProject
)

from qgis.analysis import (
    QgsRasterCalculator,
    QgsRasterCalculatorEntry
)

# ---------------------------------------------------
# INPUT FOLDER
# ---------------------------------------------------
base = r"D:/HaritaHive/Track_4/Marathon_Day/Processed/Model_Input/Reclassified"

# ---------------------------------------------------
# OUTPUT FOLDER
# ---------------------------------------------------
out_folder = r"D:/HaritaHive/Track_4/Marathon_Day/Processed/Final_Output"
os.makedirs(out_folder, exist_ok=True)

# ---------------------------------------------------
# INPUT RECLASSIFIED RASTERS
# ---------------------------------------------------
rasters = {
    "Rainfall": os.path.join(base, "Rainfall_Reclass.tif"),
    "River_Distance": os.path.join(base, "DistanceToRiver_Reclass.tif"),
    "Elevation": os.path.join(base, "Elevation_Reclass.tif"),
    "Slope": os.path.join(base, "Slope_Reclass.tif"),
    "LULC": os.path.join(base, "LULC_Reclass.tif"),
    "Flow": os.path.join(base, "FlowAccumulation_Reclass.tif")
}

# ---------------------------------------------------
# AHP WEIGHTS
# ---------------------------------------------------
weights = {
    "Rainfall": 0.272418503,
    "River_Distance": 0.271977586,
    "Elevation": 0.175340645,
    "Slope": 0.129003738,
    "LULC": 0.082475582,
    "Flow": 0.064907977
}

# ---------------------------------------------------
# OUTPUT PATH
# ---------------------------------------------------
fei_out = os.path.join(out_folder, "Flood_Susceptibility_Index.tif")

# ---------------------------------------------------
# LOAD RASTERS
# ---------------------------------------------------
loaded_layers = {}
entries = []

print("\n==============================")
print("LOADING RECLASSIFIED RASTERS")
print("==============================")

for name, path in rasters.items():
    layer = QgsRasterLayer(path, name)

    if not layer.isValid():
        raise Exception(f"{name} raster is invalid or missing:\n{path}")

    loaded_layers[name] = layer
    QgsProject.instance().addMapLayer(layer)

    entry = QgsRasterCalculatorEntry()
    entry.ref = f"{name}@1"
    entry.raster = layer
    entry.bandNumber = 1
    entries.append(entry)

    print(f"{name} -> loaded successfully")

# ---------------------------------------------------
# USE FIRST RASTER AS REFERENCE
# ---------------------------------------------------
ref_layer = loaded_layers["Rainfall"]

# ---------------------------------------------------
# BUILD WEIGHTED OVERLAY EXPRESSION
# ---------------------------------------------------
expression = f"""
(
("{'Rainfall'}@1" * {weights['Rainfall']}) +
("{'River_Distance'}@1" * {weights['River_Distance']}) +
("{'Elevation'}@1" * {weights['Elevation']}) +
("{'Slope'}@1" * {weights['Slope']}) +
("{'LULC'}@1" * {weights['LULC']}) +
("{'Flow'}@1" * {weights['Flow']})
)
"""

print("\n==============================")
print("WEIGHTED OVERLAY EXPRESSION")
print("==============================")
print(expression)

# ---------------------------------------------------
# RUN RASTER CALCULATOR
# ---------------------------------------------------
calc = QgsRasterCalculator(
    expression,
    fei_out,
    "GTiff",
    ref_layer.extent(),
    ref_layer.width(),
    ref_layer.height(),
    entries
)

result = calc.processCalculation()

# ---------------------------------------------------
# LOAD OUTPUT
# ---------------------------------------------------
if result == 0:
    print("\nFlood Susceptibility Index created successfully:")
    print(fei_out)

    out_layer = QgsRasterLayer(fei_out, "Flood_Susceptibility_Index")
    if out_layer.isValid():
        QgsProject.instance().addMapLayer(out_layer)
        print("Output layer added to QGIS.")
    else:
        print("Output raster created but could not be loaded.")
else:
    print(f"\nWeighted overlay failed with code: {result}")