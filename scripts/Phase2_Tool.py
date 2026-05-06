from qgis.core import (
    QgsProcessing,
    QgsProcessingAlgorithm,
    QgsProcessingParameterFolderDestination,
    QgsProcessingParameterFile,
    QgsProcessingParameterNumber,
    QgsProcessingException,
    QgsRasterLayer
)
from qgis.analysis import QgsRasterCalculator, QgsRasterCalculatorEntry
from openpyxl import load_workbook
import os


class FloodPhase2Tool(QgsProcessingAlgorithm):

    WORKSPACE = "WORKSPACE"
    RECLASS_EXCEL = "RECLASS_EXCEL"

    WT_RAINFALL = "WT_RAINFALL"
    WT_RIVER_DISTANCE = "WT_RIVER_DISTANCE"
    WT_ELEVATION = "WT_ELEVATION"
    WT_SLOPE = "WT_SLOPE"
    WT_LULC = "WT_LULC"
    WT_FLOW = "WT_FLOW"

    def name(self):
        return "flood_phase2"

    def displayName(self):
        return "Flood Estimation - Phase 2 (Reclass + Weighted Overlay)"

    def group(self):
        return "Flood Tools"

    def groupId(self):
        return "flood_tools"

    def shortHelpString(self):
        return (
            "Reads Phase 1 rasters, applies reclassification from Excel, "
            "and generates weighted flood susceptibility index."
        )

    def initAlgorithm(self, config=None):
        self.addParameter(
            QgsProcessingParameterFolderDestination(
                self.WORKSPACE,
                "Phase 1 Workspace Folder"
            )
        )

        self.addParameter(
            QgsProcessingParameterFile(
                self.RECLASS_EXCEL,
                "Reclassification Excel File",
                extension="xlsx"
            )
        )

        self.addParameter(
            QgsProcessingParameterNumber(
                self.WT_RAINFALL,
                "Weight - Rainfall",
                type=QgsProcessingParameterNumber.Double,
                defaultValue=0.273478497

            )
        )

        self.addParameter(
            QgsProcessingParameterNumber(
                self.WT_RIVER_DISTANCE,
                "Weight - River Distance",
                type=QgsProcessingParameterNumber.Double,
                defaultValue=0.273035865

            )
        )

        self.addParameter(
            QgsProcessingParameterNumber(
                self.WT_ELEVATION,
                "Weight - Elevation",
                type=QgsProcessingParameterNumber.Double,
                defaultValue=0.176022904

            )
        )

        self.addParameter(
            QgsProcessingParameterNumber(
                self.WT_SLOPE,
                "Weight - Slope",
                type=QgsProcessingParameterNumber.Double,
                defaultValue=0.129505698

            )
        )

        self.addParameter(
            QgsProcessingParameterNumber(
                self.WT_LULC,
                "Weight - LULC",
                type=QgsProcessingParameterNumber.Double,
                defaultValue=0.082796499

            )
        )

        self.addParameter(
            QgsProcessingParameterNumber(
                self.WT_FLOW,
                "Weight - Flow Accumulation",
                type=QgsProcessingParameterNumber.Double,
                defaultValue=0.065160537

            )
        )
    # ---------------------------------------------------
    # HELPERS
    # ---------------------------------------------------
    def ensure_folder(self, path):
        os.makedirs(path, exist_ok=True)
        return path

    def load_raster(self, path, name):
        if not os.path.exists(path):
            raise QgsProcessingException(f"{name} raster file not found: {path}")

        layer = QgsRasterLayer(path, name)
        if not layer.isValid():
            raise QgsProcessingException(f"{name} raster is invalid: {path}")

        return layer

    def read_excel_continuous_rules(self, workbook_path, sheet_name):
        wb = load_workbook(workbook_path, data_only=True)
        if sheet_name not in wb.sheetnames:
            raise QgsProcessingException(f"Sheet '{sheet_name}' not found in Excel.")

        ws = wb[sheet_name]
        header = [str(c.value).strip() if c.value is not None else "" for c in ws[1]]

        required = ["From", "To", "RiskScore"]
        for col in required:
            if col not in header:
                raise QgsProcessingException(f"Sheet '{sheet_name}' must contain columns: {required}")

        from_idx = header.index("From") + 1
        to_idx = header.index("To") + 1
        risk_idx = header.index("RiskScore") + 1

        rules = []
        for row in range(2, ws.max_row + 1):
            from_val = ws.cell(row, from_idx).value
            to_val = ws.cell(row, to_idx).value
            risk_val = ws.cell(row, risk_idx).value

            if from_val is None or to_val is None or risk_val is None:
                continue

            rules.append((float(from_val), float(to_val), int(risk_val)))

        return rules

    def read_excel_lulc_rules(self, workbook_path, sheet_name):
        wb = load_workbook(workbook_path, data_only=True)
        if sheet_name not in wb.sheetnames:
            raise QgsProcessingException(f"Sheet '{sheet_name}' not found in Excel.")

        ws = wb[sheet_name]
        header = [str(c.value).strip() if c.value is not None else "" for c in ws[1]]

        required = ["Value", "RiskScore"]
        for col in required:
            if col not in header:
                raise QgsProcessingException(f"Sheet '{sheet_name}' must contain columns: {required}")

        value_idx = header.index("Value") + 1
        risk_idx = header.index("RiskScore") + 1

        rules = {}
        for row in range(2, ws.max_row + 1):
            val = ws.cell(row, value_idx).value
            risk_val = ws.cell(row, risk_idx).value

            if val is None or risk_val is None:
                continue

            rules[int(val)] = int(risk_val)

        return rules

    def validate_continuous_rules(self, rules, raster_name):
        if not rules:
            raise QgsProcessingException(f"No rules found for {raster_name}")

        for i, (from_val, to_val, risk) in enumerate(rules):
            if from_val >= to_val:
                raise QgsProcessingException(f"{raster_name}: invalid range {from_val} to {to_val}")
            if risk not in [1, 2, 3, 4, 5]:
                raise QgsProcessingException(f"{raster_name}: invalid RiskScore {risk}")

            if i > 0:
                prev_to = rules[i - 1][1]
                if from_val != prev_to:
                    # Warn only
                    pass

    def validate_lulc_rules(self, rules):
        if not rules:
            raise QgsProcessingException("No LULC rules found")

        for val, risk in rules.items():
            if risk not in [1, 2, 3, 4, 5]:
                raise QgsProcessingException(f"LULC: invalid RiskScore {risk} for value {val}")

    def build_continuous_expression(self, ref_name, rules):
        parts = []
        for i, (from_val, to_val, risk) in enumerate(rules):
            if i == len(rules) - 1:
                parts.append(f'(({ref_name}@1 >= {from_val}) AND ({ref_name}@1 <= {to_val})) * {risk}')
            else:
                parts.append(f'(({ref_name}@1 >= {from_val}) AND ({ref_name}@1 < {to_val})) * {risk}')
        return " + ".join(parts)

    def build_lulc_expression(self, ref_name, rules):
        parts = []
        for val, risk in rules.items():
            parts.append(f'(({ref_name}@1 = {val}) * {risk})')
        return " + ".join(parts)

    def run_reclass(self, layer, layer_name, expression, output_path):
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
        if result != 0:
            raise QgsProcessingException(f"{layer_name} reclassification failed with code: {result}")

        out_layer = QgsRasterLayer(output_path, f"{layer_name}_Reclass")
        if not out_layer.isValid():
            raise QgsProcessingException(f"{layer_name}_Reclass was created but could not be loaded.")

        return out_layer

    def run_weighted_overlay(self, loaded_layers, weights, output_path):
        entries = []

        for name, layer in loaded_layers.items():
            entry = QgsRasterCalculatorEntry()
            entry.ref = f"{name}@1"
            entry.raster = layer
            entry.bandNumber = 1
            entries.append(entry)

        ref_layer = loaded_layers["Rainfall"]

        expression = f"""
        (
        ("Rainfall@1" * {weights['Rainfall']}) +
        ("River_Distance@1" * {weights['River_Distance']}) +
        ("Elevation@1" * {weights['Elevation']}) +
        ("Slope@1" * {weights['Slope']}) +
        ("LULC@1" * {weights['LULC']}) +
        ("Flow@1" * {weights['Flow']})
        )
        """

        calc = QgsRasterCalculator(
            expression,
            output_path,
            "GTiff",
            ref_layer.extent(),
            ref_layer.width(),
            ref_layer.height(),
            entries
        )

        result = calc.processCalculation()
        if result != 0:
            raise QgsProcessingException(f"Weighted overlay failed with code: {result}")

        out_layer = QgsRasterLayer(output_path, "Flood_Susceptibility_Index")
        if not out_layer.isValid():
            raise QgsProcessingException("Flood susceptibility raster was created but could not be loaded.")

        return out_layer

    # ---------------------------------------------------
    # MAIN
    # ---------------------------------------------------
    def processAlgorithm(self, parameters, context, feedback):
        workspace = self.parameterAsString(parameters, self.WORKSPACE, context)
        excel_path = self.parameterAsFile(parameters, self.RECLASS_EXCEL, context)

        weights = {
            "Rainfall": self.parameterAsDouble(parameters, self.WT_RAINFALL, context),
            "River_Distance": self.parameterAsDouble(parameters, self.WT_RIVER_DISTANCE, context),
            "Elevation": self.parameterAsDouble(parameters, self.WT_ELEVATION, context),
            "Slope": self.parameterAsDouble(parameters, self.WT_SLOPE, context),
            "LULC": self.parameterAsDouble(parameters, self.WT_LULC, context),
            "Flow": self.parameterAsDouble(parameters, self.WT_FLOW, context)
        }

        weight_sum = sum(weights.values())
        if abs(weight_sum - 1.0) > 0.001:
            raise QgsProcessingException(f"Weights must sum to 1. Current sum: {weight_sum}")

        model_input_folder = os.path.join(workspace, "04_model_input")
        parameter_folder = os.path.join(workspace, "05_parameters")
        reclass_folder = self.ensure_folder(os.path.join(workspace, "07_reclassified"))
        final_folder = self.ensure_folder(os.path.join(workspace, "08_final"))

        rasters = {
            "Elevation": os.path.join(model_input_folder, "Elevation.tif"),
            "Slope": os.path.join(parameter_folder, "Slope.tif"),
            "DistanceToRiver": os.path.join(parameter_folder, "DistanceToRiver.tif"),
            "Rainfall": os.path.join(model_input_folder, "Rainfall.tif"),
            "FlowAccumulation": os.path.join(parameter_folder, "FlowAccumulation.tif"),
            "LULC": os.path.join(model_input_folder, "LULC.tif")
        }

        continuous_names = [
            "Elevation",
            "Slope",
            "DistanceToRiver",
            "Rainfall",
            "FlowAccumulation"
        ]

        feedback.pushInfo("Starting Phase 2: Reclassification + Weighted Overlay")

        reclassified_layers = {}

        for name, path in rasters.items():
            feedback.pushInfo(f"Processing: {name}")
            layer = self.load_raster(path, name)
            out_path = os.path.join(reclass_folder, f"{name}_Reclass.tif")

            if name in continuous_names:
                rules = self.read_excel_continuous_rules(excel_path, name)
                self.validate_continuous_rules(rules, name)
                expr = self.build_continuous_expression(name, rules)
                out_layer = self.run_reclass(layer, name, expr, out_path)
                reclassified_layers[name] = out_layer

            elif name == "LULC":
                rules = self.read_excel_lulc_rules(excel_path, "LULC")
                self.validate_lulc_rules(rules)
                expr = self.build_lulc_expression(name, rules)
                out_layer = self.run_reclass(layer, name, expr, out_path)
                reclassified_layers[name] = out_layer

        weighted_inputs = {
            "Rainfall": reclassified_layers["Rainfall"],
            "River_Distance": reclassified_layers["DistanceToRiver"],
            "Elevation": reclassified_layers["Elevation"],
            "Slope": reclassified_layers["Slope"],
            "LULC": reclassified_layers["LULC"],
            "Flow": reclassified_layers["FlowAccumulation"]
        }

        final_output = os.path.join(final_folder, "Flood_Susceptibility_Index.tif")
        out_layer = self.run_weighted_overlay(weighted_inputs, weights, final_output)

        feedback.pushInfo("Phase 2 completed successfully.")

        return {
            "RECLASS_FOLDER": reclass_folder,
            "FINAL_OUTPUT": final_output
        }

    def createInstance(self):
        return FloodPhase2Tool()