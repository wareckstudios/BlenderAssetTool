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

## 8. Modulares Straßensystem — phasenweise Umsetzung

Ziel
: Ein zusammenhängendes, modular kombinierbares Straßensystem entwickeln, mit
  dem einfache Straßennetze reproduzierbar erzeugt, angepasst und nach Unreal
  Engine exportiert werden können.

Abgrenzung
: In der ersten Ausbaustufe werden ausschließlich vier grundlegende
  Straßenelemente umgesetzt: gerades Straßenstück, Kurve, Kreuzung und Brücke.
  Keine automatische Straßennetzplanung, keine Splines über mehrere Module,
  keine frei wählbaren Kurvenwinkel, keine Ampellogik, keine Verkehrszeichen als
  eigenes System, keine Fahrzeuge, keine Fahrspur-KI, keine Verkehrssimulation
  und kein Unreal-Landscape-Spline-System.

Die Umsetzung erfolgt bewusst in fünf getrennten, aufeinander aufbauenden
Phasen. Jede Phase muss einen stabilen, commit-fähigen Repository-Stand ergeben.
Kurve, Kreuzung und Brücke dürfen erst auf der gemeinsamen Straßeninfrastruktur
aufbauen, nachdem der Referenzgenerator `road_straight` einschließlich seiner
Anschluss-, LOD-, Collision-, Export- und Testverträge stabil ist.

### Verbindliche Entscheidungen für die erste Version

- Es gibt ein zentrales zweispuriges Standardprofil mit einer Fahrspur je
  Richtung.
- Fahrbahnbreite, Fahrspuranzahl, Fahrspurbreite, Fahrbahnhöhe,
  Gehwegbreite, Gehweghöhe, Bordsteinhöhe, Bordsteinbreite,
  Markierungsbreite und Modulraster werden zentral definiert.
- Diese Kernmaße sind in der ersten Version nicht frei pro Instanz veränderbar.
- Die Länge von `road_straight` ist kontrolliert anpassbar und wird auf dem
  Modulraster validiert beziehungsweise quantisiert.
- Die Kurve verwendet einen festen Standardwinkel von 90 Grad und einen zentral
  definierten Radius.
- Straßenmarkierungen beschränken sich zunächst auf eine einfache gestrichelte
  Mittellinie. Keine Fahrbahnrandlinien, Zebrastreifen, Haltelinien,
  Richtungspfeile oder Sperrflächen.
- Anschlusskompatibilität wird über strukturierte Profil-IDs sowie explizite
  Anschlusspositionen und -richtungen beschrieben. Unterschiedliche
  Profil-IDs gelten nicht automatisch als vollständig kompatibel.
- `Sidewalks On, Curbs On`: regulärer erhöhter Gehweg mit zentral definiertem
  Bordsteinprofil.
- `Sidewalks On, Curbs Off`: Gehwegfläche ohne separate Bordsteinkomponente;
  der Übergang wird geschlossen und ohne bordsteinähnliche Restgeometrie
  erzeugt.
- `Sidewalks Off, Curbs On` ist ungültig. Die UI und Validierung müssen die
  Kombination eindeutig ablehnen oder `Curbs` kontrolliert auf `Off` setzen.
- `Sidewalks Off, Curbs Off`: reine, seitlich und unten sauber geschlossene
  Fahrbahn.
- Die Brücke unterstützt die Seitenvarianten `NONE` und `NARROW_SIDEWALK`.
  Die vollständige Anschlusskompatibilität der Randprofile muss über eine
  dokumentierte Kompatibilitätsmatrix eindeutig beschrieben werden. Die
  Fahrbahnanschlüsse bleiben immer gemäß zentralem Straßenvertrag definiert.
- Collision bleibt vollständig unabhängig von visuellen LOD-Stufen.
- Der öffentliche Release `0.16.0` wird erst erzeugt, wenn alle fünf Phasen und
  der echte manuelle Unreal-Verbundtest abgeschlossen sind. Zwischenphasen
  dürfen als getrennte Commits umgesetzt werden, werden aber nicht als
  vollständiges Straßensystem veröffentlicht.

