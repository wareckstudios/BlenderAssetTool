# Park Bench – technische Referenz

## Zweck und Architektur

`park_bench` ist der erste produktive Referenzgenerator, der strukturell von
den drei Straßenlaternen abweicht. Die Integration besteht lokal aus:

- `assets/park_bench.py`: vollständige `AssetDefinition`;
- `properties/park_bench_properties.py`: zentrale Defaults, statische RNA-
  Properties und immutable Validierung;
- `generators/park_bench_generator.py`: beide Varianten, wertbasierte
  Style-Auflösung, semantische Komponenten und lokale Collision-Strategie;
- `tests/park_bench_test.py`: Varianten-, Style-, Material-, Lifecycle-,
  Collision-, Export- und Manifesttests.

Der einzige Bootstrap-Schritt im gemeinsamen Katalog ist der Aufruf von
`build_park_bench_definition()`. UI, Lifecycle, Merge, FBX und Manifest
enthalten keinen `park_bench`-Fallblock.

## Varianten und Standardmaße

Alle Generatorwerte sind Meter; der Rückenlehnenwinkel wird in Grad gespeichert.

| Wert | Slatted Back | Backless |
|---|---:|---:|
| Breite | 1,80 m | 1,80 m |
| Gesamttiefe | 0,60 m | 0,45 m |
| Gesamthöhe | 0,85 m | 0,45 m |
| Sitzhöhe | 0,45 m | 0,45 m |
| Sitztiefe | 0,45 m | 0,45 m |
| Sitzlatten | 5 | 5 |
| Rückenlatten | 4 | 0 |

Der Root liegt bei `(0, 0, 0)`, mittig unter der Bank auf Bodenhöhe. Dauerhafte
Komponenten besitzen Identity-Transformationen und enthalten ihre Geometrie im
Root-lokalen Raum. Der hintere Rundprofilrahmen berührt die konstruktiven
Außengrenzen kontrolliert, sodass die evaluierte Slatted-Back-Tiefe und -Höhe
bei 0,60 m beziehungsweise 0,85 m bleiben.

## Parameter

Die gemeinsame PropertyGroup stellt bereit:

- `total_width`, `seat_height`, `seat_depth`;
- `slat_thickness`, `slat_width`, `slat_gap`;
- `seat_slat_count`, `back_slat_count`;
- `support_thickness`, `backrest_angle`;
- `armrests`, `fasteners`.

Für `backless` blendet die generische UI `back_slat_count`, `backrest_angle`
und `armrests` anhand von `ParameterDefinition.visible_in_variants` aus. Diese
Werte beeinflussen die Backless-Geometrie nicht. Querprüfungen verhindern unter
anderem, dass Latten und Abstände die verfügbare Sitz- oder Rückenzone
überschreiten.

## Style-Auflösung

`resolve_park_bench_style()` liest ausschließlich die Werte der gemeinsamen
`StyleConfig`. Preset-IDs werden nicht importiert oder verglichen.

- Grounded Stylized: achtseitige Rohrprofile, durchgehend geschwungene
  Vorderbein-/Armlehnenform und mittlere Kurvenauflösung;
- More Realistic: zwölfseitige Rohrprofile, höchste Kurvenauflösung,
  Mittelträger und ein einfacher Zierbogen unter dem Sitz;
- More Simplified: achtseitige, gröber abgetastete Hauptprofile ohne
  Armlehnen oder Zierbogen sowie weniger Befestigungen.

Die Schwellen für Profil- und Kurvenauflösung, Armlehnen und Zierbogen werden
aus `detail_level`, `geometry_smoothness`, `polygon_density` und den übrigen
Style-Werten abgeleitet. Es wurden keine neuen nutzerseitigen Parkbankparameter
eingeführt.

Der Headless-Test erzeugt mit identischen Style-Werten und zwei verschiedenen
Preset-Namen bytegleich beschriebene Meshgeometrie.

## Komponenten- und Materialrollen

Mögliche Komponentenrollen sind:

`ROOT`, `SEAT_SLATS`, `BACK_SLATS`, `LEFT_SUPPORT`, `RIGHT_SUPPORT`,
`CENTER_SUPPORT` und `FASTENERS`.

