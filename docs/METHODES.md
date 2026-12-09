# Image processing-methodes

[Terug naar de hoofdreadme](../README.md) · [Opstelling](OPSTELLING.md) · [Resultaten](RESULTATEN.md)

Een overzicht van de image processing-technieken in dit project, gegroepeerd per soort, met waar en waarom ze
gebruikt worden. Waarom we telkens voor deze methode kozen en wat we nog probeerden, staat in de
[opstelling](OPSTELLING.md); de cijfers staan bij de [resultaten](RESULTATEN.md).

| Soort | Methodes | Stap |
|---|---|---|
| Voorbewerking | grijswaarden, verkleinen, achtergrondcorrectie, normaliseren | 1, 3, 5 |
| Segmentatie | adaptieve threshold, Otsu, connected components | 1, 3 |
| Morfologie | closing voor de achtergrond, opening met lange kernels | 3 |
| Contouren en vorm | contourdetectie, polygoonbenadering, lijnfit op randpixels | 1 |
| Geometrie | homografie, perspectieftransformatie, inverse homografie | 2, 7 |
| Signaalanalyse | autocorrelatie, roosterfit | 2, 4 |
| Kenmerken en herkenning | template matching (NCC), HOG, k-NN | 5 |
| Tekenen | capsulevormige omtrekken met anti-aliasing | 7 |

## Voorbewerking

- **Grijswaarden.** Kleur draagt niets bij aan het vinden van zwarte letters op wit papier, dus elke stap
  werkt op een grijswaardenbeeld.
- **Verkleinen** ([`rooster.py`](../woordzoeker/rooster.py)). Foto's breder dan 1280 pixels worden voor stap 1
  verkleind, zodat de venstergroottes van de threshold bij elke resolutie kloppen. De gevonden hoeken worden
  teruggeschaald; het rechttrekken gebruikt de volledige foto.
- **Achtergrondcorrectie** ([`letters.py`](../woordzoeker/letters.py)). Een morfologische closing wist de inkt
  uit en een Gaussische vervaging maakt het resultaat glad: dat is de belichting van het papier. Het beeld wordt
  daardoor gedeeld. Schaduw en lichtverloop vallen zo weg, zodat
  één globale threshold daarna volstaat.
- **Normaliseren** ([`herkenning.py`](../woordzoeker/herkenning.py)). Elke letter wordt uitgesneden, geschaald en
  gecentreerd op een vaste grootte, zodat de herkenning niet afhangt van de grootte of de plaats in de cel.

## Segmentatie

- **Adaptieve threshold** (stap 1). Elke pixel wordt vergeleken met het gemiddelde van zijn omgeving. Zo blijft
  het kader zichtbaar, ook als een deel van de pagina in de schaduw ligt.
- **Otsu** (stap 3). Na de achtergrondcorrectie kiest Otsu automatisch de drempel tussen inkt en papier. De
  letters worden daarmee dunner en juister dan met een adaptieve threshold (IoU 0,61 → 0,76).
- **Connected components** (stap 3). Elke samenhangende groep inktpixels wordt een kandidaat-letter, met zijn
  oppervlakte, omhullend vak en zwaartepunt.

## Morfologie

- **Closing** (stap 3). Zie de achtergrondcorrectie hierboven.
- **Opening met lange kernels** (stap 3). Een opening met een lange horizontale en een lange verticale kernel
  houdt enkel structuren over die minstens zo lang zijn: de rasterlijnen en het kader. Die worden van de inkt
  afgetrokken, zodat de letters los komen te staan.

## Contouren en vorm

- **Contourdetectie en polygoonbenadering** (stap 1). De contouren in het binaire beeld worden vereenvoudigd tot
  veelhoeken; enkel gesloten, convexe vierhoeken blijven over als kandidaat-kader.
- **Inhoudscontrole** (stap 1). Niet de grootste vierhoek wint, maar die waarvan de inhoud op een woordzoeker
  lijkt: een periodiek patroon en blokken die gelijkmatig met inkt gevuld zijn. Zo wordt een tafelrand of een
  foto op de pagina niet gekozen (85,7% → 98,5% van de roosters gevonden).