### Gemeinsame Gesamtvoraussetzungen

- das generische Asset-Framework und der vollständige Lifecycle sind stabil;
- Batch-, LOD-, Collision-, Export- und Releasepipeline sind abgeschlossen;
- bestehende Generatoren und Exporte bleiben regressionsfrei;
- neue gemeinsame Abstraktionen werden nur eingeführt, wenn sie als
  Straßenvertrag beziehungsweise allgemeingültige Erweiterung begründet und
  getestet sind;
- alle Straßenmodule verwenden dieselben zentralen Kernmaße, Achsen-, Pivot-,
  Rollen-, Material- und Exportverträge.

## 8.1 Straßenvertrag und gerades Referenzmodul — abgeschlossen

Ziel
: Die vollständige gemeinsame Straßenbasis schaffen und `road_straight` als
  produktionsreifen Referenzgenerator implementieren. Diese Phase entscheidet
  die verbindlichen Verträge, auf denen alle weiteren Straßenmodule aufbauen.

Umfang

- vollständige Repository- und Architekturprüfung;
- zentraler Straßenquerschnitt ohne lokale Maßkopien;
- dokumentierte Profil-IDs und Kompatibilitätsregeln;
- strukturierte Anschlussdaten mit Position, Richtung und Profil-ID;
- verbindliches Modulraster;
- lokale Achsen- und Pivot-Konvention;
- gemeinsame Komponenten- und Materialrollen;
- wiederverwendbare Geometrie-Helfer für lineare Straßenprofile;
- `road_straight` mit rastergebundener Längenanpassung;
- Straßenmarkierungen `On`/`Off`;
- `Sidewalks` und `Curbs` gemäß den verbindlichen Kombinationen;
- Ownership, Regenerate und Cleanup für mehrere unabhängige Instanzen;
- Material-, Collision-, LOD-, Batch-, Export- und Manifestintegration;
- vollständige strukturelle, geometrische, Lifecycle-, Export- und
  Roundtrip-Tests für die Gerade;
- technische Grunddokumentation des Straßensystems.

Konkrete Abschlusskriterien

- `road_straight` ist registriert und unterstützt den vollständigen bestehenden
  Asset-Lifecycle;
- ein zentraler, dokumentierter Straßenvertrag enthält mindestens
  Fahrbahnmaße, Gehweg- und Bordsteinmaße, Modulraster, Achsen, Pivot,
  Markierungsabstand, Material-Slot-Reihenfolge und numerische Toleranzen;
- die Profil-ID beschreibt die aktive Sidewalk-/Curb-Konfiguration eindeutig;
- beide Anschlüsse sind strukturiert in Generator, Manifest und Tests
  verfügbar;
- der Pivot liegt exakt im Zentrum der Anfangsanschlusskante und die Länge
  wächst ausschließlich in lokaler Vorwärtsrichtung;
- alle Kernmaße stammen aus einer zentralen Quelle und werden nicht als
  abweichende Magic Numbers im Generator kopiert;
- alle unterstützten Sidewalk-/Curb-Kombinationen erzeugen geschlossene,
  deterministische Geometrie ohne verwaiste Komponenten oder Collision;
- `Sidewalks Off, Curbs On` wird kontrolliert verhindert;
- die gestrichelte Mittellinie ist reproduzierbar, folgt der Straßenrichtung
  und verursacht kein Z-Fighting;
- Collision ist geschlossen, angemessen vereinfacht, rollenbasiert benannt und
  unabhängig von LOD;
- alle LOD-Stufen behalten Pivot, Fahrbahnhöhe, Anschlusspositionen,
  Anschlussbreite und Material-Slot-Reihenfolge;
- Komponenten- und Merge-FBX, Manifest, Batch und Roundtrip funktionieren;
- mehrere Geraden können ohne Lücke, Höhenversatz, Naming-, Ownership- oder
  Cleanup-Konflikt auf dem Raster zusammengesetzt werden;
