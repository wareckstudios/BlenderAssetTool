# Asset-Pipeline-Roadmap

Stand: BlenderTool 0.15.0, Blender 4.5.1 LTS.

Der bereits erfolgreich durchgeführte manuelle Unreal-Importtest der drei
Straßenlaternen bleibt abgeschlossen und ist keine offene Roadmap-Aufgabe.

## 1. Generisches Asset-Framework und Entwicklerdokumentation — abgeschlossen

Ziel
: Die lampenspezifisch gewachsene Architektur in einen registrierungsbasierten,
  dokumentierten Asset-Kern überführen, ohne Geometrie oder Exportvertrag der
  drei vorhandenen Lampen zu verändern.

Abgrenzung
: Kein neuer sichtbarer Asset-Typ, kein LOD, keine Batch-Generierung neuer
  Instanzen und kein Straßensystem.

Voraussetzungen
: Stabile Generatoren, Style-/Materialsystem, nichtdestruktiver FBX-Export,
  Manifeste, FBX-Roundtrip, reproduzierbares ZIP und erfolgreicher manueller
  Unreal-Import der Lampen.

Abschlusskriterien

- zentrale validierende Registry mit drei Lampendefinitionen;
- Generatorvertrag für Generate, Regenerate, Delete, Validierung,
  Komponenten, Exportkomponenten und Cleanup;
- UUID-basierte Ownership- und Rollenmetadaten;
- registry-gesteuerte Parameter-UI, Materialprofil-, Collision-, Merge-,
  Export- und Manifestanbindung;
- isolierter Lifecycle für mehrere Instanzen;
- nicht registriertes Referenztemplate;
- `docs/ADDING_NEW_ASSET.md` und diese Roadmap;
- Registry-, Headless-, Export-, Roundtrip-, Enable/Disable- und
  ZIP-Installationstests;
- Version und Release-ZIP 0.11.0.

Risiken und Ergebnis

- Blender-RNA ist für vollständig dynamische Properties fragil. Gelöst durch
  statische PropertyGroups plus registry-gesteuerte dynamische Registrierung
  und Darstellung.
- Alte Szenen besitzen keine UUIDs. Gelöst durch defensive, lazy Migration
  eindeutig erkannter 0.10-Roots.
- Collection-Umbau hätte Szenen und Tests gefährdet. 0.11 behält deshalb den
  flachen kompatiblen Storage-Adapter und gruppiert logisch über Metadaten.

Status
: Abgeschlossen mit 0.11.0.

## 2. Parkbank als erster strukturell anderer Referenzgenerator — abgeschlossen

Ziel
: Das Framework mit einem Asset prüfen, dessen Komponentenstruktur,
  Proportionen und Materialrollen deutlich von einer Straßenlaterne abweichen.

Abgrenzung
: Eine einzelne Parkbank-Familie mit wenigen sinnvollen Varianten. Kein LOD,
  keine parametrische Platzierung entlang von Wegen, keine Sitzsimulation und
  keine Asset-Bibliotheksverwaltung.

Voraussetzungen

- Schritt 1 abgeschlossen;
- freigegebene Form- und Maßreferenz;
- definierte Rollen für Holz, lackiertes Metall und optionale Befestigungen;
- geklärte einfache Collision-Formen und Unreal-Pivot.

Konkrete Abschlusskriterien

- lokale `AssetDefinition` ohne neuen Asset-ID-Fallblock im gemeinsamen Kern;
- mindestens zwei konstruktiv nachvollziehbare Varianten;
- Generate/Regenerate/Delete mit mehreren unabhängigen Instanzen;
- Style-Presets beeinflussen Geometrie über Werte, nicht Preset-Namen;
- getrennte, wiederverwendete Materialrollen und Material-Tuning;
- Komponenten- und Merge-Export, UCX und Manifest;
- Defaultmaß-, Slot-, Pivot-, Transform-, Export- und Roundtrip-Regressionen;
- Aufnahme in Entwicklerdokumentation und Releasepipeline.

