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

dem_layer = QgsRasterLayer(dem_path, "DEM")
rainfall_layer = QgsRasterLayer(rainfall_path, "Rainfall")
lulc_layer = QgsRasterLayer(lulc_path, "LULC")
aoi_layer = QgsVectorLayer(aoi_path, "AOI", "ogr")
river_layer = QgsVectorLayer(river_path, "Rivers", "ogr")

layers = {
    "DEM": dem_layer,
    "Rainfall": rainfall_layer,
    "LULC": lulc_layer,
    "AOI": aoi_layer,
    "Rivers": river_layer,
    
}
def print_layer_summary(name, layer):
    print(f"{name.upper()} : SUMMARY")

    if not layer.isValid():
        print("Status: Invalid layer")
        return

    print("CRS:", layer.crs().authid())

# 🔹 Raster Layer
    if layer.type() == QgsMapLayer.RasterLayer:
        print("Type: Raster")
        print("Width:", layer.width())
        print("Height:", layer.height())
        print("Bands:", layer.bandCount())
        print("Extent:", layer.extent().toString())

    # 🔹 Vector Layer
    elif layer.type() == QgsMapLayer.VectorLayer:
        print("Type: Vector")
        print("Feature Count:", layer.featureCount())
        print("Geometry Type:", QgsWkbTypes.displayString(layer.wkbType()))
        print("Extent:", layer.extent().toString())
        
for name, layer in layers.items():
    print_layer_summary(name, layer)
    
for layer in layers.values():
    if layer.isValid():
        QgsProject.instance().addMapLayer(layer)