- bestehende Assets und Exportpfade bleiben regressionsfrei;
- die Roadmap markiert nur Phase 8.1, nicht das gesamte Straßensystem, als
  abgeschlossen.

Tests

- Registrierung, Generate, Regenerate, Delete und isolierte Instanzen;
- zentrale Maße, Pivot, Raster, Bounds und beide Anschlussdaten;
- alle unterstützten Sidewalk-/Curb-/Markierungszustände;
- Normalen, Manifold-Zustand, Degenerates, doppelte Flächen und Z-Fighting;
- deterministische Namen, Rollen, Material-Slots und Profile;
- Collision-Bounds, Namen, Duplikatfreiheit und LOD-Unabhängigkeit;
- LOD-Pivots, Anschlusskanten, Polygonbudgets und Material-Slots;
- Batch, Komponentenexport, Merge-Export, FBX, Manifest und Roundtrip;
- Quellszenen-Unverändertheit und Cleanup temporärer Exportobjekte;
- Regressionen aller bestehenden Assetfamilien.

Mögliche Risiken

- eine zu allgemeine Straßenabstraktion könnte vor den realen Anforderungen
  von Kurve und Kreuzung überentwickelt werden;
- automatische LOD-Reduktion darf Anschlusskanten nicht verändern;
- Längenquantisierung und Markierungsverteilung müssen auch bei kurzen Modulen
  deterministisch bleiben;
- Sidewalk-/Curb-Umschaltungen dürfen keine alten Komponenten oder
  Collision-Objekte zurücklassen.

Status
: Abgeschlossen auf der unveränderten öffentlichen Entwicklungsversion 0.15.0.

## 8.2 Straßenkurve — abgeschlossen

Ziel
: `road_curve` auf Basis des in Phase 8.1 stabilisierten Straßenvertrags
  implementieren, ohne einen zweiten Querschnitts- oder Exportpfad zu erzeugen.

Voraussetzungen

- Phase 8.1 ist vollständig implementiert und getestet;
- Straßenvertrag, Profil-IDs, Anschlussdaten, Modulraster, Pivotkonvention,
  Materialrollen und geschützte LOD-Anschlusszonen sind stabil;
- mindestens zwei zusammengesetzte Geraden wurden in Blender ohne Lücke oder
  Höhenversatz geprüft.

Umfang

- 90-Grad-Kurve mit zentral definiertem Radius;
- identisches Anschlussprofil an beiden Enden;
- exakte Anschlussrichtungen und Rasterkompatibilität;
- gleichbleibender Straßenquerschnitt entlang des gesamten Bogens;
- Sidewalks, Curbs und Markierungen entsprechend den Profilregeln;
- wiederverwendbare bogenbasierte Geometrie-Helfer;
- kontrollierte Segmentierung und native beziehungsweise geschützte LODs;
- Collision, Komponenten- und Merge-Export, Manifest und Batch;
- vollständige Kurven-, Anschluss- und Geometrietests.

Konkrete Abschlusskriterien

- `road_curve` verwendet dieselbe zentrale Profil- und Maßquelle wie
  `road_straight`;
- Kurvenwinkel und Radius sind verbindlich dokumentiert und getestet;
- beide Anschlussquerschnitte sind geometrisch und semantisch identisch zum
  passenden Geradenprofil;
- Innen- und Außenradius besitzen keine Selbstüberschneidungen, offenen Flächen
  oder sichtbaren Knicke an den Anschlüssen;
- Straßenbreite und Fahrbahnhöhe bleiben entlang des Bogens innerhalb enger,
  begründeter Toleranzen konstant;
- Markierungen folgen als saubere Kurvengeometrie dem Fahrbahnverlauf und
  bestehen nicht aus grob gedrehten Einzelrechtecken;
