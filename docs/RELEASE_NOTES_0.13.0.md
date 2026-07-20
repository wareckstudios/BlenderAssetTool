# BlenderTool 0.13.0

BlenderTool 0.13.0 ergänzt `public_trash_can` als kompakten, radialen und
hohlen Architekturtest des registrierungsbasierten Asset-Frameworks.

## Neu

- registriertes Asset **Public Trash Can** in der Kategorie Street Furniture;
- Defaultvariante `flared_open_top` mit radialem Lamellenkörper, geneigten
  oberen Streben, Ringbändern, Sockel, freier Öffnung und dunklem Liner;
- zentrale, validierte Maße für Durchmesser, Öffnung, Lamellen, Ringe,
  Aufweitung und Innenbehälter;
- alle drei wertbasiert aufgelösten Styles mit geprüften Vertexbudgets;
- semantische Komponentenrollen ohne Einzelobjekt pro Lamelle;
- profilisolierte Wiederverwendung vorhandener Rollen `PAINTED_METAL`,
  `METAL_DECORATIVE` und `METAL_PRIMARY`;
- eine lokale geschlossene, konvexe Zylinder-UCX;
- Komponenten- und Merge-FBX als `SM_PublicTrashCan` mit erweitertem
  Parameter-Manifest;
- Open-Top-Prüfung im generischen FBX-Roundtrip;
- dedizierter Headless-Test und isolierter ZIP-Installationssmoke für das neue
  Asset.

## Generische Frameworkerweiterung

Der bereits intern verwendete Builder für geschlossene facettierte
Zylinder-Collision wurde als validierter öffentlicher
`cylinder_geometry()`-Helfer verfügbar gemacht. Damit können beliebige lokale
Collision-Strategien radiale Primitive erzeugen, analog zum vorhandenen
öffentlichen Box-Helfer. Es gibt keine Asset-ID-Verzweigung im Collision-Kern.

UI, Lifecycle, Material-Tuning, Merge, FBX und Manifest benötigten keine
assetspezifische Sonderlogik. Die neue Asset-Definition nutzt deren vorhandene
Registry- und Hook-Verträge unverändert.

## Kompatibilität

- Blender 4.5.1 LTS;
- Lampen- und Parkbankgeometrie, Defaults, Materialprofile und Exportnamen
  bleiben unverändert;
- bestehende Manifestfelder und öffentlichen Lampenoperator-IDs bleiben
  erhalten;
- `bl_info` bleibt vollständig statisch und per `ast.literal_eval` lesbar;
- das Referenzbild ist nicht im Releasepaket enthalten.

## Bewusste Grenzen

- nur die vollständig ausgearbeitete Variante `flared_open_top`; eine künstlich
  abweichende zweite Variante wurde nicht ergänzt;
- Simple Collision benötigt weiterhin Merge Components;
- kein Deckel, keine Animation, Physik, Füllstände, Verschmutzung, LOD,
  Assetbibliothek oder direkter Unreal-Import.