Risiken und Ergebnis

- Holz benötigt eine neue semantische Materialrolle und ein Profil, darf aber
  das aktuelle Materialsystem nicht umgehen.
- Sitzfläche und Beine erzeugen andere Collision-Gruppen als Lampen; der lokale
  Strategiehook muss dies ohne Namenssuche ausdrücken.
- Referenzdetails können das Polygonbudget unnötig erhöhen.

Ergebnis

- `park_bench` ist als lokale Definition mit `slatted_back` und `backless`
  registriert; gemeinsame Module enthalten keinen Asset-ID-Fallblock.
- Style-Entscheidungen werden ausschließlich aus `StyleConfig`-Werten
  aufgelöst; der Namensunabhängigkeitstest ist grün.
- `WOOD`, `PAINTED_METAL` und `FASTENER` sind profilisoliert implementiert;
  Lampenprofile und Lampengeometrie blieben unverändert.
- rollenbasierte UCX-Boxen, Komponenten-/Merge-FBX, Manifest und
  Vier-Asset-Roundtrip sind abgedeckt.
- evaluierte Slatted-Back-Budgets liegen nach der integrierten
  Seitenrahmen-Überarbeitung je nach Style bei 1.528 bis 5.088 Vertices und
  damit unter den gesetzten Zielen.

Status
: Abgeschlossen mit 0.12.0.

## 3. Mülltonne als weiterer Architekturtest — abgeschlossen

Ziel
: Mit einem kompakten, hohlen beziehungsweise mehrteiligen Asset prüfen, ob
  Registry, Varianten, Deckel-/Behälterkomponenten und Collision ohne
  Sonderlogik im Kern skalieren.

Abgrenzung
: Keine Deckelanimation, Physiksimulation, Verschmutzungs- oder Füllzustände.

Voraussetzungen

- Parkbank abgeschlossen und ausgewertet;
- belegter zusätzlicher Architekturtest, nicht bloß weiterer Inhalt;
- freigegebene Maße und Materialrollen.

Konkrete Abschlusskriterien

- Integration über denselben Definitions- und Lifecyclevertrag;
- mindestens eine geschlossene, Unreal-taugliche Collision-Lösung;
- korrekte Behandlung hohler beziehungsweise überlappender Komponenten;
- keine neuen asset-spezifischen Verzweigungen in UI, Lifecycle oder Export;
- vollständige Headless- und Exporttests.

Mögliche Risiken

- Innen-/Außenflächen können Normalen-, Manifold- oder Merge-Probleme zeigen.
- Eine bewegliche Deckelkomponente könnte vorschnell Animationsanforderungen in
  den Scope ziehen.

Ergebnis

- `public_trash_can` ist als lokale Definition mit `flared_open_top`
  registriert; die optionale zweite Variante wurde nicht künstlich ergänzt.
- Radial wiederholte Lamellen liegen in zwei semantischen Meshkomponenten,
  nicht in Einzelobjekten; der hohle Liner besitzt geprüfte Innen- und
  Außennormalen.
- Alle sichtbaren Komponenten sind geschlossen manifold, während die
  Baugruppe über einen annularen Top-Ring tatsächlich offen bleibt.
- Vorhandene Materialrollen werden profilisoliert wiederverwendet; Lampen- und
  Parkbankprofile blieben unverändert.
- Eine lokale geschlossene Zylinder-UCX, Komponenten-/Merge-FBX, Manifest und
  Fünf-Asset-Roundtrip sind abgedeckt.
- Die gemessenen evaluierten Defaultbudgets liegen je nach Style zwischen
  1.728 und 6.368 Vertices und damit unter allen Zielwerten.
- Der einzige gemeinsame Kernumbau ist das öffentliche Bereitstellen des
  vorhandenen generischen Zylinder-Collision-Builders; es gibt keinen
  Mülltonnen-Fallblock.