- LODs verändern weder Anschlusskanten noch Rasterposition;
- Collision folgt dem befahrbaren Verlauf mit kontrollierter Komplexität;
- Gerade-an-Kurve-Verbindungen wurden in Blender numerisch und visuell geprüft;
- alle bestehenden Geraden- und Assettests bleiben grün.

Mögliche Risiken

- unterschiedliche Segmentierung zwischen Fahrbahn, Gehweg, Bordstein und
  Markierung kann überlappende oder degenerierte Flächen erzeugen;
- der Innenradius kann bei breiten Profilen zu ungültiger Geometrie führen;
- automatische Reduktion kann Tangenten und Anschlusskanten sichtbar
  beschädigen.

Status
: Abgeschlossen auf der unveränderten öffentlichen Entwicklungsversion 0.15.0.
  Implementiert sind die kanonische analytische 90-Grad-Rechtskurve mit 16 m
  Mittellinienradius, drei unveränderten V1-Profil-IDs, distanzphasengleichen
  Bogenmarkierungen, 32/20/12/6 Segmenten für LOD0–LOD3, maximal 18 konvexen
  UCX-Körpern sowie Gerade-Kurve-Gerade-Batch, FBX-Roundtrip und isolierter
  Lifecycle. Die Kreuzung ist inzwischen in Phase 8.3 abgeschlossen; die
  Brücke bleibt ausdrücklich offen.

## 8.3 Vier-Wege-Kreuzung — abgeschlossen

Ziel
: `road_intersection` als zusammenhängende, rotationssymmetrische
  Vier-Wege-Kreuzung mit vier vollständig gleichartigen Anschlüssen umsetzen.

Voraussetzungen

- Phasen 8.1 und 8.2 sind abgeschlossen;
- zentrale Straßenprofile und Anschlussvergleiche sind durch Gerade und Kurve
  praktisch bestätigt;
- Regeln für Markierungsunterbrechungen und Gehwegecken sind dokumentiert.

Umfang

- zusammenhängende zentrale Kreuzungsfläche;
- vier gleich lange, geometrisch identische Straßenarme;
- Pivot exakt im geometrischen Zentrum;
- rotationssymmetrischer Fahrbahn-, Gehweg- und Bordsteinaufbau;
- kontrollierte Eckgeometrie für alle unterstützten Profile;
- reale einfache Markierungsführung ohne weißen Innenrahmen;
- Collision, LOD, Batch, Export, Manifest und vollständige Symmetrietests.

Konkrete Abschlusskriterien

- alle vier Anschlüsse besitzen dieselben Maße, Profil-IDs und Abstände zum
  Zentrum;
- gegenüberliegende Anschlüsse sind exakt kollinear;
- eine Rotation um 90 Grad bildet die Kreuzung innerhalb der definierten
  Toleranzen auf sich selbst ab;
- die Kreuzungsmitte besteht aus einer bereinigten Fläche und nicht aus vier
  unbereinigten überlappenden Geraden;
- keine offenen, doppelten oder überlappenden Flächen im Zentrum;
- Gehweg- und Bordsteinecken sind gleichartig und frei von Restdreiecken,
  Doppelbordsteinen oder Selbstüberschneidungen;
- Markierungen erzeugen keinen geschlossenen weißen Rahmen im Zentrum und
  werden nachvollziehbar unterbrochen oder ausgelassen;
- LODs behalten Zentrum, vier Anschlusspositionen, Fahrbahnhöhe und
  Material-Slots;
- Gerade-an-Kreuzung-Verbindungen wurden an allen vier Seiten in Blender
  geprüft;
- bestehende Geraden- und Kurventests bleiben grün.

Mögliche Risiken

- boolesche oder überlappungsbasierte Abkürzungen können instabile Topologie und
  interne Flächen erzeugen;
- Eckgehwege und Bordsteine vervielfachen Sonderfälle;
- Markierungen können trotz geometrischer Symmetrie optisch unrealistisch
  wirken.

