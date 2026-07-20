"""Add-on-local translations independent of Blender's global UI language."""

from types import MappingProxyType


ENGLISH = "ENGLISH"
GERMAN = "GERMAN"
DEFAULT_LANGUAGE = ENGLISH
SUPPORTED_LANGUAGES = (ENGLISH, GERMAN)
# Blender must not run centrally localized add-on text through its own global
# translation catalog a second time. RNA metadata uses this private context;
# explicit UILayout text is drawn with ``translate=False``.
UI_TRANSLATION_CONTEXT = "BlenderTool"
_ACTIVE_LANGUAGE = DEFAULT_LANGUAGE


# Each stable key owns its English canonical text and its German translation.
# Technical identifiers, asset IDs, object names, and export contracts never
# pass through this table.
_TEXT = {
    "language.label": ("Language", "Sprache"),
    "language.english.label": ("English", "English"),
    "language.german.label": ("Deutsch", "Deutsch"),
    "language.description": (
        "Select the language used by BlenderTool",
        "Wählt die von BlenderTool verwendete Sprache",
    ),
    "language.english.description": (
        "Use the English BlenderTool interface",
        "Verwendet die englische BlenderTool-Oberfläche",
    ),
    "language.german.description": (
        "Use the German BlenderTool interface",
        "Verwendet die deutsche BlenderTool-Oberfläche",
    ),
    "panel.style": ("Style Settings", "Stil-Einstellungen"),
    "panel.asset_generator": ("Asset Generator", "Asset-Generator"),
    "panel.materials": ("Materials", "Materialien"),
    "panel.lod": ("Level of Detail (LOD)", "Detailstufe (LOD)"),
    "panel.export": ("Unreal Export", "Unreal-Export"),
    "section.tools": ("Tools", "Werkzeuge"),
    "section.form_geometry": ("Shape and Geometry", "Form und Geometrie"),
    "section.edges": ("Edges", "Kanten"),
    "section.surface": ("Surface Base", "Oberflächenbasis"),
    "section.metal": ("Metal", "Metall"),
    "section.wood": ("Wood", "Holz"),
    "section.glass_light": ("Glass and Light", "Glas und Licht"),
    "section.export_preparation": ("Export Preparation", "Exportvorbereitung"),
    "section.expected_output": ("Expected Output", "Erwartete Ausgabe"),
    "section.status": ("Status", "Status"),
    "notice.settings_unavailable": (
        "Settings are unavailable",
        "Einstellungen sind nicht verfügbar",
    ),
    "notice.style_unavailable": (
        "Style settings are unavailable",
        "Stil-Einstellungen sind nicht verfügbar",
    ),
    "notice.asset_settings_unavailable": (
        "Asset settings are unavailable",
        "Asset-Einstellungen sind nicht verfügbar",
    ),
    "notice.material_settings_unavailable": (
        "Material settings are unavailable",
        "Materialeinstellungen sind nicht verfügbar",
    ),
    "notice.lod_settings_unavailable": (
        "LOD settings are unavailable",
        "LOD-Einstellungen sind nicht verfügbar",
    ),
    "notice.export_settings_unavailable": (
        "Unreal export settings are unavailable",
        "Unreal-Export-Einstellungen sind nicht verfügbar",
    ),
    "notice.unknown_asset": ("Unknown asset", "Unbekanntes Asset"),
    "notice.preset_modified": ("Preset modified", "Preset verändert"),
    "field.preset": ("Preset", "Preset"),
    "field.preset.description": (
        "Apply one shared style profile to all style values",
        "Wendet ein gemeinsames Stilprofil auf alle Stilwerte an",
    ),
    "field.preset_modified": ("Preset Modified", "Preset verändert"),
    "field.preset_modified.description": (
        "At least one style value differs from the selected preset",
        "Mindestens ein Stilwert weicht vom gewählten Preset ab",
    ),
    "field.asset_type": ("Asset Type", "Asset-Typ"),
    "field.asset_type.description": (
        "Select the asset generator to configure",
        "Wählt den zu konfigurierenden Asset-Generator",
    ),
    "field.asset_variant": ("Variant", "Variante"),
    "field.asset_variant.description": (
        "Select the construction variant of the registered asset",
        "Wählt die Konstruktionsvariante des registrierten Assets",
    ),
    "field.selected_asset": ("Selected Asset", "Ausgewähltes Asset"),
    "asset.classic_street_lamp.label": (
        "Classic Street Lamp",
        "Klassische Straßenlaterne",
    ),
    "asset.bad_street_lamp.label": (
        "Bad Street Lamp",
        "Einfache Straßenlaterne",
    ),
    "asset.rich_street_lamp.label": (
        "Rich Street Lamp",
        "Verzierte Straßenlaterne",
    ),
    "asset.park_bench.label": ("Park Bench", "Parkbank"),
    "asset.public_trash_can.label": (
        "Public Trash Can",
        "Öffentlicher Abfallbehälter",
    ),
    "asset.road_straight.label": ("Straight Road", "Gerades Straßenmodul"),
    "asset.road_curve.label": ("Road Curve", "Straßenkurve"),
    "asset.road_intersection.label": (
        "Four-Way Road Intersection",
        "Vierarmige Straßenkreuzung",
    ),
    "asset.select.description": (
        "Show parameters and actions for {asset}",
        "Zeigt Parameter und Aktionen für {asset}",
    ),
    "asset.variant.default.label": ("Default", "Standard"),
    "asset.parameters_for": ("{asset} – {group}", "{asset} – {group}"),
    "asset.group.dimensions": ("Dimensions (Meters)", "Maße (Meter)"),
    "asset.park_bench.group.slats": ("Slats", "Latten"),
    "asset.park_bench.group.supports": (
        "Supports and Backrest",
        "Träger und Rückenlehne",
    ),
    "asset.park_bench.group.details": ("Optional Details", "Optionale Details"),
    "asset.public_trash_can.group.slats": ("Radial Slats", "Radiale Lamellen"),
    "asset.public_trash_can.group.rings": ("Base and Rings", "Sockel und Ringe"),
    "asset.public_trash_can.group.upper": (
        "Flared Upper Section",
        "Aufgeweiteter Oberbereich",
    ),
    "asset.public_trash_can.group.liner": ("Inner Liner", "Innenbehälter"),
    "asset.road_straight.group.road": ("Road Module", "Straßenmodul"),
    "asset.road_straight.group.profile": (
        "Connection Profile",
        "Anschlussprofil",
    ),
    "asset.road_curve.group.profile": (
        "Connection Profile",
        "Anschlussprofil",
    ),
    "asset.road_intersection.group.profile": (
        "Connection Profile",
        "Anschlussprofil",
    ),
    "asset.park_bench.variant.slatted_back.label": (
        "Slatted Back Bench",
        "Bank mit Lattenlehne",
    ),
    "asset.park_bench.variant.slatted_back.description": (
        "Park bench with a slatted seat and angled slatted backrest",
        "Parkbank mit Lattensitz und geneigter Lattenlehne",
    ),
    "asset.park_bench.variant.backless.label": (
        "Backless Bench",
        "Bank ohne Rückenlehne",
    ),
    "asset.park_bench.variant.backless.description": (
        "Reduced slatted seat without backrest or armrests",
        "Reduzierter Lattensitz ohne Rückenlehne oder Armlehnen",
    ),
    "asset.public_trash_can.variant.flared_open_top.label": (
        "Flared Open Top",
        "Offene, aufgeweitete Oberseite",
    ),
    "asset.public_trash_can.variant.flared_open_top.description": (
        "Radial slat body with a flared open insertion crown",
        "Radialer Lamellenkörper mit offener, aufgeweiteter Einwurfkrone",
    ),
    "style.preset.grounded_stylized.label": ("Grounded Stylized", "Fundiert stilisiert"),
    "style.preset.grounded_stylized.description": (
        "Realistic proportions with controlled stylized simplification",
        "Realistische Proportionen mit kontrollierter stilisierter Vereinfachung",
    ),
    "style.preset.more_realistic.label": ("More Realistic", "Realistischer"),
    "style.preset.more_realistic.description": (
        "Higher geometric accuracy with restrained stylization",
        "Höhere geometrische Genauigkeit mit zurückhaltender Stilisierung",
    ),
    "style.preset.more_simplified.label": ("More Simplified", "Stärker vereinfacht"),
    "style.preset.more_simplified.description": (
        "Reduced geometry with clearer and more strongly emphasized shapes",
        "Reduzierte Geometrie mit klareren und stärker betonten Formen",
    ),
    "style.detail_level.label": ("Detail Level", "Detailgrad"),
    "style.detail_level.description": (
        "Overall amount of small and medium geometry details",
        "Allgemeiner Umfang kleiner und mittlerer Geometriedetails",
    ),
    "style.proportion_realism.label": ("Proportion Realism", "Proportionsrealismus"),
    "style.proportion_realism.description": (
        "Closeness of the main proportions to real-world references",
        "Nähe der Hauptproportionen zu realen Vorbildern",
    ),
    "style.shape_exaggeration.label": ("Shape Exaggeration", "Formüberzeichnung"),
    "style.shape_exaggeration.description": (
        "Strength of deliberately emphasized or simplified silhouettes",
        "Stärke bewusst betonter oder vereinfachter Silhouetten",
    ),
    "style.bevel_width.label": ("Bevel Width", "Bevel-Breite"),
    "style.bevel_width.description": (
        "Shared base width in Blender units; generators may adapt it to scale",
        "Gemeinsame Basisbreite in Blender-Einheiten; Generatoren dürfen sie maßstabsbezogen anpassen",
    ),
    "style.bevel_segments.label": ("Bevel Segments", "Bevel-Segmente"),
    "style.bevel_segments.description": (
        "Segment count for shared edge rounding",
        "Segmentzahl für gemeinsame Kantenrundungen",
    ),
    "style.geometry_smoothness.label": ("Geometry Smoothness", "Geometrieglätte"),
    "style.geometry_smoothness.description": (
        "Target value for rounded and even shape transitions",
        "Zielwert für Rundungen und gleichmäßige Formübergänge",
    ),
    "style.polygon_density.label": ("Polygon Density", "Polygondichte"),
    "style.polygon_density.description": (
        "Overall geometry budget for curves and detail surfaces",
        "Allgemeines Geometriebudget für Kurven und Detailflächen",
    ),
    "style.edge_sharpness.label": ("Edge Sharpness", "Kantenschärfe"),
    "style.edge_sharpness.description": (
        "Balance between crisp edges and softer transitions",
        "Balance zwischen klaren Kanten und weicheren Übergängen",
    ),
    "style.base_saturation.label": ("Base Saturation", "Grundsättigung"),
    "style.base_saturation.description": (
        "Cross-generator multiplier for color saturation",
        "Generatorübergreifender Multiplikator für die Farbsättigung",
    ),
    "style.surface_roughness.label": ("Surface Roughness", "Oberflächenrauheit"),
    "style.surface_roughness.description": (
        "Shared starting value for material roughness",
        "Gemeinsamer Ausgangswert für die Materialrauheit",
    ),
    "style.metallic_strength.label": ("Metallic Strength", "Metallstärke"),
    "style.metallic_strength.description": (
        "Maximum metallic effect for suitable materials",
        "Maximale metallische Wirkung für geeignete Materialien",
    ),
    "style.wear_amount.label": ("Wear Amount", "Verschleiß"),
    "style.wear_amount.description": (
        "Amount of deliberately added wear and aging",
        "Menge bewusst hinzugefügter Abnutzung und Alterung",
    ),
    "export.directory.label": ("Export Directory", "Exportordner"),
    "export.directory.description": (
        "Existing destination directory for FBX and JSON files",
        "Existierender Zielordner für FBX- und JSON-Dateien",
    ),
    "export.mode.label": ("Export Mode", "Exportmodus"),
    "export.mode.description": (
        "Control the output preview and intended export scope",
        "Legt die Dateivorschau und den vorgesehenen Exportumfang fest",
    ),
    "export.mode.selected.label": ("Selected Asset", "Ausgewähltes Asset"),
    "export.mode.selected.description": (
        "Export only the asset selected in the Asset Generator",
        "Exportiert nur das im Asset-Generator ausgewählte Asset",
    ),
    "export.mode.all.label": ("All Assets", "Alle Assets"),
    "export.mode.all.description": (
        "Export all generated registered assets to separate subdirectories",
        "Exportiert alle erzeugten registrierten Assets in getrennte Unterordner",
    ),
    "export.merge.label": ("Merge Components", "Komponenten zusammenführen"),
    "export.merge.description": (
        "Join visible components into one Unreal Static Mesh",
        "Verbindet sichtbare Komponenten zu einem Unreal Static Mesh",
    ),
    "export.modifiers.label": ("Apply Modifiers", "Modifier anwenden"),
    "export.modifiers.description": (
        "Evaluate modifiers only on temporary export copies",
        "Wertet Modifier ausschließlich auf temporären Exportkopien aus",
    ),
    "export.collision.label": ("Generate Simple Collision", "Einfache Collision erzeugen"),
    "export.collision.description": (
        "Create a small set of temporary convex UCX Collision meshes",
        "Erzeugt wenige temporäre konvexe UCX-Collision-Meshes",
    ),
    "export.manifest.label": ("Export JSON Manifest", "JSON-Manifest exportieren"),
    "export.manifest.description": (
        "Write asset, style, material, and export settings as JSON",
        "Schreibt Asset-, Stil-, Material- und Exporteinstellungen als JSON",
    ),
    "export.overwrite.label": ("Overwrite Existing Files", "Vorhandene Dateien überschreiben"),
    "export.overwrite.description": (
        "Allow existing FBX and JSON files to be replaced atomically",
        "Erlaubt das atomare Ersetzen vorhandener FBX- und JSON-Dateien",
    ),
    "export.lods.label": ("Export Generated LODs", "Erzeugte LODs exportieren"),
    "export.lods.description": (
        "Export persistent LOD1–LOD3 levels as separate Unreal FBX files",
        "Exportiert persistente LOD1–LOD3 als getrennte Unreal-FBX-Dateien",
    ),
    "lod.enabled.label": ("Enable LOD Generation", "LOD-Generierung aktivieren"),
    "lod.enabled.description": (
        "Enable the hybrid LOD configuration for the selected asset",
        "Aktiviert die hybride LOD-Konfiguration für das ausgewählte Asset",
    ),
    "lod.profile.label": ("Quality Profile", "Qualitätsprofil"),
    "lod.profile.description": (
        "Select triangle targets and silhouette tolerances",
        "Wählt Dreiecksziele und Silhouettentoleranzen",
    ),
    "lod.profile.silhouette.label": ("Silhouette", "Silhouette"),
    "lod.profile.silhouette.description": (
        "Conservative reduction with tight outline limits",
        "Konservative Reduktion mit engen Umrisstoleranzen",
    ),
    "lod.profile.balanced.label": ("Balanced", "Ausgewogen"),
    "lod.profile.balanced.description": (
        "Balanced triangle targets and outline protection",
        "Ausgewogene Dreiecksziele und Umrissschutz",
    ),
    "lod.profile.aggressive.label": ("Aggressive", "Aggressiv"),
    "lod.profile.aggressive.description": (
        "Stronger reduction with wider documented limits",
        "Stärkere Reduktion mit weiteren dokumentierten Grenzen",
    ),
    "lod.strategy.label": ("LOD{index} Strategy", "LOD{index}-Strategie"),
    "lod.level.description": (
        "Include LOD{index} in generation and updates",
        "Bezieht LOD{index} in Generierung und Aktualisierung ein",
    ),
    "lod.strategy.description": (
        "Select how LOD{index} geometry is produced",
        "Wählt, wie die LOD{index}-Geometrie erzeugt wird",
    ),
    "lod.strategy.auto.label": ("Auto", "Automatisch"),
    "lod.strategy.auto.description": (
        "Prefer native geometry and otherwise use the controlled fallback",
        "Bevorzugt native Geometrie und verwendet sonst den kontrollierten Fallback",
    ),
    "lod.strategy.native.label": ("Native", "Nativ"),
    "lod.strategy.native.description": (
        "Request generator-native geometry and fall back safely",
        "Fordert generatornative Geometrie an und weicht sicher aus",
    ),
    "lod.strategy.fallback.label": ("Fallback", "Fallback"),
    "lod.strategy.fallback.description": (
        "Always use the shared controlled reducer",
        "Verwendet immer den gemeinsamen kontrollierten Reduzierer",
    ),
    "lod.strategy.source.label": ("Source", "Quelle"),
    "lod.native_levels": ("Native levels: {levels}", "Native Stufen: {levels}"),
    "lod.none": ("none", "keine"),
    "lod.status.not_generated": ("Not generated", "Nicht generiert"),
    "lod.status.error": ("Error", "Fehler"),
    "lod.status.pass": ("Passed", "Bestanden"),
    "lod.summary.level": (
        "{name}: {triangles} tris ({strategy})",
        "{name}: {triangles} Dreiecke ({strategy})",
    ),
    "operator.generate_asset.label": ("Generate", "Generieren"),
    "operator.generate_asset.description": (
        "Generate the selected registered asset",
        "Generiert das ausgewählte registrierte Asset",
    ),
    "operator.regenerate_asset.label": ("Regenerate", "Neu generieren"),
    "operator.regenerate_asset.description": (
        "Replace the selected or only asset instance",
        "Ersetzt die ausgewählte oder einzige Asset-Instanz",
    ),
    "operator.delete_asset.label": ("Delete Asset", "Asset löschen"),
    "operator.delete_asset.description": (
        "Delete the selected or only asset instance",
        "Löscht die ausgewählte oder einzige Asset-Instanz",
    ),
    "operator.delete_all.label": ("Delete Generated Assets", "Generierte Assets löschen"),
    "operator.delete_all.description": (
        "Delete all objects generated by BlenderTool",
        "Löscht alle von BlenderTool generierten Objekte",
    ),
    "operator.test_asset.label": ("Generate Test Cube", "Testwürfel generieren"),
    "operator.test_asset.description": (
        "Generate a simple test cube",
        "Generiert einen einfachen Testwürfel",
    ),
    "operator.reset_preset.label": ("Reset Preset", "Preset zurücksetzen"),
    "operator.reset_preset.description": (
        "Restore all style values of the selected preset",
        "Stellt alle Stilwerte des ausgewählten Presets wieder her",
    ),
    "operator.apply_materials.label": ("Apply Material Tuning", "Materialanpassung anwenden"),
    "operator.apply_materials.description": (
        "Update existing assets of the selected type without changing geometry",
        "Aktualisiert bestehende Assets des ausgewählten Typs ohne Geometrieänderung",
    ),
    "operator.reset_materials.label": ("Reset Material Defaults", "Materialstandards zurücksetzen"),
    "operator.reset_materials.description": (
        "Reset material tuning for the selected asset type to profile defaults",
        "Setzt die Materialanpassung des ausgewählten Asset-Typs auf die Profilstandards zurück",
    ),
    "operator.generate_lods.label": ("Generate / Update LODs", "LODs generieren / aktualisieren"),
    "operator.generate_lods.description": (
        "Generate native or controlled reduced LODs transactionally",
        "Generiert native oder kontrolliert reduzierte LODs transaktional",
    ),
    "operator.remove_lods.label": ("Remove LODs", "LODs entfernen"),
    "operator.remove_lods.description": (
        "Remove only additional visual LOD levels",
        "Entfernt nur zusätzliche visuelle LOD-Stufen",
    ),
    "operator.export_selected.label": ("Export Selected Asset", "Ausgewähltes Asset exportieren"),
    "operator.export_selected.description": (
        "Export the selected asset non-destructively as Unreal FBX",
        "Exportiert das ausgewählte Asset nichtdestruktiv als Unreal-FBX",
    ),
    "operator.export_all.label": ("Export All Assets", "Alle Assets exportieren"),
    "operator.export_all.description": (
        "Export all generated registered assets to separate subdirectories",
        "Exportiert alle erzeugten registrierten Assets in getrennte Unterordner",
    ),
    "operator.generate_classic.label": (
        "Generate Classic Street Lamp",
        "Klassische Straßenlaterne generieren",
    ),
    "operator.regenerate_classic.label": (
        "Regenerate Classic Street Lamp",
        "Klassische Straßenlaterne neu generieren",
    ),
    "operator.generate_bad.label": (
        "Generate Bad Street Lamp",
        "Einfache Straßenlaterne generieren",
    ),
    "operator.regenerate_bad.label": (
        "Regenerate Bad Street Lamp",
        "Einfache Straßenlaterne neu generieren",
    ),
    "operator.generate_rich.label": (
        "Generate Rich Street Lamp",
        "Verzierte Straßenlaterne generieren",
    ),
    "operator.regenerate_rich.label": (
        "Regenerate Rich Street Lamp",
        "Verzierte Straßenlaterne neu generieren",
    ),
    "operator.generate_lamp.description": (
        "Generate a new {asset} at the world origin",
        "Generiert eine neue {asset} am Weltursprung",
    ),
    "operator.regenerate_lamp.description": (
        "Replace the selected or only {asset}",
        "Ersetzt die ausgewählte oder einzige {asset}",
    ),
    "report.asset.generated": ("{name} generated with {count} parts.", "{name} mit {count} Teilen generiert."),
    "report.asset.regenerated": (
        "Asset regenerated; {count} old objects replaced.",
        "Asset neu generiert; {count} alte Objekte ersetzt.",
    ),
    "report.asset.deleted": ("{count} object(s) deleted.", "{count} Objekt(e) gelöscht."),
    "report.no_assets": ("No BlenderTool objects exist.", "Es sind keine BlenderTool-Objekte vorhanden."),
    "report.all_assets_deleted": (
        "{count} BlenderTool object(s) deleted.",
        "{count} BlenderTool-Objekt(e) gelöscht.",
    ),
    "report.test_asset.generated": ("{name} was generated.", "{name} wurde generiert."),
    "report.preset_reset": ("Preset '{preset}' was reset.", "Preset „{preset}“ wurde zurückgesetzt."),
    "report.materials.no_assets": (
        "No generated objects exist for the selected asset type.",
        "Für den ausgewählten Asset-Typ sind keine generierten Objekte vorhanden.",
    ),
    "report.materials.applied": (
        "Material tuning applied to {count} object(s).",
        "Materialanpassung auf {count} Objekt(e) angewendet.",
    ),
    "report.materials.reset_empty": (
        "Material tuning reset; no matching assets exist yet.",
        "Materialanpassung zurückgesetzt; es sind noch keine passenden Assets vorhanden.",
    ),
    "report.materials.reset_applied": (
        "Material defaults applied to {count} object(s).",
        "Materialstandards auf {count} Objekt(e) angewendet.",
    ),
    "report.lods.generated": (
        "{count} LOD level(s) generated: {status}",
        "{count} LOD-Stufe(n) generiert: {status}",
    ),
    "report.lods.removed": ("Removed {count} LOD object(s).", "{count} LOD-Objekt(e) entfernt."),
    "report.export.selected": ("Unreal FBX exported: {path}", "Unreal-FBX exportiert: {path}"),
    "report.export.all": ("{count} Unreal FBX files exported.", "{count} Unreal-FBX-Dateien exportiert."),
    "error.generate": (
        "Asset generation failed. Check the settings and Blender console.",
        "Asset-Generierung fehlgeschlagen. Einstellungen und Blender-Konsole prüfen.",
    ),
    "error.regenerate": (
        "Asset regeneration failed. Check the settings and Blender console.",
        "Erneute Asset-Generierung fehlgeschlagen. Einstellungen und Blender-Konsole prüfen.",
    ),
    "error.delete": (
        "Asset deletion failed. Check the Blender console.",
        "Löschen des Assets fehlgeschlagen. Blender-Konsole prüfen.",
    ),
    "error.delete_all": (
        "Generated objects could not be deleted. Check the Blender console.",
        "Generierte Objekte konnten nicht gelöscht werden. Blender-Konsole prüfen.",
    ),
    "error.test_asset": (
        "The test cube could not be generated. Check the Blender console.",
        "Der Testwürfel konnte nicht generiert werden. Blender-Konsole prüfen.",
    ),
    "error.reset_preset": (
        "The style preset could not be reset. Check the Blender console.",
        "Das Stil-Preset konnte nicht zurückgesetzt werden. Blender-Konsole prüfen.",
    ),
    "error.materials.apply": (
        "Material tuning could not be applied. Check the Blender console.",
        "Die Materialanpassung konnte nicht angewendet werden. Blender-Konsole prüfen.",
    ),
    "error.materials.reset": (
        "Material defaults could not be restored. Check the Blender console.",
        "Die Materialstandards konnten nicht wiederhergestellt werden. Blender-Konsole prüfen.",
    ),
    "error.lods.generate": (
        "LOD generation failed. Check the settings and Blender console.",
        "LOD-Generierung fehlgeschlagen. Einstellungen und Blender-Konsole prüfen.",
    ),
    "error.lods.remove": (
        "LOD cleanup failed. Check the Blender console.",
        "LOD-Bereinigung fehlgeschlagen. Blender-Konsole prüfen.",
    ),
    "error.export": (
        "Export failed. Check Validation settings and the Blender console.",
        "Export fehlgeschlagen. Validierungseinstellungen und Blender-Konsole prüfen.",
    ),
}