Status
: Abgeschlossen mit 0.13.0. Nächster Hauptschritt ist das generische hybride
  LOD-System.

## 4. Generisches hybrides LOD-System — abgeschlossen

Ziel
: Ein gemeinsames LOD-Modell, das generator-native vereinfachte Geometrie und
  kontrollierte automatische Reduktion kombinieren kann.

Abgrenzung
: Kein beliebiger One-click-Decimate-Workflow ohne Qualitätsvertrag. Keine
  Unreal-HLOD-, Nanite- oder Streaming-Integration in dieser Phase.

Voraussetzungen

- mindestens zwei strukturell verschiedene produktive Asset-Typen;
- stabile Komponentenrollen und Exportmetadaten;
- messbare Triangle-/Silhouettenziele pro LOD;
- geklärte Unreal-Namens- und Importkonventionen.

Konkrete Abschlusskriterien

- generische LOD-Definition mit unterstützten Stufen und Strategie pro Asset;
- optionale native Generator-Hooks plus geprüfter gemeinsamer Fallback;
- deterministische Namen, Material-Slots, Pivots und Bounds über alle Stufen;
- Collision bleibt unabhängig von visuellen LODs;
- FBX-/Manifestausgabe dokumentiert jede Stufe;
- Silhouetten-, Polygonbudget-, Cleanup- und Roundtrip-Tests;
- bestehende Exporte ohne aktiviertes LOD bleiben byte-/verhaltenskompatibel,
  soweit FBX-Exporter und Metadaten dies zulassen.

Mögliche Risiken

- automatische Reduktion kann kleine Teile, Normalen und Materialgrenzen
  beschädigen;
- Modifier-Auswertung und Merge-Reihenfolge können nicht kommutativ sein;
- LOD-Namensregeln müssen exakt zur Unreal-Importpipeline passen.

Ergebnis

- Das immutable Modell in `lod/model.py` validiert `LOD0` bis `LOD3`,
  `AUTO`/`NATIVE`/`FALLBACK`, relative und absolute Budgets, drei
  Qualitätsprofile, Cleanup sowie Protected-/Allowed-Rollen.
- LOD0 bleibt der unveränderte produktive Pfad. `BaseGenerator` bietet
  rückwärtskompatible optionale Hooks; `ParkBenchGenerator` implementiert
  native LOD1–LOD3 über reduzierte Profil-/Kurven-/Bevelauflösung und das
  kontrollierte Weglassen kleiner Details.
- Generatoren ohne Hook verwenden den gemeinsamen Copy/Evaluate/Decimate-
  Fallback. Kleine, geschützte und Multi-Material-Komponenten werden nicht
  blind reduziert; kritische Qualitätsverletzungen verhindern die Übernahme.
- `lod/quality.py` prüft Triangles, Budget, sechs geometrische
  Silhouettenansichten, Bounds, Pivot, Transformationen, Materialslots,
  Koordinaten, Normalen, Degenerates, lose und Non-Manifold-Geometrie.
- Persistente LODs werden transaktional und idempotent ersetzt. Regenerate und
  Delete räumen sie über dieselbe Instanz-UUID auf; Material Tuning teilt
  Materialien ohne Geometriemutation.
- LOD0 behält `SM_Asset.fbx`; zusätzliche Stufen werden reproduzierbar als
  `SM_Asset_LOD1.fbx` bis `SM_Asset_LOD3.fbx` exportiert. Selected, All sowie
  Merge an/aus verwenden dieselbe Benennung.
- UCX wird ausschließlich aus LOD0 erzeugt und einmal in der Basisdatei
  exportiert. Das additive Manifest dokumentiert jede Stufe und ihre
  Collision-Zuordnung.
