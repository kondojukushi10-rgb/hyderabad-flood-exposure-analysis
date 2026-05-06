import os
import processing

from qgis.core import (
    QgsVectorLayer,
    QgsRasterLayer,
    QgsProject,
    )
    
# ----------------------------------
# INPUT
# ----------------------------------
    
base = r"E:\Geospatial_Technology\Capstones\Capstone3\Project1_C3\Processed\Clipped"

dem_clip = os.path.join(base, "DEM_clip.tif")
river_clip = os.path.join(base, "Rivers_clip.shp")

# ----------------------------------
# OUTPUT FOLDER
# ----------------------------------

model_input_folder = r"E:\Geospatial_Technology\Capstones\Capstone3\Project1_C3\Processed\Model_Input"
os.makedirs(model_input_folder, exist_ok=True)

# ----------------------------------
# OUTPUT PATHS
# ----------------------------------

slope_out = os.path.join(model_input_folder, "Slope.tif")
flow_acc_out = os.path.join(model_input_folder, "FlowAccumulation.tif")
flow_dir_out = os.path.join(model_input_folder, "FlowDirection.tif")
river_raster_out = os.path.join(model_input_folder, "RiverRaster.tif")
dist_river_out = os.path.join(model_input_folder, "DistanceToRiver.tif")

# ----------------------------------
# LOAD DEM
# ----------------------------------

dem_layer = QgsRasterLayer(dem_clip, "DEM")

if not dem_layer.isValid():
    raise Exception("DEM not loaded properly")

# Extract pixel size

pixel_size_x = dem_layer.rasterUnitsPerPixelX()
pixel_size_y = dem_layer.rasterUnitsPerPixelY()

print("DEM Cell Size:", pixel_size_x, pixel_size_y)


# ----------------------------------
# 1. SLOPE
# ----------------------------------

processing.run("gdal:slope", {
    'INPUT': dem_clip,
    'BAND': 1,
    'SCALE': 1,
    'AS_PERCENT': False,
    'COMPUTE_EDGES': False,
    'ZEVENBERGEN': False,
    'OPTIONS': '',
    'EXTRA': '',
    'OUTPUT': slope_out
})

print("Slope generated:", slope_out)

# ----------------------------------
# 2. FLOW ACCUMULATION + DIRECTION
# ----------------------------------

result = processing.run("grass7:r.watershed", {
    'elevation': dem_clip,
    'depression': None,
    'flow': None,
    'disturbed_land': None,
    'blocking': None,
    'threshold': 1000,   # you can adjust this later
    'memory': 300,
    '-s': False,
    '-4': False,
    '-m': False,
    
    'accumulation': flow_acc_out,
    'drainage': flow_dir_out,
    
    'basin': 'TEMPORARY_OUTPUT',
    'stream': 'TEMPORARY_OUTPUT',
    'half_basin': 'TEMPORARY_OUTPUT',
    'length_slope': 'TEMPORARY_OUTPUT',
    'slope_steepness': 'TEMPORARY_OUTPUT',
    'tci': 'TEMPORARY_OUTPUT',
    'spi': 'TEMPORARY_OUTPUT',
    
    'GRASS_REGION_PARAMETER': None,
    'GRASS_REGION_CELLSIZE_PARAMETER': 0,
    'GRASS_RASTER_FORMAT_OPT': '',
    'GRASS_RASTER_FORMAT_META': ''
    
})

# ----------------------------
# 3. RASTERIZE RIVERS
# ----------------------------
# Convert river vector into raster using DEM grid alignment

processing.run("gdal:rasterize", {
    'INPUT': river_clip,
    'FIELD': None,
    'BURN': 1,
    'USE_Z': False,
    'UNITS': 1,   # georeferenced units
    'WIDTH': pixel_size_x,
    'HEIGHT': pixel_size_y,
    'EXTENT': dem_clip,
    'NODATA': 0,
    'OPTIONS': '',
    'DATA_TYPE': 5,
    'INIT': 0,
    'INVERT': False,
    'EXTRA': '',
    'OUTPUT': river_raster_out
})

# ----------------------------
# 4. DISTANCE TO RIVER
# ----------------------------
processing.run("gdal:proximity", {
    'INPUT': river_raster_out,
    'BAND': 1,
    'VALUES': '1',
    'UNITS': 0,   # 0 = georeferenced units
    'MAX_DISTANCE': None,
    'REPLACE': 0,
    'NODATA': 0,
    'OPTIONS': '',
    'EXTRA': '',
    'DATA_TYPE': 5,
    'OUTPUT': dist_river_out
})



print("Distance to river generated:", dist_river_out)
print("River raster generated with DEM resolution:", river_raster_out)
print("r.watershed completed.")
print("Flow Accumulation saved at:", flow_acc_out)
print("Flow Direction saved at:", flow_dir_out)


# ----------------------------
# LOAD DERIVED LAYERS
# ----------------------------

layers = [
    QgsRasterLayer(slope_out, "Slope"),
    QgsRasterLayer(flow_acc_out, "FlowAccumulation"),
    QgsRasterLayer(flow_dir_out, "FlowDirection"),
    QgsRasterLayer(river_raster_out, "RiverRaster"),
    QgsRasterLayer(dist_river_out, "DistanceToRiver"),
]

for lyr in layers:
    if lyr.isValid():
        QgsProject.instance().addMapLayer(lyr)
        print(f"{lyr.name()} -> VALID")
    else:
        print(f"{lyr.name()} -> INVALID")

print("\nStep complete: All layers generated and loaded")

