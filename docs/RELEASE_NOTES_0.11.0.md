# BlenderTool 0.11.0

## Neu

- generisches, validierendes Asset-Modell und zentrale Registry;
- vollständiger gemeinsamer Generator-Lifecycle;
- UUID-basierte Ownership- und Rollenmetadaten;
- registry-gesteuerte Parameter-UI und dynamische PropertyGroup-Anbindung;
- lokale Collision-, Merge-, Export- und Manifestbeschreibung pro Asset;
- generische Operatoren für zukünftige Asset-Typen;
- defensiver Metadaten-Upgradepfad für 0.10-Szenen;
- nicht registriertes Generator-/Definitions-Template;
- Entwickleranleitung und Asset-Pipeline-Roadmap;
- neuer Headless-Test für Registry, Reload, Metadaten, mehrere Instanzen,
  isoliertes Regenerate/Delete und temporäres Cleanup.

## Migriert

- Classic Street Lamp;
- Bad Street Lamp;
- Rich Street Lamp.

Die drei Geometriegeneratoren bauen unverändert ihre bisherigen Komponenten,
werden aber über `AssetDefinition` und `BaseGenerator.generate()` ausgeführt.
Bestehende Operator-IDs bleiben erhalten.

## Kompatibilität

Defaultmaße, Style-Presets, Materialrollen, Material-Tuning, Objekt- und
Materialnamen, Pivots, Transformationen, Merge, UCX, FBX-Ausgabe und die
bisherigen Manifestfelder bleiben kompatibel. Neue Manifestfelder und Custom
Properties ergänzen den Vertrag. Der flache Collection-Storage aus 0.10 bleibt
erhalten.

## Nicht enthalten

Kein Parkbankgenerator, kein Straßensystem, kein LOD-System, keine neue
Collisionart und keine direkte Unreal-Anbindung.