def _property_text(prefix, name, english_label, german_label, english_description, german_description):
    _TEXT[f"{prefix}.{name}.label"] = (english_label, german_label)
    _TEXT[f"{prefix}.{name}.description"] = (english_description, german_description)


_PARAMETERS = {
    "asset.classic_street_lamp.parameter": {
        "total_height": ("Total Height", "Gesamthöhe", "Total height of the Classic Street Lamp in meters", "Gesamthöhe der Classic Street Lamp in Metern"),
        "pole_bottom_diameter": ("Lower Pole Diameter", "Pfahldicke unten", "Pole diameter at the base in meters", "Durchmesser des Pfahls am Standfuß in Metern"),
        "pole_top_diameter": ("Upper Pole Diameter", "Pfahldicke oben", "Pole diameter at the luminaire head in meters", "Durchmesser des Pfahls am Leuchtenkopf in Metern"),
        "base_width": ("Base Width", "Standfußbreite", "Maximum width of the stable base in meters", "Maximale Breite des stabilen Standfußes in Metern"),
        "base_height": ("Base Height", "Standfußhöhe", "Total height of the base in meters", "Gesamthöhe des Standfußes in Metern"),
        "head_length": ("Head Length", "Kopflänge", "Total length of the horizontal luminaire head in meters", "Gesamtlänge des horizontalen Leuchtenkopfes in Metern"),
        "head_width": ("Head Width", "Kopfbreite", "Maximum width of the luminaire head in meters", "Maximale Breite des Leuchtenkopfes in Metern"),
        "head_height": ("Head Height", "Kopfhöhe", "Maximum height of the luminaire head in meters", "Maximale Bauhöhe des Leuchtenkopfes in Metern"),
        "head_overhang": ("Head Overhang", "Kopfauskragung", "Distance from the pole center to the front edge of the head in meters", "Abstand vom Pfahlzentrum bis zur vorderen Kopfkante in Metern"),
        "light_panel_length": ("LED Panel Length", "LED-Panel-Länge", "Length of the recessed LED light panel in meters", "Länge des eingelassenen LED-Lichtfeldes in Metern"),
        "light_panel_width": ("LED Panel Width", "LED-Panel-Breite", "Width of the recessed LED light panel in meters", "Breite des eingelassenen LED-Lichtfeldes in Metern"),
        "pole_sides": ("Pole Sides", "Pfahlseiten", "Base side count of the pole cross-section", "Grundlegende Seitenzahl des Pfahlquerschnitts"),
    },
    "asset.bad_street_lamp.parameter": {
        "total_height": ("Total Height", "Gesamthöhe", "Total height of the Bad Street Lamp in meters", "Gesamthöhe der Bad Street Lamp in Metern"),
        "pole_bottom_diameter": ("Lower Pole Diameter", "Pfahldicke unten", "Pole diameter at the base in meters", "Pfahldurchmesser am Standfuß in Metern"),
        "pole_top_diameter": ("Upper Pole Diameter", "Pfahldicke oben", "Pole diameter at the luminaire head in meters", "Pfahldurchmesser am Leuchtenkopf in Metern"),
        "base_width": ("Base Width", "Standfußbreite", "Maximum base width in meters", "Maximale Standfußbreite in Metern"),
        "base_height": ("Base Height", "Standfußhöhe", "Total height of the simple base in meters", "Gesamthöhe des einfachen Standfußes in Metern"),
        "straight_height": ("Straight Pole Height", "Gerade Pfahlhöhe", "Height of the straight pole section before the curve in meters", "Höhe des geraden Pfahlbereichs vor der Kurve in Metern"),
        "curve_radius": ("Curve Radius", "Kurvenradius", "Nominal radius of the softly curved upper pole in meters", "Nomineller Radius des weich gebogenen oberen Pfahls in Metern"),
        "horizontal_overhang": ("Horizontal Overhang", "Horizontale Auskragung", "Horizontal distance from the pole center to the head connection in meters", "Horizontaler Abstand vom Pfahlzentrum zum Kopfanschluss in Metern"),
        "head_length": ("Head Length", "Kopflänge", "Length of the older oval metal housing in meters", "Länge des älteren ovalen Metallgehäuses in Metern"),
        "head_width": ("Head Width", "Kopfbreite", "Maximum width of the older metal housing in meters", "Maximale Breite des älteren Metallgehäuses in Metern"),
        "head_height": ("Head Height", "Kopfhöhe", "Height of the upper metal housing in meters", "Bauhöhe des oberen Metallgehäuses in Metern"),
        "glass_dome_length": ("Glass Dome Length", "Glaskuppel-Länge", "Length of the oval glass dome on the underside in meters", "Länge der ovalen Glaskuppel an der Unterseite in Metern"),
        "glass_dome_height": ("Glass Dome Height", "Glaskuppel-Höhe", "Visible depth of the curved glass dome in meters", "Sichtbare Tiefe der gewölbten Glaskuppel in Metern"),
        "pole_sides": ("Pole Sides", "Pfahlseiten", "Base side count of the pole cross-section", "Grundlegende Seitenzahl des Pfahlquerschnitts"),
    },
    "asset.rich_street_lamp.parameter": {
        "total_height": ("Total Height", "Gesamthöhe", "Total height of the Rich Street Lamp in meters", "Gesamthöhe der Rich Street Lamp in Metern"),
        "main_shaft_diameter": ("Main Shaft Diameter", "Hauptmast-Durchmesser", "Diameter of the slender central shaft in meters", "Durchmesser des schlanken mittleren Masts in Metern"),
        "lower_pole_diameter": ("Lower Pole Diameter", "Unterer Mast-Durchmesser", "Diameter of the reinforced lower pole zone in meters", "Durchmesser der verstärkten unteren Mastzone in Metern"),
        "upper_pole_diameter": ("Upper Pole Diameter", "Oberer Mast-Durchmesser", "Diameter of the reinforced upper pole zone in meters", "Durchmesser der verstärkten oberen Mastzone in Metern"),
        "base_width": ("Base Width", "Sockelbreite", "Maximum width of the decorative base in meters", "Maximale Breite des dekorativen Sockels in Metern"),
        "base_height": ("Base Height", "Sockelhöhe", "Total height of the stepped base in meters", "Gesamthöhe des abgestuften Sockels in Metern"),
        "base_steps": ("Base Steps", "Sockelstufen", "Base count of decorative base steps", "Grundlegende Anzahl dekorativer Sockelstufen"),
        "detail_ring_count": ("Detail Ring Count", "Zierring-Anzahl", "Base count of decorative rings on the pole", "Grundlegende Anzahl dekorativer Ringe am Mast"),
        "arm_length": ("Arm Length", "Armlänge", "Horizontal reach of the curved lamp arm in meters", "Horizontale Reichweite des geschwungenen Lampenarms in Metern"),
        "arm_thickness": ("Arm Thickness", "Armstärke", "Diameter of the curved lamp arm in meters", "Durchmesser des geschwungenen Lampenarms in Metern"),
        "arm_curvature": ("Arm Curvature", "Armkrümmung", "Vertical extent of the arm curve in meters", "Vertikale Ausprägung der Armkurve in Metern"),
        "support_thickness": ("Support Thickness", "Stützenstärke", "Diameter of the visible arm support in meters", "Durchmesser der sichtbaren Armstütze in Metern"),
        "lantern_width": ("Lantern Width", "Laternenbreite", "Width of the hanging lantern housing in meters", "Breite des hängenden Laternengehäuses in Metern"),
        "lantern_height": ("Lantern Height", "Laternenhöhe", "Height of the lantern body without the lower finial in meters", "Höhe des Laternenkörpers ohne unteren Abschluss in Metern"),
        "lantern_depth": ("Lantern Depth", "Laternentiefe", "Depth of the hanging lantern housing in meters", "Tiefe des hängenden Laternengehäuses in Metern"),
        "roof_overhang": ("Roof Overhang", "Dachüberstand", "Side overhang of the lantern roof in meters", "Seitlicher Überstand des Laternendachs in Metern"),
        "glass_frame_thickness": ("Frame Thickness", "Rahmenstärke", "Thickness of the frames around the glass panels in meters", "Stärke der Rahmen um die Glasflächen in Metern"),
        "pole_sides": ("Pole Sides", "Mastseiten", "Base side count of round pole and arm cross-sections", "Grundlegende Seitenzahl runder Mast- und Armquerschnitte"),
    },
    "asset.park_bench.parameter": {
        "total_width": ("Total Width", "Gesamtbreite", "Total width of the bench in meters", "Gesamtbreite der Bank in Metern"),
        "seat_height": ("Seat Height", "Sitzhöhe", "Height of the seat surface above the ground in meters", "Höhe der Sitzoberkante über dem Boden in Metern"),
        "seat_depth": ("Seat Depth", "Sitztiefe", "Usable depth of the seat in meters", "Nutzbare Tiefe der Sitzfläche in Metern"),
        "slat_thickness": ("Slat Thickness", "Lattenstärke", "Material thickness of the wooden slats in meters", "Materialstärke der Holzlatten in Metern"),
        "slat_width": ("Slat Width", "Lattenbreite", "Width of a seat or back slat in meters", "Breite einer Sitz- oder Rückenlatte in Metern"),
        "slat_gap": ("Slat Gap", "Lattenabstand", "Clear gap between adjacent slats in meters", "Freier Abstand zwischen benachbarten Latten in Metern"),
        "seat_slat_count": ("Seat Slats", "Sitzlatten", "Number of slats in the seat", "Anzahl der Latten in der Sitzfläche"),
        "back_slat_count": ("Back Slats", "Rückenlatten", "Number of slats in the backrest", "Anzahl der Latten in der Rückenlehne"),
        "support_thickness": ("Support Thickness", "Trägerstärke", "Profile thickness of legs and supports in meters", "Profilstärke der Beine und Träger in Metern"),
        "backrest_angle": ("Backrest Angle (°)", "Rückenlehnenwinkel (°)", "Backward angle of the backrest in degrees", "Neigung der Rückenlehne nach hinten in Grad"),
        "armrests": ("Armrests", "Armlehnen", "Generate armrests when the resolved detail level includes them", "Generiert Armlehnen, sofern der aufgelöste Detailgrad sie vorsieht"),
        "fasteners": ("Fasteners", "Befestigungselemente", "Generate visible bolt heads that share one material", "Generiert sichtbare, gemeinsam materialisierte Schraubenköpfe"),
    },
    "asset.road_straight.parameter": {
        "length": (
            "Road Length",
            "Straßenlänge",
            "Length in meters, quantized to the shared two-meter module grid",
            "Länge in Metern, quantisiert auf das gemeinsame Zwei-Meter-Modulraster",
        ),
        "road_markings": (
            "Road Markings",
            "Straßenmarkierungen",
            "Generate the deterministic dashed center line",
            "Erzeugt die deterministische gestrichelte Mittellinie",
        ),
        "marking_phase_m": (
            "Marking Phase",
            "Markierungsphase",
            "Internal cumulative centerline-distance phase modulo the dash period",
            "Interne kumulative Mittellinien-Distanzphase modulo der Strichperiode",
        ),
        "sidewalks": (
            "Sidewalks",
            "Gehwege",
            "Generate both sidewalks using the shared connection profile",
            "Erzeugt beide Gehwege mit dem gemeinsamen Anschlussprofil",
        ),
        "curbs": (
            "Curbs",
            "Bordsteine",
            "Generate raised curbs; automatically disabled without sidewalks",
            "Erzeugt erhöhte Bordsteine; wird ohne Gehwege automatisch deaktiviert",
        ),
    },
    "asset.road_curve.parameter": {
        "road_markings": (
            "Road Markings",
            "Straßenmarkierungen",
            "Generate distance-phased curved center-line dashes",
            "Erzeugt distanzphasierte bogenförmige Mittellinienstriche",
        ),
        "marking_phase_m": (
            "Marking Phase",
            "Markierungsphase",
            "Internal cumulative centerline-distance phase modulo the dash period",
            "Interne kumulative Mittellinien-Distanzphase modulo der Strichperiode",
        ),
        "sidewalks": (
            "Sidewalks",
            "Gehwege",
            "Generate inner and outer sidewalks from the shared connection profile",
            "Erzeugt inneren und äußeren Gehweg aus dem gemeinsamen Anschlussprofil",
        ),
        "curbs": (
            "Curbs",
            "Bordsteine",
            "Generate raised curbs; automatically disabled without sidewalks",
            "Erzeugt erhöhte Bordsteine; wird ohne Gehwege automatisch deaktiviert",
        ),
    },
    "asset.road_intersection.parameter": {
        "road_markings": (
            "Road Markings",
            "Straßenmarkierungen",
            "Generate four open connector-phased center-line groups",
            "Erzeugt vier offene, an den Anschlüssen phasengleiche Mittelliniengruppen",
        ),
        "marking_phase_m": (
            "Marking Phase",
            "Markierungsphase",
            "Internal phase measured from every connector toward the center",
            "Interne, von jedem Anschluss zum Zentrum gemessene Markierungsphase",
        ),
        "sidewalks": (
            "Sidewalks",
            "Gehwege",
            "Generate one combined four-corner sidewalk component",
            "Erzeugt eine kombinierte Gehwegkomponente mit vier Ecken",
        ),
        "curbs": (
            "Curbs",
            "Bordsteine",
            "Generate one combined rounded curb component",
            "Erzeugt eine kombinierte abgerundete Bordsteinkomponente",
        ),
    },
    "asset.public_trash_can.parameter": {
        "total_height": ("Total Height", "Gesamthöhe", "Total height of the trash can in meters", "Gesamthöhe des Abfallbehälters in Metern"),
        "body_diameter": ("Body Diameter", "Körperdurchmesser", "Outer diameter of the straight slatted body", "Außendurchmesser des geraden Lamellenkörpers"),
        "upper_outer_diameter": ("Upper Outer Diameter", "Oberer Außendurchmesser", "Maximum outer diameter of the upper finishing ring", "Maximaler Außendurchmesser des oberen Abschlussrings"),
        "opening_diameter": ("Opening Diameter", "Öffnungsdurchmesser", "Clear diameter of the open insertion opening", "Freier Durchmesser der offenen Einwurföffnung"),
        "slat_count": ("Slat Count", "Lamellenanzahl", "Base count of radially distributed body slats", "Ausgangsanzahl der radial verteilten Körperlamellen"),
        "slat_width": ("Slat Width", "Lamellenbreite", "Tangential width of one metal slat", "Tangentiale Breite einer Metalllamelle"),
        "slat_depth": ("Slat Depth", "Lamellentiefe", "Radial depth of one metal slat", "Radiale Tiefe einer Metalllamelle"),
        "base_height": ("Base Height", "Sockelhöhe", "Total height of the lower base and ring zone", "Gesamthöhe der unteren Stand- und Ringzone"),
        "base_ring_thickness": ("Base Ring Thickness", "Sockelringstärke", "Radial material thickness of the lower base ring", "Radiale Materialstärke des unteren Sockelrings"),
        "top_ring_thickness": ("Top Ring Thickness", "Oberringstärke", "Vertical thickness of the broad upper finishing ring", "Vertikale Stärke des breiten oberen Abschlussrings"),
        "flared_height": ("Flared Height", "Höhe der Aufweitung", "Height of the outward-sloping upper slat section", "Höhe des nach außen geneigten oberen Lamellenbereichs"),
        "flare_angle": ("Flare Angle (°)", "Aufweitungswinkel (°)", "Angle of the upper braces relative to vertical", "Neigung der oberen Streben gegenüber der Vertikalen"),
        "inner_liner": ("Inner Liner", "Innenbehälter", "Generate the dark open-top inner liner", "Generiert den dunklen, oben offenen Innenbehälter"),
        "liner_wall_thickness": ("Liner Wall Thickness", "Innenbehälter-Wandstärke", "Wall and floor thickness of the inner liner", "Wand- und Bodenstärke des Innenbehälters"),
        "liner_depth": ("Liner Depth", "Innenbehältertiefe", "Vertical depth of the inner liner below its top edge", "Vertikale Tiefe des Innenbehälters unter seinem oberen Rand"),
    },
}

