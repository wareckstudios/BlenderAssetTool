# Public Trash Can – technische Referenz

## Zweck und Referenzumsetzung

`public_trash_can` ist der zweite produktive Street-Furniture-Generator und
prüft das Framework mit radial wiederholter, hohler und kontrolliert
überlappender Geometrie. Die Pflichtvariante `flared_open_top` übernimmt aus
der Bildreferenz den zylindrischen dunklen Lamellenkörper, sichtbare
Zwischenräume, den silbernen Sockel und die Ringbänder, geneigte obere Streben,
einen breiten Abschlussring sowie einen dunklen Innenbehälter mit tatsächlich
freier Einwurföffnung. Hintergrund, Oberflächenverschmutzung und fotorealistische
Kleinteile werden nicht nachgebildet; das Ergebnis bleibt im klaren,
stilisierten BlenderTool-Formvokabular.

Die Integration ist lokal aufgeteilt:

- `assets/public_trash_can.py`: vollständige `AssetDefinition`;
- `properties/public_trash_can_properties.py`: zentrale Defaults, RNA-Felder
  und immutable Querprüfung;
- `generators/public_trash_can_generator.py`: radiale Geometrie,
  Style-Auflösung, Komponenten und lokale Collision-Strategie;
- `tests/public_trash_can_test.py`: Geometrie-, Open-Top-, Style-, Material-,
  Lifecycle-, Collision-, Export- und Manifestvertrag.

UI, Lifecycle, Material-Tuning, Merge, FBX und Manifest besitzen keinen
`public_trash_can`-Fallblock. Zentrale Integrationseinträge beschränken sich
auf stabile Katalog-ID, Registry-Bootstrap, Materialprofiltabelle, öffentliche
Generator-Exporte und die explizite Dokument-Allowlist des Releasepakets; sie
enthalten keine Asset-ID-Verzweigung.

## Variante und Standardmaße

Die einzige und standardmäßige Variante ist `flared_open_top`. Eine zweite,
gerade Variante wurde bewusst nicht künstlich ergänzt; sie hätte für den
Architekturtest keinen zusätzlichen Vertrag geprüft.

| Parameter | Default |
|---|---:|
| Gesamthöhe | 1,00 m |
| Körperdurchmesser | 0,60 m |
| oberer Außendurchmesser | 0,68 m |
| Einwurföffnung | 0,48 m |
| Lamellen | 32 |
| Lamellenbreite | 0,024 m |
| Lamellentiefe | 0,018 m |
| Sockelhöhe | 0,08 m |
| Sockelringstärke radial | 0,035 m |
| oberer Ring vertikal | 0,055 m |
| aufgeweitete Höhe | 0,20 m |
| Strebenneigung | 8,5° |
| Liner-Wandstärke | 0,012 m |
| Liner-Tiefe | 0,76 m |

Der Root liegt mittig unter dem Asset bei `Z = 0`. Dauerhafte Komponenten
besitzen Identity-Transformationen und erzeugen ihre Vertices direkt im
Root-lokalen Meterraum. Im Manifest stehen sowohl die angeforderten Parameter
als auch die style-aufgelöste Lamellenzahl/-breite und Neigung.

Querprüfungen sichern unter anderem Mindesthöhe der geraden Körperzone,
ausreichenden Ring um die Öffnung, Linerabstand zu den Lamellen, gültige
Wandstärke und Tiefe, sichtbare Lamellenzwischenräume sowie das Einpassen der
geneigten Streben unter den oberen Ring. `inner_liner` kann deaktiviert werden;
die übrigen Linerparameter bleiben für ein späteres Wiedereinschalten erhalten.

## Komponenten und radiale Konstruktion

Die stabilen Komponentenrollen lauten:

`BODY_SLATS`, `UPPER_FLARED_SLATS`, `BASE`, `BOTTOM_RING`,
`UPPER_BODY_RING`, `TOP_RING`, `INNER_LINER` und optional `LINER_RIM`.

Alle geraden Lamellen liegen in genau einem Meshobjekt, alle geneigten oberen
Streben in einem zweiten. Gleichmäßige Winkel `2π × index / count` bestimmen
die Verteilung; es entstehen weder Objekte noch Materialien oder Collision pro
Lamelle. Ringe werden als geschlossene radiale Schalen erzeugt. Die breiten
Ringflächen überlappen ihre Nachbarkomponenten geringfügig, damit die Silhouette
ohne fragile Boolean-Ketten konstruktiv geschlossen gelesen wird. Merge fügt
nur temporäre Kopien zusammen und entfernt diese semantisch beabsichtigten
Überschneidungen nicht.

## Offene, hohle Geometrie

