import os
import processing 

from qgis.core import (
    QgsVectorLayer,
    QgsRasterLayer,
    QgsProject,
    QgsCoordinateReferenceSystem
)

dem_path = r"E:\Geospatial_Technology\Capstones\Capstone3\Project1_C3\data\DEM\n17_e078_1arc_v3.tif"
aoi_path = r"E:\Geospatial_Technology\Capstones\Capstone3\Project1_C3\data\shp\AOI.shp"
rainfall_path= r"E:\Geospatial_Technology\Capstones\Capstone3\Project1_C3\data\Hyderabad_Rainfall_2024.tif"
river_path=  r"E:\Geospatial_Technology\Capstones\Capstone3\Project1_C3\data\shp\rivers.shp"
lulc_path= r"E:\Geospatial_Technology\Capstones\Capstone3\Project1_C3\data\Hyderabad_LULC.tif"

out_folder = r"E:\Geospatial_Technology\Capstones\Capstone3\Project1_C3\Processed"
os.makedirs(out_folder, exist_ok=True)

#Target CRS

target_crs = QgsCoordinateReferenceSystem("EPSG:32644") 
print("Target_CRS:", target_crs.authid())

#Output Paths 

aoi_reproj = os.path.join(out_folder, "AOI_32644.shp")
dem_reproj = os.path.join(out_folder, "DEM_32644.tif")
rainfall_reproj = os.path.join(out_folder, "Rainfall_32644.tif")
river_reproj = os.path.join(out_folder, "Rivers_32644.shp")
lulc_reproj = os.path.join(out_folder, "LULC_32644.tif")


# #Raster Reproject

processing.run("gdal:warpreproject", {
    'INPUT': dem_path,
    'SOURCE_CRS': None,
    'TARGET_CRS': target_crs,
    'RESAMPLING': 0,
    'NODATA': None,
    'TARGET_RESOLUTION': None,
    'OPTIONS': '',
    'DATA_TYPE': 0,
    'TARGET_EXTENT': None,
    'TARGET_EXTENT_CRS': None,
    'MULTITHREADING': False,
    'EXTRA': '',
    'OUTPUT': dem_reproj
})

print("DEM reprojected:", dem_reproj)

processing.run("gdal:warpreproject", {
    'INPUT': rainfall_path,
    'SOURCE_CRS': None,
    'TARGET_CRS': target_crs,
    'RESAMPLING': 0,
    'NODATA': None,
    'TARGET_RESOLUTION': None,
    'OPTIONS': '',
    'DATA_TYPE': 0,
    'TARGET_EXTENT': None,
    'TARGET_EXTENT_CRS': None,
    'MULTITHREADING': False,
    'EXTRA': '',
    'OUTPUT': rainfall_reproj
})

print("Rainfall reprojected:", rainfall_reproj)

processing.run("gdal:warpreproject", {
    'INPUT': lulc_path,
    'SOURCE_CRS': None,
    'TARGET_CRS': target_crs,
    'RESAMPLING': 0,
    'NODATA': None,
    'TARGET_RESOLUTION': None,
    'OPTIONS': '',
    'DATA_TYPE': 0,
    'TARGET_EXTENT': None,
    'TARGET_EXTENT_CRS': None,
    'MULTITHREADING': False,
    'EXTRA': '',
    'OUTPUT': lulc_reproj
})

print("LULC reprojected:", lulc_reproj)

#Vector Reproject 

processing.run("native:reprojectlayer", {
    'INPUT': aoi_path,
    'TARGET_CRS': target_crs,
    'OUTPUT': aoi_reproj
})

river_32644 = processing.run("native:reprojectlayer", {
    'INPUT': river_path,
    'TARGET_CRS': target_crs,
    'OUTPUT': river_reproj
})

dem_layer = QgsRasterLayer(dem_reproj, "DEM_32644.tif")
rainfall_layer = QgsRasterLayer(rainfall_reproj, "Rainfall_32644.tif")
lulc_layer = QgsRasterLayer(lulc_reproj, "LULC_32644.tif")
aoi_layer = QgsVectorLayer(aoi_reproj, "AOI_32644.shp", "ogr")
river_layer = QgsVectorLayer(river_reproj, "Rivers_32644.shp", "ogr")



for lyr in [aoi_layer, river_layer, dem_layer, rainfall_layer, lulc_layer]:
    
    if lyr.isValid():
        QgsProject.instance().addMapLayer(lyr)
        print(f"Loaded: {lyr.name()} | CRS: {lyr.crs().authid()}")
    
    else:
        print(f"Failed to load: {lyr.name()}")