Status
: Abgeschlossen auf der unveränderten öffentlichen Entwicklungsversion 0.15.0.
  Implementiert und abgenommen sind die zusammenhängende orthogonale
  Vier-Wege-Kreuzung mit Mittelpunktpivot, vier 12-m-Connectoren, drei
  identischen V1-Profilen, 2-m-Eckradius, richtungskonsistenter
  Connector-Markierungsphase, 3,5-m-Ausschlusszone, 12/8/4/1 Ecksegmenten,
  9/21 UCX-Körpern, Komponenten-/Merge-/LOD-FBX, echtem Reimport,
  Save/Reload/Regenerate, Phase-8.3-Batch und isoliertem ZIP-Batch/Export.
  Der finale Headless-Render wurde bildlich geprüft. Ein Unreal-Test ist damit
  ausdrücklich nicht behauptet.

## 8.4 Brücke

Ziel
: `road_bridge` mit kompatibler Fahrbahn, eigenständiger Tragstruktur,
  Geländern und einer für Brücken geeigneten Collision- und LOD-Strategie
  implementieren.

Voraussetzungen

- Phasen 8.1 bis 8.3 sind abgeschlossen;
- der flache Straßenanschlussvertrag ist stabil;
- die Kompatibilitätsmatrix für `NONE` und `NARROW_SIDEWALK` ist festgelegt;
- Zielproportionen, Spannweite und Polygonbudgets der Brücke sind dokumentiert.

Umfang

- logisch getrennte Fahrbahn-, Rand-, Tragwerk-, Geländer- und
  Collision-Komponenten;
- gleicher relevanter Fahrbahnquerschnitt und gleiche Fahrbahnhöhe wie bei den
  flachen Straßenmodulen;
- Seitenvariante `NONE` ohne Gehweg oder Bordsteinkante;
- Seitenvariante `NARROW_SIDEWALK` mit zentral definierten schmalen erhöhten
  Gehwegkanten;
- explizite Anschluss- und Profilkompatibilität;
- vereinfachte befahrbare Collision plus sinnvolle seitliche Begrenzung;
- native beziehungsweise kontrollierte Reduktion von Tragwerk und Geländern;
- Komponenten- und Merge-Export, Manifest, Batch und Brückentests.

Konkrete Abschlusskriterien

- Fahrbahn, Tragwerk und Geländer sind über deterministische Rollen getrennt;
- beide Enden besitzen identische Fahrbahnanschlüsse und liegen auf dem
  Modulraster;
- `NONE` hinterlässt keine Restgeometrie aus Gehweg- oder Bordsteinvarianten;
- `NARROW_SIDEWALK` bleibt über die gesamte relevante Brückenlänge konsistent
  und überschneidet sich nicht mit Geländern oder Fahrbahn;
- die Profilkompatibilitätsmatrix nennt eindeutig, an welche flachen
  Straßenprofile die Varianten ohne Übergangsmodul angeschlossen werden dürfen;
- Collision dupliziert nicht unnötig die vollständige visuelle Tragstruktur;
- LODs reduzieren Tragwerk und Geländer, ohne Fahrbahn, Pivot oder
  Anschlussquerschnitt zu verändern;
- Gerade-an-Brücke-Verbindungen wurden mit den jeweils kompatiblen Profilen in
  Blender geprüft;
- alle Tests der Phasen 8.1 bis 8.3 bleiben grün.

Mögliche Risiken

- Seitenvarianten können ohne klare Kompatibilitätsmatrix falsche Erwartungen an
  reguläre Gehweganschlüsse erzeugen;
- Geländer- und Tragwerksdetails können Polygonbudgets sowie automatische LODs
  überlasten;
- komplexe visuelle Brückengeometrie eignet sich nicht als direkte Collision.

Status
: Offen. Beginnt erst nach stabiler Abnahme der Phasen 8.1 bis 8.3.

## 8.5 Gesamtsystem, Beispielbatch, Unreal-Abnahme und Release

Ziel
: Alle vier Straßenmodule als zusammenhängendes System integrieren, gemeinsam
  testen, dokumentieren und als reproduzierbaren BlenderTool-Release
  veröffentlichen.