- Headless-Tests decken native und Fallback-Geometrie, alle Stufen,
  Qualitätsfehler, Cleanup/Idempotenz, alle Exportmodi sowie einen echten
  Blender-FBX-Reimport ab. Die verbleibende Unreal-Sichtprüfung ist in
  `docs/LOD_SYSTEM.md` beschrieben.

Status
: Abgeschlossen. Vor der Batch-Generierung folgt die eigenständige
  Stabilisierung und Lokalisierung der Benutzeroberfläche.

## 5. Stabilisierung, generische Exportbegriffe und zweisprachige UI — abgeschlossen

Ziel
: Eine konsistente, demonstrierbare Oberfläche mit Englisch als Standardsprache,
  optionalem Deutsch und asset-neutralen Begriffen in allen gemeinsamen
  Generator-, LOD-, Material- und Exportbereichen bereitstellen.

Abgrenzung
: Keine neuen Assets, Geometrie-, Material-, LOD-, Collision-, Pivot-, Achsen-,
  Skalierungs- oder Manifestverträge. Keine Batch-Generierung und keine
  vorgezogene öffentliche Release-Automatisierung.

Konkrete Abschlusskriterien

- zentrale, vollständige ENGLISH/GERMAN-Übersetzungsressource mit sicherem
  englischem Fallback;
- persistente Sprache in genau einer `AddonPreferences`-Property;
- kompaktes Sprachmenü im Hauptpanel und sofortige Aktualisierung ohne
  Add-on-Neuregistrierung oder Verlust gespeicherter Scene-Werte;
- lokalisierte Panel-/Operator-Metadaten, Property-Namen, Tooltips, Enumtexte,
  Status- und Reportmeldungen;
- `Selected Asset` beziehungsweise `Ausgewähltes Asset` im generischen Export;
- keine veralteten Lampenbegriffe in gemeinsamen Exportkomponenten, während
  stabile interne Operator- und Property-Identifier erhalten bleiben;
- nachgewiesen sprachunabhängige Asset-IDs, Namen, Rollen, Materialslots,
  LOD-Stufen, Exportdateinamen sowie Manifest-Schlüssel und -werte;
- vollständige Generator-, Material-, LOD-, Collision-, Export-, Roundtrip-,
  Cleanup-, Enable/Disable/Re-enable- und isolierte Installationstests;
- englische README, aktualisierte Testdokumentation und Release Notes.

Ergebnis

- `utils/localization.py` verwaltet die kanonischen englischen Texte und alle
  deutschen Übersetzungen über stabile Schlüssel.
- RNA-Metadaten werden bei Sprachwechsel in-place mit identischen technischen
  Property-Identifiern neu gebunden; gespeicherte Werte bleiben erhalten.
- Panel- und Operator-Metadaten werden ohne Unregister/Register aktualisiert.
- Generische Exporttexte und Meldungen verwenden ausschließlich Asset-Begriffe.
- Headless-Sprachtests vergleichen Settings, Registrydaten, Objekt-/LOD-Rollen,
  Materialslots, Dateinamen und Manifestdaten vor und nach dem Sprachwechsel.

Status
: Abgeschlossen mit 0.14.0.

## 6. Batch-Generierung, Validierung und Release-Ablauf vervollständigen — abgeschlossen

Ziel
: Viele definierte Instanzen reproduzierbar erzeugen, prüfen, exportieren und
  als Releasekandidaten auditieren.

Abgrenzung
: Zunächst lokale Blender-Batches. Keine verteilte Renderfarm, kein externer
  Asset-Store und keine automatische Veröffentlichung in ein Unreal-Projekt.

Voraussetzungen

- stabiler Lifecycle für mehrere Instanzen;
- LOD-Vertrag abgeschlossen oder bewusst optional;
- maschinenlesbare Validierungsresultate;
- definierte Naming- und Überschreibregeln.

Konkrete Abschlusskriterien

- deklarative Batcheingabe mit Asset-ID, Variante, Preset, Parametern und
  Transform;