- **Lokale hoekverfijning** (stap 1). Per hoek wordt op de randpixels in de buurt een rechte lijn gefit voor
  beide zijden; hun snijpunt is de nauwkeurige hoek. Lokaal fitten werkt ook als de zijden licht gebogen zijn.

## Geometrie

- **Homografie en perspectieftransformatie** ([`perspectief.py`](../woordzoeker/perspectief.py), stap 2). Uit de
  vier hoeken volgt een homografie die het schuin gefotografeerde rooster rechttrekt tot een recht beeld.
- **Juiste verhouding.** Vier hoeken zeggen niet hoe breed het rooster is ten opzichte van de hoogte. Een
  startwaarde komt uit de geometrie van de homografie (Zhang & He); de definitieve verhouding volgt uit de
  gemeten celafstand, want de cellen zijn vierkant.
- **Inverse homografie** ([`markeren.py`](../woordzoeker/markeren.py), stap 7). De markeringen worden getekend in
  rechtgetrokken coördinaten en met de inverse homografie terug op de originele foto gezet. Enkel de punten
  worden omgerekend, zodat de foto zelf niet opnieuw geïnterpoleerd wordt.

## Signaalanalyse

- **Autocorrelatie** (stap 2). Het inktprofiel langs een rij of kolom herhaalt zich met de celafstand. De eerste
  piek van de autocorrelatie geeft die afstand, ook zonder rasterlijnen.
- **Roosterfit** ([`raster.py`](../woordzoeker/raster.py), stap 4). Op de zwaartepunten van de letters wordt een
  regelmatig rooster gefit (celafstand en verschuiving), gewogen naar de oppervlakte zodat restjes van lijnen
  weinig meetellen. Een kwadratische verfijning vangt kromming door een lens of bol papier op. Dat geeft het
  aantal rijen en kolommen en het midden van elke cel (96,5% → 100% juiste roosters tegenover clustering).

## Kenmerken en herkenning

Alles in [`herkenning.py`](../woordzoeker/herkenning.py) (stap 5). Het model is geleerd uit lettertypes die niet
in de testset zitten, telkens vervaagd en met ruis zoals een camera dat doet.

- **Template matching met NCC.** Elke letter wordt vergeleken met een gemiddelde letter per lettertype via
  genormaliseerde kruiscorrelatie, die ongevoelig is voor helderheid en contrast.
- **HOG.** Een histogram van gradiëntrichtingen beschrijft de vorm van de letter (324 waarden). OpenCV 5 heeft
  geen `HOGDescriptor` in het standaardpakket, dus HOG is zelf in NumPy geschreven.
- **k-NN.** De HOG-kenmerken worden vergeleken met de 7 dichtstbijzijnde voorbeelden.
- **Combinatie.** De template-score beslist; liggen de beste kandidaten bijna gelijk, dan geeft k-NN de
  doorslag. Samen zijn ze beter dan elk apart (64,2% → 80,1% foutloze roosters tegenover
  templates alleen); in totaal is 98,25% van de letters juist.
- **Kwartslag.** Een gedraaide puzzel wordt in vier richtingen gelezen; de richting met de beste template-score
  wint.
- **Vergeleken, niet gekozen:** een lineaire SVM en Hu-momenten.

## Tekenen

- **Capsules met anti-aliasing** (stap 7). Elk gevonden woord krijgt een afgeronde omtrek rond zijn letters, met
  vloeiende randen. Per woord wordt een nieuwe foto bewaard met dat woord en alle vorige gemarkeerd.

## Geen image processing

Stap 6 ([`zoeken.py`](../woordzoeker/zoeken.py)) zoekt de woorden in 8 richtingen in het letterrooster. Dat is
zelf geen beeldverwerking, maar gebruikt wel de scores van stap 5: een leesfout wordt enkel toegelaten als de
juiste letter bij de drie beste kandidaten van de herkenning stond.

## Evaluatie

De testset ([`maak_testset.py`](../tools/maak_testset.py)) is synthetisch: pagina's worden bekeken via een
pinhole-cameramodel, met lensvervorming, schaduw, ruis, onscherpte en bewegingsonscherpte als verstoringen.
Zo zijn hoekpunten en lettercentra exact bekend en kunnen we meten met de IoU van de lettermaskers, de afwijking
van hoeken en celcentra, en het aandeel juiste letters en woorden.
