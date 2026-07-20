# Road System Phase 8.3 – Technischer Implementierungs- und Abnahmeplan

## Wiederverwendete Verträge

`road_intersection` verwendet unverändert den zentralen V1-Straßenquerschnitt,
die drei gültigen `RoadProfileOptions`, die Profil-IDs, Materialrollen,
Markierungsperiode und -phase sowie die bestehenden neutralen Lifecycle-, LOD-,
Collision-, Batch-, Export- und Manifest-Hooks. Der Kreuzungsvertrag ergänzt nur
die unveränderlichen Daten der orthogonalen Vier-Wege-Kreuzung: Mittelpunktpivot,
vier Connectoren in der Reihenfolge NORTH/EAST/SOUTH/WEST, 12 m
Connector-Abstand, 2 m Eckradius und die zentrale Markierungsausschlusszone.

## Fahrbahn und Symmetrie

Die Fahrbahn wird nicht aus Straßeninstanzen zusammengesetzt. Ein neutraler
Helfer erzeugt aus einer gemeinsamen XY-Zellstruktur und vier integrierten
Radiusfüllungen ein einziges geschlossenes, abgerundetes Plus-Prisma. Die
Teilflächen teilen nur koplanare Ober- und Unterkanten; zwischen Zentrum, Armen
und Eckfüllungen entstehen keine vertikalen Trennflächen. Nicht
anschlusskritische Zellunterteilungen bilden die nativen LODs.

Alle übrigen vierfachen Strukturen entstehen aus einer kanonischen Nord- oder
Nordostdefinition und ganzzahligen Vierteldrehungen `(x, y) -> (-y, x)`. Damit
sind Connectoren, Ecken, Markierungen, Collision, LODs, Rollen und Bounds
konstruktiv vierfach rotationssymmetrisch. Negative Skalierungen und
Spiegelmodifier werden nicht verwendet.

## Gehwege, Bordsteine und Ecken

Eine Nordostecke besteht je Profilband aus zwei linearen Anschlussstücken und
einem analytischen Viertelkreis. Sein fahrbahnseitiger Radius beträgt 2 m. Die
Profilbreite läuft zur Blockecke nach innen; bei Vollprofil bleiben für die
äußere Gehwegkante `2.0 - 0.18 - 1.50 = 0.32 m`. Der zentrale Radius ist daher
mit allen V1-Profilen gültig und muss nicht vergrößert werden. Vier rotierte,
geschlossene Ecken werden pro semantischer Rolle in je einem Objekt kombiniert.

## Markierungen

Jeder Arm speichert dieselbe Netzwerkphase am Connector. Da eine dort
START-verbundene Gerade nach außen, der Kreuzungsarm jedoch nach innen läuft,
spiegelt `reverse_marking_phase()` die Phase konstruktiv beim Richtungswechsel.
Die
Mittellinie endet spätestens am Rand der kreuzenden 7-m-Fahrbahn, also bei
`|x| = 3.5 m` beziehungsweise `|y| = 3.5 m`. Ein gemeinsamer neutraler Helfer
clippt einen Reststrich nur ab der dokumentierten Mindestlänge; kürzere Reste
werden ausgelassen. Dasselbe Intervallmuster wird viermal exakt rotiert, sodass
weder ein Zentrumskreuz noch eine geschlossene weiße Kontur entstehen kann.

## Collision und LOD

Die fahrbare Collision besteht aus einem zentralen konvexen Quadrat, vier
konvexen Armprismen und vier kleinen konvexen Eckkeilen. Bei aktivem Gehwegprofil
kommen pro Ecke zwei lineare Seitenprismen und ein konvexes Eckprisma hinzu.
Damit entstehen neun UCX-Körper für das Bare-Road-Profil und höchstens
einundzwanzig für Gehwegprofile. Die Zerlegung
ist rotationssymmetrisch, geschlossen, profilabhängig und vollständig
LOD-unabhängig.

LOD0 bis LOD3 behalten Pivot, Connectoren, Anschlussquerschnitte, Höhen,
Profil-ID und Symmetrie exakt. Reduziert werden nur die Ecksegmente, koplanare
Fahrbahn-Hilfskanten und kontrolliert die Zahl der Markierungsstriche. Die
Segmentzahlen gehören ausschließlich dem zentralen Vertrag.

## Neue neutrale Straßenhelfer

- `roads/intersection_geometry.py`: Vierteldrehung, deterministische
  Polygonextrusion, Plus-Prisma und analytisches Kreuzungseckband.
- `roads/intersection_contract.py`: Connector-, Bounds-, Collision- und
  additiver Manifestvertrag.
- eine eng begrenzte Ergänzung in `roads/contract.py` für Kreuzungskonstanten,
  kombinierte Rollen, Connectoren und kontrolliert begrenzte Markierungsintervalle.

Der Kreuzungsgenerator hängt weder von `RoadStraightGenerator` noch von
`RoadCurveGenerator` ab.

## Korrekturen und Abnahmeumfang 8.3B

- Die Fahrbahnecken wurden als integrierte Radiusfüllungen geschlossen; frühere
  dreieckige Sichtlücken zwischen Fahrbahn und Seitenprofil sind beseitigt.
- Die Markierungsphase wird am Connector richtungskonsistent reflektiert, ohne
  den gemeinsamen Netzwerkvertrag oder die Gerade zu verzweigen.
- Der zentrale Collision-Body verwendet vierfachsymmetrische Cap-Topologie
  statt einer einzelnen richtungsabhängigen Quadratdiagonale.
- Strukturtests vergleichen rotierte Vertices, Flächen und Materialzuordnungen
  für alle LODs und die gesamte UCX-Zerlegung.
- Basis-, LOD1–LOD3- und Komponenten-FBX werden in einer sauberen Blender-
  Instanz reimportiert; Save/Reload prüft Registrydaten, Rollen, Materialien,
  Profil, LOD-Metadaten und Regenerate.