Die freie Öffnung entsteht als annulares `TOP_RING`-Mesh ohne mittlere
Deckelfläche. Der Liner ist ein geschlossenes Gefäßmesh mit Außenwand,
Innenwand, Boden und verbindendem oberen Rand; seine sichtbaren Innenflächen
zeigen zum Hohlraum, die Außenflächen vom Behälter weg. Damit ist jede einzelne
Komponente geschlossen manifold, während die Baugruppe visuell und funktional
offen bleibt. In Grounded und Realistic setzt `LINER_RIM` einen zusätzlichen
dunklen Randakzent; Simplified spart diese Komponente ein.

Die Tests prüfen je Komponente geschlossene Manifold-Kanten, positives Volumen,
Flächennormalen, Nullflächen, doppelte Faces, unverbundene Vertices und
coplanare Dubletten. Zusätzlich werden Innen- und Außennormalen des Liners
getrennt geprüft. Der FBX-Roundtrip sucht generisch nach einer horizontalen
Fläche, die den Mittelpunkt der als `open_top` markierten Öffnung schließen
würde.

## Wertbasierte Styles und Budgets

`resolve_public_trash_can_style()` liest ausschließlich numerische
`StyleConfig`-Werte. Presetnamen werden weder importiert noch verglichen. Zwei
anders benannte Konfigurationen mit identischen Werten ergeben dieselbe
Meshsignatur.

| Style | Komponenten | effektive Lamellen | Ringsegmente | rohe Vertices | evaluierte Vertices |
|---|---:|---:|---:|---:|---:|
| More Simplified | 7 | 24 | 16 | 672 | 1.728 |
| Grounded Stylized | 8 | 32 | 24 | 1.040 | 2.592 |
| More Realistic | 8 | 38 | 32 | 1.312 | 6.368 |

Simplified reduziert Lamellen, Ringsegmente, Liner-Rand und Bevelaufwand.
Grounded entspricht der Referenzsilhouette. Realistic nutzt feinere Lamellen,
höhere Ringauflösung und zweistufige Bevels. Alle Defaults liegen unter den
Zielen von 2.000, 4.500 beziehungsweise 7.000 evaluierten Vertices.

## Materialien und Tuning

Das lokale Profil verwendet ausschließlich vorhandene globale Rollen:

- `PAINTED_METAL`: dunkle, leicht lackierte Lamellen;
- `METAL_DECORATIVE`: helle silberne Ringe und Sockelteile;
- `METAL_PRIMARY`: sehr dunkler matter Innenbehälter.

Es war keine neue globale Rolle erforderlich. Je Rolle existiert ein
verwaltetes, instanzübergreifend wiederverwendetes Material. Die vielen
Lamellensegmente teilen daher denselben Slot. Das vorhandene Metall-Tuning
ändert Helligkeit, Rauheit, Metallanteil und Struktur ohne die Geometrie neu zu
erzeugen. Lampen- und Parkbankprofile sowie deren Werte bleiben unverändert.

## Collision, Export und Manifest

`public_trash_can_collision()` verwendet Komponenten-Bounds und erzeugt über
den öffentlichen generischen `cylinder_geometry()`-Helfer genau einen
zwölfseitigen, geschlossenen, konvexen und materiallosen Zylinder. Radius und
Höhe decken den maximalen sichtbaren Außendurchmesser und das vollständige
Asset ab. Der Name lautet im Merge-Export `UCX_SM_PublicTrashCan_00`.

Im Komponentenmodus bleiben die semantischen Bauteile separate FBX-Objekte. Im
Merge-Modus entsteht `SM_PublicTrashCan`; Slots werden nach Materialdatablock
dedupliziert, Innenbehälter und freie Öffnung bleiben erhalten, und die Quellen
bleiben unverändert. Der Pivot liegt nach Vorbereitung am unteren Mittelpunkt,
die Achsen bleiben `-Y` vorwärts und `Z` aufwärts.

Das JSON-Manifest enthält die generischen Felder für Asset, Variante, Style,
Instanz, Komponenten, Materialien, Slots, Collision, Exportobjekte, Maße,
Pivot, Achsen und Generatorversion. Der lokale Parameterhook ergänzt
angeforderte und effektive Lamellenwerte, maximale Außenweite, Aufweitungswinkel,
gerade Körperhöhe und Linerstatus.

## Bekannte Grenzen

- nur `flared_open_top`; kein Deckel und keine Animation;
- kein Füllstand, Müll, Beutel, Schaden, Schmutzzustand oder Physik;
- konstruktive Komponenten bleiben überlappend und werden nicht per Boolean zu
  einer einzigen wasserdichten Außenhaut verschmolzen;
- Simple Collision bleibt an Merge Components gebunden und bildet die Öffnung
  bewusst nicht als begehbare Hohlform nach;
- keine LOD-, Nanite-, Spline-, Assetbibliotheks- oder direkte Unreal-Logik;
- das Referenzbild ist weder Bestandteil der Runtime noch des Release-ZIPs.