for _prefix, _entries in _PARAMETERS.items():
    for _name, _values in _entries.items():
        _property_text(_prefix, _name, *_values)


_MATERIAL_PROPERTIES = {
    "metal_hue_shift": ("Metal Hue", "Metall-Farbton", "Limit the metal profile hue to a small offset", "Begrenzt den Farbton des Metallprofils auf eine kleine Abweichung"),
    "metal_brightness": ("Metal Brightness", "Metall-Helligkeit", "Scale metal profile brightness within a narrow range", "Skaliert die Helligkeit des Metallprofils in engem Rahmen"),
    "roughness_offset": ("Roughness Offset", "Rauheitsabweichung", "Apply a small shared metal roughness offset", "Wendet eine kleine gemeinsame Abweichung der Metallrauheit an"),
    "metallic_offset": ("Metallic Offset", "Metallische Abweichung", "Apply a small shared metallic effect offset", "Wendet eine kleine gemeinsame Abweichung der Metallwirkung an"),
    "surface_structure_strength": ("Surface Structure Strength", "Stärke der Oberflächenstruktur", "Scale the profile-specific subtle roughness variation", "Skaliert die profiltypische subtile Rauheitsvariation"),
    "glass_roughness_offset": ("Glass Roughness", "Glasrauheit", "Apply a small offset to profile-specific glass roughness", "Wendet eine kleine Abweichung der profiltypischen Glasrauheit an"),
    "glass_transmission_offset": ("Glass Transmission", "Glastransmission", "Apply a small offset to profile-specific glass transmission", "Wendet eine kleine Abweichung der profiltypischen Glastransmission an"),
    "emission_strength_scale": ("Emission Strength", "Emissionsstärke", "Scale the profile-specific emission strength without flicker", "Skaliert die profiltypische Emissionsstärke ohne Flackern"),
    "wood_brightness": ("Wood Brightness", "Holz-Helligkeit", "Scale wood profile brightness within a controlled range", "Skaliert die Helligkeit des Holzprofils in kontrolliertem Rahmen"),
    "wood_saturation": ("Wood Saturation", "Holz-Sättigung", "Scale wood profile saturation", "Skaliert die Sättigung des Holzprofils"),
    "wood_roughness_offset": ("Wood Roughness", "Holzrauheit", "Apply a small offset to profile-specific wood roughness", "Wendet eine kleine Abweichung der profiltypischen Holzrauheit an"),
    "wood_grain_strength": ("Grain Strength", "Maserungsstärke", "Scale the contrast of the procedural wood grain", "Skaliert den Kontrast der prozeduralen Holzmaserung"),
    "wood_grain_scale": ("Grain Scale", "Maserungsskalierung", "Scale the procedural wood grain", "Skaliert die prozedurale Holzmaserung"),
    "wood_bump_strength": ("Wood Bump Strength", "Holz-Bump-Stärke", "Scale the subtle relief of the wood grain", "Skaliert das subtile Relief der Holzmaserung"),
    "wood_aging": ("Wood Aging", "Holzalterung", "Add controlled darkening and roughness", "Fügt kontrollierte Abdunklung und Rauheit hinzu"),
    "light_color": ("Light Color", "Lichtfarbe", "Constrained tinted multiplier for the profile-specific light color", "Begrenzt getönter Multiplikator für die profiltypische Lichtfarbe"),
}