Bei `slatted_back` enthalten `LEFT_SUPPORT` und `RIGHT_SUPPORT` jeweils den
vollständigen Seitenrahmen: vorderes Bein, tragenden Bogen unter dem Sitz,
hinteres Bein mit fortgeführter Rückenstütze und – abhängig vom aufgelösten
Style – die daran anschließende Armlehne und den Zierbogen. Separate
Armlehnenobjekte entfallen. So bleiben Komponentenexport und Ownership
semantisch, während die Konstruktion sichtbar als eine Einheit gelesen wird.

Die geneigten Rückenstützen verlaufen parallel zur Rückenlehne auf deren
rückwärtiger Seite. Die Back-Slats werden mit einem kontrollierten Abstand vor
dieser Referenzlinie platziert; Profilradius, Lattenausdehnung und ein kleiner
Montageabstand gehen explizit in die Berechnung ein. Die äußeren Zielmaße von
0,60 m Tiefe und 0,85 m Höhe bleiben erhalten.

Die Rollen werden beim Erzeugen explizit als Ownership-Metadaten gesetzt. Namen
sind nur lesbare kanonische Bezeichner. Das Profil `park_bench` nutzt:

- `WOOD`: prozedurale längsgerichtete Maserung ohne Bildtextur;
- `PAINTED_METAL`: anthrazit lackierter Stahl;
- `FASTENER`: gemeinsam wiederverwendete verzinkte Befestigungen.

Holz-Tuning umfasst Helligkeit, Sättigung, Rauheit, Maserungsstärke,
Maserungsskalierung, Bump und Alterung. Metall nutzt die vorhandenen
generischen Metallregler. Pro Rolle existiert genau ein verwaltetes Material,
das innerhalb und zwischen Instanzen stabil wiederverwendet wird. Die drei
Lampenprofile und ihre Werte wurden nicht verändert.

## Collision, Merge und Export

Die lokale Funktion `park_bench_collision()` gruppiert ausschließlich nach
`PreparedComponent.component_role` und erzeugt geschlossene Boxen für:

- Sitzfläche;
- linken und rechten Träger;
- optionalen Mittelträger;
- Rückenlehne bei `slatted_back`.

Befestigungen und Zierbögen erhalten bewusst keine eigene Collision. Die
vereinfachte Support-Box deckt je Seite Beine, Armlehne und Rückenstütze
gemeinsam ab; die Rückenlatten behalten ihre eigene Box. UCX-Namen folgen
`UCX_SM_ParkBench_00` fortlaufend. Simple Collision benötigt weiterhin den
gemeinsamen Merge-Modus; eine Kombination mit Komponentenexport wird
kontrolliert abgelehnt.

Im Komponentenmodus bleiben Holzlatten, integrierte Seitenrahmen, optionaler
Mittelträger und Befestigungen getrennte FBX-Objekte. Im Merge-Modus werden nur
temporäre Kopien verbunden; Materialslots werden nach Datablock dedupliziert.
Quellen bleiben unverändert.

Das Manifest enthält zusätzlich zu den bisherigen Feldern Generatorversion,
validierte Parameter, Komponenten- und Materialrollen, Slots,
Collision-Komponenten, exportierte Objekte und den Pivotvertrag.

## Gemessene Budgets

Evaluierte Slatted-Back-Geometrie mit Defaultparametern:

| Style | dauerhafte Teile | rohe Vertices | evaluierte Vertices |
|---|---:|---:|---:|
| Grounded Stylized | 5 | 844 | 3.836 |
| More Realistic | 6 | 1.612 | 5.088 |
| More Simplified | 5 | 520 | 1.528 |

Damit bleiben normale und detaillierte Presets unter den Zielbudgets von 5.000
beziehungsweise 8.000 Vertices. Die höhere Rohgeometrie der Seitenprofile
ersetzt bevel-intensive Rechteckprimitiven durch direkt kontrollierte
Rohrquerschnitte. Die Backless-Metriken bleiben unverändert bei 3.456, 3.984
und 1.288 evaluierten Vertices.
