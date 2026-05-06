import os
import processing 

from qgis.core import (
    QgsVectorLayer,
    QgsRasterLayer,
    QgsProject,
    QgsCoordinateReferenceSystem
    )
    
base = r"E:\Geospatial_Technology\Capstones\Capstone3\Project1_C3\Processed"

# 1. INPUT (Reprojected Layers)

aoi_path = os.path.join(base, "AOI_32644.shp")
dem_path = os.path.join(base, "DEM_32644.tif")
rainfall_path = os.path.join(base, "Rainfall_32644.tif")
lulc_path = os.path.join(base, "LULC_32644.tif")
river_path = os.path.join(base, "Rivers_32644.shp")

# 2. LOAD LAYERS

aoi = QgsVectorLayer(aoi_path, "AOI", "ogr")
dem = QgsRasterLayer(dem_path, "DEM")
rainfall = QgsRasterLayer(rainfall_path, "Rainfall")
lulc = QgsRasterLayer(lulc_path, "LULC")
rivers = QgsVectorLayer(river_path, "Rivers", "ogr")

# 3. CLIP FOLDER

clip_folder = os.path.join(base, "Clipped")
os.makedirs(clip_folder, exist_ok=True)

# 4. OUTPUT PATHS

dem_clip = os.path.join(clip_folder, "DEM_clip.tif")
rainfall_clip = os.path.join(clip_folder, "Rainfall_clip.tif")
lulc_clip = os.path.join(clip_folder, "LULC_clip.tif")
river_clip = os.path.join(clip_folder, "Rivers_clip.shp")

#Clip raster

processing.run("gdal:cliprasterbymasklayer", {
    'INPUT': dem,
    'MASK': aoi,
    'CROP_TO_CUTLINE': True,
    'KEEP_RESOLUTION': True,
    'OUTPUT': dem_clip
})

print("DEM clipped:", dem_clip)

processing.run("gdal:cliprasterbymasklayer", {
    'INPUT': lulc,
    'MASK': aoi,
    'CROP_TO_CUTLINE': True,
    'KEEP_RESOLUTION': True,
    'OUTPUT': lulc_clip
})

print("LULC clipped:", lulc_clip)

processing.run("gdal:cliprasterbymasklayer", {
    'INPUT': rainfall,
    'MASK': aoi,
    'CROP_TO_CUTLINE': True,
    'KEEP_RESOLUTION': True,
    'OUTPUT': rainfall_clip
})

print("Rainfall clipped:", rainfall_clip)

#Clip vector 

processing.run("native:clip", {
    'INPUT': rivers,
    'OVERLAY': aoi,
    'OUTPUT': river_clip
})

print("Rivers clipped:", river_clip)

layers = [
    QgsRasterLayer(dem_clip, "DEM_clip"),
    QgsRasterLayer(rainfall_clip, "Rainfall_clip"),
    QgsRasterLayer(lulc_clip, "LULC_clip"),
    QgsVectorLayer(river_clip, "Rivers_clip", "ogr")
]

print("\n==============================")
print("CLIPPED LAYERS")
print("==============================")

for lyr in layers:
    if lyr.isValid():
        QgsProject.instance().addMapLayer(lyr)
        print(f"{lyr.name()} -> VALID")
    else:
        print(f"{lyr.name()} -> INVALID")

print("\nStep 3 complete: all layers clipped to AOI")
