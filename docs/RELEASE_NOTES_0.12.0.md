# BlenderTool 0.12.0

BlenderTool 0.12.0 ergänzt die Parkbank als ersten strukturell anderen
Referenzgenerator des registrierungsbasierten Asset-Frameworks.

## Neu

- registriertes Asset `park_bench` in der Kategorie Street Furniture;
- Varianten `slatted_back` und `backless`;
- zentrale Parkbankparameter mit variantenabhängiger UI-Sichtbarkeit;
- explizite Komponentenrollen für Latten, integrierte Seitenrahmen und
  Befestigungen;
- überarbeitete Slatted-Back-Seitenrahmen mit gerundetem Vorderbein,
  durchlaufender Armlehne und dahinterliegender Rückenstütze;
- wertbasierte Style-Abstufung von reduzierten Rundprofilen bis zum feineren
  Profil mit kontrolliertem Zierbogen;
- Materialrollen `WOOD`, `PAINTED_METAL` und `FASTENER`;
- prozedurale Holzmaserung und separates Holztuning ohne Bildtexturen;
- lokale, rollenbasierte UCX-Strategie;
- Komponenten- und Merge-Export als `SM_ParkBench`;
- erweiterte Manifeste mit Parametern, Rollen, Slots, Pivot und exportierten
  Objekten;
- dedizierter Parkbanktest und FBX-Roundtrip für vier Assets.

## Generische Frameworkerweiterungen

- `ParameterDefinition.visible_in_variants` für registry-gesteuerte UI-Felder;
- generische Variantenwahl für Definitionen mit mehreren Varianten;
- explizite Komponentenrollen in `BaseGenerator.tag_generated_object()`;
- profilweise Materialrollenmengen, sodass neue Rollen alte Profile nicht
  verändern;
- validierte Parametersnapshots auf Instanz-Roots und im JSON-Manifest;
- öffentliche Box-/Bounds-Helfer für lokale Collision-Strategien.

Diese Erweiterungen enthalten keine Parkbank-ID-Verzweigung. Die Definition
und konstruktiven Entscheidungen bleiben im lokalen Assetmodul.

## Kompatibilität

- Blender 4.5.1 LTS;
- Lampengeometrie, Standardwerte, Materialprofile und Unreal-Exportnamen sind
  unverändert;
- bestehende Manifestfelder bleiben erhalten;
- öffentliche Lampenoperator-IDs bleiben registriert;
- `bl_info` bleibt vollständig mit `ast.literal_eval` lesbar.

## Bewusste Grenzen

- Simple Collision benötigt weiterhin Merge Components;
- kein LOD, keine Weg-/Spline-Platzierung, Animation, Gameplay-Interaktion,
  Assetbibliothek oder direkter Unreal-Import;
- Befestigungen und dekorative Zierbögen besitzen bewusst keine eigene
  Collision; die Armlehne wird von der vereinfachten Seitenrahmen-Box erfasst.