- Vorabvalidierung ohne halbfertige Szenenzustände;
- transaktionale Erzeugung und verständliche Fehler je Eintrag;
- Batchexport ohne Dateikollisionen und mit zusammenfassendem Manifest;
- Headless-Kommando für CI;
- reproduzierbares ZIP, isolierter Installtest und Releasebericht aus einem
  dokumentierten Ablauf;
- optionale Capabilities `batch_generation` und `lod` nur bei realer
  Unterstützung.

Mögliche Risiken

- Blender-Operator-Kontext, Speicherverbrauch und lange Transaktionen;
- unklare Semantik bei teilweisem Batchfehler;
- Dateinamenskollisionen zwischen Varianten und Instanzen.

Ergebnis

- Das versionierte Schema in `batch/validation.py` plant alle finalen Pfade und
  validiert IDs, Registry, Capabilities, Varianten, Presets, kontrollierte
  Parameter, Transforms, LOD, Collision und Overwrite ohne Szenenmutation.
- `batch/service.py` verwendet die vorhandenen Generator-, Lifecycle-, LOD-,
  Collision- und FBX-Verträge in einer temporären Szene. Blender-Daten und
  Dateien werden bei Fehlern atomar zurückgerollt.
- `ERROR` und backup-gesichertes `REPLACE`, deterministische FBX-/JSON-Ausgaben,
  Batchmanifest, Laufzeitreport und stabile Exit Codes sind automatisiert
  getestet.
- Der Build-Week-Batch läuft headless mit mehreren Assetfamilien, Collision,
  optionalem LOD und identischen technischen Ergebnissen unter ENGLISH/GERMAN.
- `tools/build_release_candidate.py` prüft die vollständige Suite, zwei
  byteidentische ZIPs und exakt eines davon in einem isolierten installierten
  Add-on-Profil, einschließlich Batchservice.

Status
: Abgeschlossen mit 0.15.0. Die gemeinsame Asset-Pipeline von Registry und
  Lifecycle über Material, Collision, LOD, Export, Lokalisierung, Batch und
  lokalem Releaseaudit ist vollständig. Abschnitt 7 bleibt ein fortlaufender
  Integrationsleitfaden für künftige Assets, kein offener Kernvertrag.

## 7. Fortlaufende Integration weiterer Assets

Ziel
: Weitere Straßenmöbel, Brunnen, Straßenelemente und später Fahrzeuge anhand
  des stabilen Frameworkvertrags ergänzen.

Abgrenzung
: Jeder Asset-Typ erhält einen eigenen fachlichen Scope. Neue gemeinsame
  Abstraktionen werden nur nach mindestens zwei realen Anwendungsfällen in den
  Kern aufgenommen.

Voraussetzungen

- Checkliste aus `docs/ADDING_NEW_ASSET.md` wird pro Asset verwendet;
- Referenzen, Lizenz, Maße, Zielplattform und Polygonbudget sind geklärt;
- benötigte Material-/Collision-/Exportfähigkeiten existieren oder werden als
  eigener Frameworkschritt geplant.

Konkrete Abschlusskriterien je Asset

- lokale Definition und Generator ohne direkte Generator-zu-Generator-
  Abhängigkeit;
- vollständiger Lifecycle mit mehreren Instanzen;
- geprüfte Styles, Materialien, Collision, Merge, Export und Manifest;
- Headless-, Roundtrip- und Releasepipeline grün;
- Dokumentation und bekannte Grenzen aktualisiert.

Mögliche Risiken

- schleichende Sonderfälle im gemeinsamen Kern;
- uneinheitliche Komponenten- und Materialrollen;
- fehlende Budgets für Geometrie, Texturen und Testlaufzeit;
- Fahrzeuge können Animation, Skelette und komplexere Collision erfordern und
  brauchen daher möglicherweise einen eigenen vorgelagerten Architekturstep.
