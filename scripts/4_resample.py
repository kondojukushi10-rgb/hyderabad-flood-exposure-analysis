import os
import shutil
import processing

from qgis.core import (
    QgsRasterLayer,
    QgsProject
)
# ----------------------------
# PURPOSE:
# Prepare final model input rasters
# - Elevation (from DEM)
# - Rainfall (resampled to DEM grid)
# - LULC (resampled to DEM grid)
# ----------------------------

# ----------------------------
# INPUT (CLIPPED FILES)
# ----------------------------

base = r"E:\Geospatial_Technology\Capstones\Capstone3\Project1_C3\Processed\Clipped"

dem = os.path.join(base, "DEM_clip.tif")
rain = os.path.join(base, "Rainfall_clip.tif")
lulc = os.path.join(base, "LULC_clip.tif")

# ----------------------------
# OUTPUT FOLDER
# ----------------------------

model_input_folder = r"E:\Geospatial_Technology\Capstones\Capstone3\Project1_C3\Processed\Model_Input"
os.makedirs(model_input_folder, exist_ok=True)

# ----------------------------
# OUTPUT PATHS
# ----------------------------
elevation_out = os.path.join(model_input_folder, "Elevation.tif")
rain_out = os.path.join(model_input_folder, "Rainfall.tif")
lulc_out = os.path.join(model_input_folder, "LULC.tif")

# ----------------------------
# LOAD DEM AS REFERENCE
# ----------------------------
dem_layer = QgsRasterLayer(dem, "DEM_clip")

if not dem_layer.isValid():
    raise Exception("DEM reference raster is invalid")

extent = dem_layer.extent()
xmin = extent.xMinimum()
xmax = extent.xMaximum()
ymin = extent.yMinimum()
ymax = extent.yMaximum()

width = dem_layer.width()
height = dem_layer.height()

xres = (xmax - xmin) / width
yres = (ymax - ymin) / height

extent_string = f"{xmin},{xmax},{ymin},{ymax}"

print("===================================")
print("DEM REFERENCE GRID")
print("===================================")
print("CRS:", dem_layer.crs().authid())
print("Width:", width)
print("Height:", height)
print("Pixel Size X:", xres)
print("Pixel Size Y:", yres)
print("Extent:", extent_string)

# ----------------------------
# 1. SAVE DEM AS ELEVATION
# ----------------------------
shutil.copy(dem, elevation_out)
print("Elevation saved:", elevation_out)

# ----------------------------
# 2. RESAMPLE RAINFALL
# Continuous data -> Bilinear
# ----------------------------
processing.run("gdal:warpreproject", {
    'INPUT': rain,
    'SOURCE_CRS': None,
    'TARGET_CRS': dem_layer.crs(),
    'RESAMPLING': 1,   # Bilinear
    'NODATA': None,
    'TARGET_RESOLUTION': xres,
    'OPTIONS': '',
    'DATA_TYPE': 0,
    'TARGET_EXTENT': extent_string,
    'TARGET_EXTENT_CRS': dem_layer.crs(),
    'MULTITHREADING': False,
    'EXTRA': '',
    'OUTPUT': rain_out
})
print("Rainfall resampled:", rain_out)

# ----------------------------
# 3. RESAMPLE LULC
# Categorical data -> Nearest Neighbour
# ----------------------------
processing.run("gdal:warpreproject", {
    'INPUT': lulc,
    'SOURCE_CRS': None,
    'TARGET_CRS': dem_layer.crs(),
    'RESAMPLING': 0,   # Nearest Neighbour
    'NODATA': None,
    'TARGET_RESOLUTION': xres,
    'OPTIONS': '',
    'DATA_TYPE': 0,
    'TARGET_EXTENT': extent_string,
    'TARGET_EXTENT_CRS': dem_layer.crs(),
    'MULTITHREADING': False,
    'EXTRA': '',
    'OUTPUT': lulc_out
})
print("LULC resampled:", lulc_out)

# ----------------------------
# LOAD OUTPUTS
# ----------------------------
layers = [
    QgsRasterLayer(elevation_out, "Elevation"),
    QgsRasterLayer(rain_out, "Rainfall"),
    QgsRasterLayer(lulc_out, "LULC")
]

print("\n==============================")
print("MODEL INPUT LAYERS")
print("==============================")

for lyr in layers:
    if lyr.isValid():
        QgsProject.instance().addMapLayer(lyr)
        print(f"{lyr.name()} → VALID | Width: {lyr.width()} | Height: {lyr.height()}")
    else:
        print(f"{lyr.name()} → INVALID")

print("\nStep 4 complete: Elevation, Rainfall, and LULC prepared in Model_Input folder")