Voraussetzungen

- Phasen 8.1 bis 8.4 sind einzeln abgeschlossen;
- alle vier Generatoren erfüllen Lifecycle, Geometrie, Collision, LOD, Export
  und Manifestverträge;
- keine bekannten regressiven Fehler in bestehenden Assets;
- Unreal Engine ist für die verbindliche manuelle Endabnahme verfügbar oder
  der Release bleibt ausdrücklich unvollständig.

Umfang

- vollständige UI- und Lokalisierungsprüfung aller Straßenparameter;
- gemeinsamer Beispielbatch mit Geraden, Kurve, Kreuzung und Brücke;
- reproduzierbare modulare Blender-Testszene auf dem Raster;
- kombinierte Komponenten- und Merge-Exporte;
- vollständige Manifest- und Roundtrip-Prüfungen;
- echter manueller Unreal-Import und Zusammenbau mehrerer Module;
- Gesamt-, Installations-, Regression- und Releasepipeline;
- finale Dokumentation und Release Notes;
- reproduzierbares Installations-ZIP für BlenderTool `0.16.0`.

Konkrete Abschlusskriterien

- alle vier Assets sind registriert und in der lokalisierten UI korrekt
  verfügbar;
- ein dokumentierter Batch erzeugt mindestens mehrere Geraden, eine Kurve,
  eine Kreuzung und eine Brücke ohne Ownership- oder Namenskonflikte;
- unterschiedliche Profilkonfigurationen werden nur dort verbunden, wo die
  Kompatibilitätsmatrix dies erlaubt;
- die kombinierte Szene besitzt keine sichtbaren Lücken, Höhenversätze,
  Anschlussüberschneidungen oder falschen Pivots;
- Komponenten- und Merge-FBX, Collision, LOD-Namen, Material-Slots und Manifeste
  sind deterministisch;
- Roundtrip-Tests und Quellszenen-Unverändertheit sind für mehrere gleichzeitig
  vorhandene Straßenmodule nachgewiesen;
- ein echter Unreal-Test bestätigt Gerade-an-Gerade, Gerade-an-Kurve,
  Gerade-an-Kreuzung und Gerade-an-Brücke mit passenden Profilen;
- Collision und LOD-Verhalten werden in Unreal manuell geprüft;
- README, Roadmap, technische Straßendokumentation, Batch-, LOD-, Export- und
  Unreal-Anleitung sowie Release Notes sind aktualisiert;
- das reproduzierbare ZIP enthält keine `.git`-, Cache-, Testexport-, temporären
  Blender- oder lokalen Pfadinhalte;
- exakt das erzeugte ZIP wird in einem isolierten Blender-Profil installiert,
  aktiviert, deaktiviert und mit Straßen-Smoke-Tests geprüft;
- Releasebericht dokumentiert Version, Blender-Version, Testbefehle,
  Dateigröße, Dateianzahl, SHA-256 und Ergebnis des Installationstests;
- die Roadmap-Aufgabe wird nur dann als vollständig abgeschlossen markiert,
  wenn der echte Unreal-Verbundtest tatsächlich bestanden wurde.

Mögliche Risiken

- einzelne Module können isoliert korrekt sein, aber im gemischten Batch andere
  Naming-, Profil- oder Exportprobleme zeigen;
- Blender-FBX-Roundtrip ersetzt keine Sichtprüfung in Unreal;
- eine vorschnelle Release-Erstellung könnte Teilphasen als vollständiges
  Straßensystem darstellen.

Status
: Offen. Finaler Integrations- und Release-Schritt nach Abschluss der Phasen
  8.1 bis 8.4.

### Gesamtstatus des modularen Straßensystems

Status
: Offen. Nächster konkreter Schritt ist Phase 8.4 „Brücke“.
  Das vollständige Straßensystem und BlenderTool `0.16.0`
  gelten erst nach Abschluss aller fünf Phasen und bestandenem manuellem
  Unreal-Verbundtest als abgeschlossen.