for _name, _values in _MATERIAL_PROPERTIES.items():
    _property_text("material", _name, *_values)


ENGLISH_TEXT = MappingProxyType({key: values[0] for key, values in _TEXT.items()})
GERMAN_TEXT = MappingProxyType({key: values[1] for key, values in _TEXT.items()})
TRANSLATIONS = MappingProxyType({ENGLISH: ENGLISH_TEXT, GERMAN: GERMAN_TEXT})
TRANSLATION_KEYS = frozenset(ENGLISH_TEXT)


def normalize_language(language):
    """Return a supported identifier, defaulting safely to English."""
    return language if language in SUPPORTED_LANGUAGES else DEFAULT_LANGUAGE


def get_language(context=None):
    """Read the one persistent add-on preference without touching scene data."""
    try:
        import bpy

        current_context = context or bpy.context
        preferences = getattr(current_context, "preferences", None)
        addons = getattr(preferences, "addons", None)
        package_name = __package__.split(".", 1)[0]
        addon = addons.get(package_name) if addons is not None else None
        addon_preferences = getattr(addon, "preferences", None)
        value = getattr(addon_preferences, "language", None)
        return normalize_language(value) if value in SUPPORTED_LANGUAGES else _ACTIVE_LANGUAGE
    except (AttributeError, KeyError, RuntimeError):
        return _ACTIVE_LANGUAGE


