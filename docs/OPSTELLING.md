# Opstelling

[Terug naar de hoofdreadme](../README.md) · [Resultaten](RESULTATEN.md)

De cijfers hieronder komen uit de volledige metingen op de gesimuleerde testset: [stap 1-2](meting_stap1_2.md),
[stap 3-4](meting_stap3_4.md) en [stap 5-7](meting_stap5_7.md).

## Aannames

- De puzzel heeft een gesloten kader. Rasterlijnen mogen, maar hoeven niet: onze eigen puzzels in
  `Woordzoekers/` hebben enkel een dun kader.
- De cellen zijn vierkant.
- Het volledige kader is in beeld en de puzzel staat ongeveer rechtop (minder dan 45° gedraaid).

## Overzicht van de gebruikte technieken

Per soort image processing-techniek: wat ze doet en in welke stap. De keuze en de geprobeerde alternatieven staan
telkens bij die stap hieronder.

| Soort | Techniek | Wat ze doet | Stap |
|---|---|---|---|
| Voorbewerking | grijswaarden, Gaussische vervaging | kleur en ruis wegnemen; alle stappen werken op grijswaarden | alle |
| | verkleinen | foto's breder dan 1280 px verkleinen voor het zoeken (zie [Grote foto's](#grote-fotos)) | 1 |
| | achtergrondcorrectie | closing wist de inkt uit, vervaging geeft de belichting; het beeld wordt daardoor gedeeld | 3 |
| | normaliseren | elke letter uitsnijden en schalen tot 32×32 met behoud van verhouding | 5 |
| Segmentatie | adaptieve threshold | drempel per omgeving: kader blijft zichtbaar in schaduw | 1 |
| | Otsu | één automatische drempel na de achtergrondcorrectie | 3 |
| | connected components | elke samenhangende inktvlek wordt een kandidaat-letter | 3 |
| Morfologie | closing | papier zonder inkt schatten (achtergrondcorrectie) | 3 |
| | opening met lange kernels | houdt enkel lange lijnen over, die van de inkt afgetrokken worden | 3 |
| Contouren en vorm | contourdetectie, polygoonbenadering | gesloten, convexe vierhoeken als kandidaat-kader | 1 |
| | inhoudscontrole | kiest de vierhoek die periodiek en gevuld is, niet de grootste | 1 |
| | lijnfit op randpixels | rechte per zijde bij elke hoek, snijpunt = precieze hoek | 1 |
| Geometrie | homografie, perspectieftransformatie | het schuin gefotografeerde rooster rechttrekken | 2 |
| | inverse homografie | markeringen terug naar de originele foto, zonder die opnieuw te interpoleren | 7 |
| Signaalanalyse | autocorrelatie | celafstand uit het herhalende inktprofiel, voor de juiste verhouding | 2, 3 |
| | roosterfit | regelmatig rooster plus kwadratische verfijning op de letterposities | 4 |
| Kenmerken en herkenning | template matching (NCC) | vergelijken met een gemiddelde letter per lettertype | 5 |
| | HOG + k-NN | vorm als histogram van gradiëntrichtingen, 7 dichtste voorbeelden | 5 |
| | combinatie | templates beslissen, k-NN geeft de doorslag bij bijna gelijke scores | 5 |
| Tekenen | capsules met anti-aliasing | afgeronde omtrek per woord, een foto per gevonden woord | 7 |

Stap 6 (woorden zoeken in 8 richtingen) is zelf geen beeldverwerking, maar gebruikt wel de scores van stap 5 om
een beperkt aantal leesfouten toe te laten.

## Stap 1: rooster vinden

Grayscale → Gaussian blur (5×5) → binarisatie → contouren → convexe vierhoeken → selectie → verfijning.

### Binarisatie

| Methode | Waarom overwogen | Gevonden |
|---|---|---|
| **Adaptieve threshold (gekozen)** | drempel per omgeving, dus bestand tegen ongelijk licht | 98,5% |
| Otsu | één globale drempel, eenvoudig en snel | 69,1% |
| Canny + dilatie | reageert op randen in plaats van helderheid | 98,3% |

Otsu haalt 0% bij schaduw en lichtverloop: één drempel kan papier in de schaduw niet van inkt in het
licht scheiden. Waar Otsu wel werkt is de hoekfout kleiner (mediaan 0,62 px tegen 0,95 px). Canny vindt
bijna evenveel, maar de hoeken liggen minder precies (2,41 px) doordat de rand naast de lijn ligt en
nog verbreed wordt. Daarom kiezen we de adaptieve threshold.

### Selectie van de vierhoek

Het oorspronkelijke idee was de **grootste vierhoek**. Dat faalt volledig (0%) zodra het hele blad in
beeld is: dan is het blad zelf de grootste vierhoek.

De **inhoudscontrole** trekt elke kandidaat recht en eist twee dingen:

1. De inktprojecties op x én y herhalen zich (autocorrelatie). Een woordenlijst is hooguit in één
   richting periodiek.
2. De inkt vult de hele vierhoek. Een blad met titel en marges doet dat niet.

Onder de drempel (0,5) geeft de functie niets terug. Op de afstelset scoorden valse kandidaten hoogstens
0,42 en echte kaders minstens 0,58. Kost: ongeveer 3 ms per beeld.

### Verfijning van de hoeken

| Methode | p95 vlak papier | p95 krom (lens, bol papier) |
|---|---|---|
| Geen (`approxPolyDP`) | 2,74 px | 1,62 px |
| Rechte door de volledige zijde | 2,11 px | 10,01 px |
| **Rechte door het stuk bij de hoek (gekozen)** | 2,15 px | 1,42 px |

Een rechte door de volledige zijde is het nauwkeurigst op vlak papier, maar wordt door een kromme zijde
weggetrokken. De lokale variant is bijna even goed op vlak papier en het best op krom papier.

## Stap 2: perspectief rechttrekken

Vier hoekpunten bepalen een homografie naar een rechthoek, maar niet de verhouding breedte/hoogte van
die rechthoek. Zonder correctie zijn de cellen dus niet vierkant.

| Methode | Idee | Afwijking p95 | Maximum |
|---|---|---|---|
| Zijden | verhouding van de zijdelengtes in het beeld | 9,88% | 32,4% |
| Geometrie | verhouding uit de homografie (Zhang & He, *whiteboard scanning*), hoofdpunt in het beeldmidden | 1,36% | 13,7% |
| **Steek (gekozen)** | geometrie, daarna gecorrigeerd met de gemeten celafstand in x en y | 0,15% | 1,4% |

*Zijden* negeert het perspectief en loopt bij 40° kanteling op tot 28% (p95). *Geometrie* is slecht
bepaald als maar één paar zijden samenloopt, en gevoelig voor lensvervorming. *Steek* gebruikt dat de
cellen vierkant zijn: de celafstand volgt uit de autocorrelatie van het inktprofiel, gemeten over zo veel
mogelijk cellen tegelijk.

## Stap 3: rasterlijnen verwijderen en letters isoleren

Celgrootte schatten (zoals in stap 2) → binarisatie → lijnen verwijderen → connected components → filter op
grootte en ligging. De cijfers staan in de [volledige meting](meting_stap3_4.md).

### Binarisatie (met opening, behalve Otsu)

| Methode | Precies 1 component | Gesplitst | Gemist | IoU mediaan | Raster juist (stap 4) |
|---|---|---|---|---|---|
| Adaptieve threshold, vaste constante | 98,38% | 1,62% | 0,00% | 0,609 | 100,0% |
| Adaptief, constante schaalt met contrast | 93,43% | 5,92% | 0,65% | 0,833 | 96,9% |
| Otsu op het hele beeld (dichten + opening) | 86,27% | 2,65% | 11,08% | 0,784 | 77,3% |
| **Achtergronddeling + Otsu (gekozen)** | 98,07% | 1,89% | 0,04% | 0,763 | 100,0% |

De proposal voorzag een adaptieve threshold. Die verliest inderdaad geen letters, maar maakt ze te dik:
de constante is absoluut, dus bij hoog contrast telt ook de vage rand van een letter als inkt. Dat bleek
pas uit de IoU. Achtergronddeling schat het papier met een closing, deelt het beeld daardoor en gebruikt dan
één Otsu-drempel. Ze is bestand tegen schaduw en houdt de letters dunner. Kost: ongeveer 39 ms tegen 22 ms.

### Lijnen verwijderen

| Methode | Binarisatie | Precies 1 component | Vals | Raster juist (stap 4) |
|---|---|---|---|---|
| **Opening met lange horizontale en verticale kern (gekozen)** | achtergrond | 98,07% | 3,73% | 100,0% |
| Opening na verdikken en dichten van breuken | achtergrond | 97,40% | 1,48% | 99,1% |
| Enkel componenten groter dan een cel weggooien | achtergrond | 98,02% | 3,27% | 99,8% |
| Opening met lange horizontale en verticale kern | adaptief | 98,38% | 4,39% | 100,0% |
| Hough-lijnen wegtekenen | adaptief | 98,39% | 23,33% | 96,9% |
| Niets verwijderen | adaptief | 98,20% | 3,16% | 68,2% |

Opening en componentfilter zijn nagenoeg gelijk. We kiezen opening omdat die ook zou moeten werken als een
letter een lijn raakt; dat geval zit niet in de testset en is dus niet gemeten. Dichten verwijdert meer
lijnresten, maar splitst meer letters. Lijnstukjes op een celgrens vallen weg in stap 4.

## Stap 4: rasterafmetingen bepalen

| Methode | Juist | Met rasterlijnen | Enkel kader |
|---|---|---|---|
| Clustering op gaten tussen letterposities | 96,5% | 90,6% | 100,0% |
| **Regelmatig rooster passen (steek + fase, gekozen)** | 100,0% | 100,0% | 100,0% |
| Hough-lijnen | 26,7% | 71,2% | 0,0% |

**Clustering** (proposal) splitst rijen en kolommen waar een gat zit. Resten van rasterlijnen vullen die
gaten op, waardoor het misgaat bij puzzels met lijnen. **Hough** kan per definitie niets met puzzels zonder
rasterlijnen, en dat zijn onze eigen puzzels. Het **regelmatige rooster** zoekt de celgrootte en fase
waarbij alle posities het best samenvallen, gewogen met het inktoppervlak. Dunne lijnresten en een ontbrekende
letter tellen zo amper mee.

Daarna past een kwadratisch vlak zich aan de gevonden letters aan. Dat volgt de kromming die de homografie
overlaat: bij lens en bol papier daalt de mediaan van de grootste celfout van 0,061 naar 0,015 cel.

## Stap 5: letters herkennen

Elke letter wordt uitgesneden, geschaald tot 32×32 met behoud van verhouding (anders lijkt een I op een blokje)
en vergeleken met voorbeelden. Cijfers: [volledige meting](meting_stap5_7.md).

### Voorbeelden

[`tools/maak_letters.py`](../tools/maak_letters.py) rendert 36 lettertypes en verkleint, vervaagt en vergroot elke
letter 12 keer zoals een camera dat doet (11 232 voorbeelden). De acht lettertypes van de testset zitten daar
**bewust niet** bij: zo meten we hoe goed het werkt op een lettertype dat het programma niet kent.

### Methode

| Methode | Letters juist | Roosters foutloos | Tijd per rooster |
|---|---|---|---|
| Template matching (kruiscorrelatie, een template per lettertype) | 97,81% | 64,2% | 2 ms |
| HOG + k-NN (k = 7) | 97,36% | 71,5% | 49 ms |
| HOG + lineaire SVM | 96,19% | 47,0% | 22 ms |
| Hu-momenten + k-NN | 66,98% | 0,0% | 21 ms |
| **Template + 0,05 × k-NN (gekozen)** | 98,25% | 80,1% | 51 ms |

- **Hu-momenten** zijn rotatie-invariant en gooien dus net de informatie weg die letters zoals M en W
  onderscheidt.
- **Templates** scoren het best per letter, **k-NN** per rooster: ze maken verschillende fouten. Door k-NN een
  klein gewicht te geven, beslist die enkel als twee templates bijna gelijk scoren. Dat is een uitbreiding op de
  proposal, waarin de methodes enkel als alternatieven stonden.
- De **SVM** heeft één lineaire grens per letter. Wij vermoeden dat dat te weinig is voor uiteenlopende lettertypes.

### Zachte of binaire inkt

Met de grijswaarden van de inkt (belichting weggedeeld) haalt de gekozen methode 98,25%, met zwart-witte
inkt 97,70%. Bij kleine letters zit er informatie in de grijze randpixels. We gebruiken daarom zachte inkt,
met het masker uit stap 3 om buren en lijnresten weg te houden.

### Kwartslag

Het kader zegt niet wat boven is. We proberen de vier kwartslagen en nemen die met de hoogste gemiddelde
templatescore: 100% juist op de testset. Met de SVM-score ging het op de afstelset bij 2 van de 229 roosters mis.

## Stap 6: woorden zoeken

Elk woord wordt in 8 richtingen gezocht. Een exacte zoekactie vindt 95,8% van de woorden. De tolerante variant
laat één fout toe vanaf 5 letters en twee vanaf 8 letters, en enkel als de gezochte letter bij de beste drie
kandidaten van die cel zat: 97,3%. Dat kost amper valse treffers: 0,02% van de willekeurige woorden die niet in
het rooster staan. Korte woorden moeten exact kloppen, want daar zijn toevalstreffers te waarschijnlijk.

## Stap 7: markeren op het originele beeld

Rond elk woord maken we een ovaal in het rechtgetrokken beeld en zetten enkel de omtrek met de inverse homografie
terug. Zo volgt de ovaal het perspectief en blijft het camerabeeld zelf onaangetast. Het volledige
rechtgetrokken beeld terugwarpen zou het camerabeeld twee keer interpoleren; dat hebben we daarom niet gedaan.

| Celmiddens uit | Afwijking vlak (mediaan / max) | Afwijking krom (mediaan / max) |
|---|---|---|
| **Raster uit stap 4 (gekozen)** | 0,010 / 0,053 cel | 0,015 / 0,194 cel |
| Kader gelijk verdeeld over de cellen | 0,093 / 0,930 cel | 0,208 / 0,634 cel |

Het kader gelijk verdelen faalt zodra er witruimte is tussen het kader en de letters.

## Grote foto's

De vensters in stap 1 zijn op 1280 pixels breed afgesteld, dus grotere foto's worden voor het zoeken verkleind;
de hoeken worden teruggeschaald en het rechttrekken gebruikt het volledige beeld. De testset zelf is 1280×720.

## Beperkingen en ideeën

- **Puzzels zonder kader** worden bewust niet gevonden. Alternatief: de letters zelf clusteren.
- **Iets over het kader** (een vinger): 70% gevonden. Het object smelt in het binaire beeld samen met het
  kader. Alternatief: Hough-lijnen, die een onderbroken zijde kunnen overbruggen.
- **Kleine roosters met veel witruimte** (8×8 of 9×9): de inhoudscontrole verdeelt de vierhoek in vaste
  10×10 blokken en sommige vallen dan volledig tussen de letters. De laagste score is 0,46, terwijl
  roosters vanaf 10×10 minstens 0,83 halen. Alternatief: de blokgrootte afleiden van de gemeten celafstand.
- **Lens en bol papier**: de homografie kan geen kromming wegwerken (restfout tot 0,24 cel).
  Stap 4 vangt dat op tot 0,13 cel. Alternatief: camerakalibratie.
- **Bewegingsonscherpte** splitst letters (75% als één component). Neem dus een scherpe foto.
- **Dunne lettertypes** zoals Courier: 92,8% van de letters juist. Alternatief: hogere cameraresolutie of dichterbij.
- **Korte woorden** (minder dan 5 letters) verdragen geen enkele leesfout.
- **IJ in één vakje**, zoals in Nederlandse puzzelboekjes, wordt niet herkend: het lettermodel kent enkel A-Z.
  Op een echte foto kostte dat 6 van de 38 woorden. Alternatief: een klasse "IJ" toevoegen.

## OpenCV-versie

Wij gebruiken OpenCV 5.0. `cv2.HOGDescriptor` en `cv2.ml` (k-NN, SVM) zitten niet in het standaardpakket
`opencv-python` 5.0. HOG, k-NN en de lineaire SVM staan daarom in NumPy in
[`herkenning.py`](../woordzoeker/herkenning.py). De testset gebruikt `cv2.FontFace`, dat enkel in OpenCV 5 bestaat.