def set_active_language(language):
    """Mirror the persistent preference for callbacks without preference context."""
    global _ACTIVE_LANGUAGE
    _ACTIVE_LANGUAGE = normalize_language(language)
    return _ACTIVE_LANGUAGE


def translate_from_catalogs(key, language, catalogs, **values):
    """Translate from supplied catalogs with the same controlled fallback."""
    selected_language = normalize_language(language or get_language())
    english = catalogs.get(ENGLISH, {})
    selected = catalogs.get(selected_language, {})
    text = selected.get(key)
    if text is None:
        text = english.get(key, key)
    if not values:
        return text
    try:
        return text.format(**values)
    except (KeyError, ValueError, IndexError):
        return text


def translate(key, language=None, **values):
    """Translate one key with English fallback and non-throwing formatting."""
    return translate_from_catalogs(
        key,
        language or get_language(),
        TRANSLATIONS,
        **values,
    )


tr = translate


def property_key(asset_id, property_name, suffix="label"):
    return f"asset.{asset_id}.parameter.{property_name}.{suffix}"


def asset_label_key(asset_id):
    return f"asset.{asset_id}.label"


def group_key(asset_id, group_identifier):
    specific = f"asset.{asset_id}.group.{group_identifier}"
    return specific if specific in TRANSLATION_KEYS else f"asset.group.{group_identifier}"


def variant_key(asset_id, variant_identifier, suffix="label"):
    return f"asset.{asset_id}.variant.{variant_identifier}.{suffix}"


def log_exception(action, error):
    """Keep technical exception details in Blender's console, not mixed UI text."""
    print(f"BlenderTool {action}: {type(error).__name__}: {error}")


def tag_redraw():
    """Redraw visible Blender areas after an add-on language change."""
    try:
        import bpy

        window_manager = getattr(bpy.context, "window_manager", None)
        for window in getattr(window_manager, "windows", ()):
            for area in getattr(getattr(window, "screen", None), "areas", ()):
                area.tag_redraw()
    except (AttributeError, RuntimeError):
        pass
