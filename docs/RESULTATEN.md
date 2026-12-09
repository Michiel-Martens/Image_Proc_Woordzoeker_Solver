# Resultaten

[Terug naar de hoofdreadme](../README.md) · [Opstelling](OPSTELLING.md) · Volledige meting: [stap 1-2](meting_stap1_2.md), [stap 3-4](meting_stap3_4.md),
[stap 5-7](meting_stap5_7.md)

## Hoe geëvalueerd

> **Opgelet:** de cijfers per stap komen van gesimuleerde foto's, ook de condities `echt_*`. Daar is de
> puzzel echt, maar de camera gesimuleerd. Een eerste meting op echte foto's staat onder
> [Echte foto's](#echte-fotos).

[`tools/maak_testset.py`](../tools/maak_testset.py) rendert pagina's en bekijkt ze via een gesimuleerde
pinhole-camera (1280×720). Zo zijn de hoekpunten en lettercentra exact bekend. Elke conditie voegt één
storende factor toe; de `combinatie`-condities meerdere tegelijk.

- **Testset:** 500 beelden, 25 condities van elk 20, seed 2026. Daarvan 460 met kader en 40 zonder.
- **Afstelset:** aparte set van 250 beelden (seed 1). Drempels zijn enkel daarop gekozen.
- 8 lettertypes, 8×8 tot 20×20 cellen, met en zonder rasterlijnen, plus onze drie eigen puzzels.

| Maat | Betekenis |
|---|---|
| Gevonden | elke hoek ligt binnen een kwart cel van de echte hoek |
| Hoekfout | afstand van de slechtste hoek in pixels, enkel bij gevonden roosters |
| Vals alarm | toch een rooster gemeld bij een puzzel zonder kader |
| Celafwijking | afwijking van celbreedte/celhoogte ten opzichte van 1 |
| Restfout | grootste afwijking van een letter t.o.v. een regelmatig raster, in cellen |

Per conditie zijn er 20 beelden: één beeld is 5 procentpunt, dus kleine verschillen zeggen weinig.

## Stap 1

| Methode | Gevonden | Hoekfout mediaan / p95 (px) | Vals alarm | Tijd (ms) |
|---|---|---|---|---|
| adaptief + grootste | 85,7% | 0,89 / 2,15 | 50% | 10 |
| otsu + grootste | 62,4% | 0,60 / 2,35 | 50% | 4 |
| canny + grootste | 85,9% | 2,32 / 3,92 | 50% | 6 |
| **adaptief + inhoud** | **98,5%** | 0,95 / 2,14 | **0%** | 13 |
| otsu + inhoud | 69,1% | 0,62 / 2,41 | 0% | 6 |
| canny + inhoud | 98,3% | 2,41 / 3,88 | 0% | 8 |

De gekozen methode haalt 100% in 21 van de 23 condities met kader. De andere twee:

| Conditie | adaptief | otsu | canny |
|---|---|---|---|
| vinger over het kader | 70% | 85% | 80% |
| lichtverloop | 95% | 0% | 95% |

Bij de vinger zijn Otsu en Canny beter: de adaptieve threshold maakt van de rand van de vinger een lijn
die aan het kader vasthangt. De gemiste `lichtverloop`-foto scoort hoogstens 0,47 op de inhoudscontrole, net
onder de drempel van 0,5. Het licht is niet de oorzaak: ook met gecorrigeerde belichting blijft de score
0,49. Het is een 8×8-rooster met brede marges, waarvan maar 70% van de blokken inkt bevat.

## Stap 2

Afwijking van vierkante cellen, met de hoeken uit stap 1:

| Methode | Mediaan | p95 | Maximum |
|---|---|---|---|
| zijden | 0,46% | 9,88% | 32,4% |
| geometrie | 0,05% | 1,36% | 13,7% |
| **steek** | **0,04%** | **0,15%** | **1,4%** |

De restfout is hoogstens 0,053 cel in alle condities zonder kromming. Bij lensvervorming loopt ze op tot
0,241 cel en bij bol papier tot 0,106 cel.

## Stap 3 en 4

Gemeten op de 453 roosters die stap 1 vond (7 van de 460 vielen daar af). De methodes en drempels zijn op de
afstelset gekozen. [Volledige meting](meting_stap3_4.md).

| Maat | Betekenis |
|---|---|
| Precies 1 component | letter als één geheel gevonden, binnen 0,35 cel van het echte midden |
| IoU | overlap tussen gevonden en echte letterinkt per cel (na stap 4) |
| Raster juist | aantal rijen én kolommen exact juist |
| Celfout | grootste afwijking van een celcentrum in een rooster |

| Resultaat met de gekozen methodes | Waarde |
|---|---|
| Raster juist | 100,0% (453/453) |
| Letters als precies 1 component | 98,07% |
| Letters gesplitst / gemist | 1,89% / 0,04% |
| Cellen met een gekoppelde letter | 99,95% |
| Celfout vlak, mediaan / max | 0,009 / 0,053 cel |
| Celfout krom, mediaan / max | 0,015 / 0,128 cel |
| IoU mediaan | 0,763 |
| Letters met IoU < 0,5 | 18,54% |

Zwakke condities voor "precies 1 component":

| Conditie | Waarde |
|---|---|
| bewegingsonscherpte | 75,48% |
| hele_pagina | 94,78% |
| hele_pagina_extra_kader | 95,31% |
| onscherp | 97,77% |

Op onze eigen puzzels (`echt_*`, gesimuleerde camera) wordt 100% van de letters als één component gevonden.

Bijna een op vijf letters heeft een IoU onder 0,5. Wij vermoeden dat kleine en onscherpe letters de oorzaak
zijn, maar dat is niet apart gemeten. Of het de herkenning schaadt, moet stap 5 uitwijzen. De tijden zijn
gemeten terwijl er andere taken liepen en liggen dus eerder te hoog.

## Stap 5

Gemeten op 93 337 letters uit 453 roosters. De lettertypes van de testset zitten niet in de trainingsvoorbeelden.
[Volledige meting](meting_stap5_7.md).

| Methode | Letters juist | Roosters foutloos |
|---|---|---|
| **Template + HOG-k-NN** | **98,25%** | **80,1%** |
| Template | 97,81% | 64,2% |
| HOG + k-NN | 97,36% | 71,5% |
| HOG + SVM | 96,19% | 47,0% |
| Hu-momenten | 66,98% | 0,0% |

| Lettertype | Letters juist | | Conditie | Letters juist |
|---|---|---|---|---|
| Arial | 99,98% | | basis | 100,00% |
| Calibri | 99,87% | | combinatie | 99,91% |
| onze puzzels | 99,56% | | hele_pagina | 96,08% |
| Comic Sans | 99,44% | | onscherp | 95,75% |
| Courier | 92,76% | | bewegingsonscherpte | 78,05% |

Courier is het moeilijkst, vermoedelijk door de dunne streken (niet apart gemeten). De vaakste verwarringen zijn
E → F, L → I en R → B, telkens letters die één streek verschillen. Aan het einde van stap 3 vroegen we ons af of de
lage IoU (18,54% onder 0,5) de herkenning schaadt. Dat is maar beperkt zo: er wordt 1,75% van de letters fout
gelezen. De kwartslag is in 100% van de gevallen juist.

## Stap 6

| Zoekmethode | Woorden juist | Fout geplaatst | Afwezig woord toch gemeld |
|---|---|---|---|
| Exact | 95,8% | 0,0% | 0,00% |
| **Tolerant** | **97,3%** | 0,0% | 0,02% |

Op onze eigen puzzels zochten we de echte woordenlijst; bij de andere roosters 12 willekeurige letterreeksen van 4
tot 8 letters uit het rooster.

## Stap 7

De slechtste letter van een rooster ligt na het terugzetten mediaan 0,010 cel van haar echte plaats (max. 0,053), en
bij lens of bol papier 0,015 (max. 0,194). De ovaal heeft een straal van 0,42 cel, dus elk lettermidden valt erbinnen.

## Volledige keten

Aandeel woorden dat juist gemarkeerd wordt, van camerabeeld tot markering. Een gemist rooster telt als 0.

| Conditie | Woorden juist |
|---|---|
| **Totaal (5632 woorden)** | **95,8%** |
| echt_basis, echt_kantel_25, echt_schaduw | 100,0% |
| echt_hele_pagina | 99,3% |
| echt_combinatie | 99,2% |
| basis, kantel_40, rotatie, extra_kader, lens, gebogen | 100,0% |
| kantel_25, dun_kader, donkere_tafel | 99,6% |
| combinatie | 98,8% |
| schaduw, donker_ruis | 97,5% |
| hele_pagina_extra_kader | 95,4% |
| lichtverloop, onscherp | 95,0% |
| hele_pagina | 91,2% |
| vinger | 69,2% |
| bewegingsonscherpte | 65,8% |

De twee zwakste condities zijn te vermijden in het gebruik: geen vinger over het kader, en een scherpe foto nemen.

## Echte foto's

Twee foto's met een gsm van een woordzoeker op een laptopscherm, in [`TestFotos/`](../TestFotos). Meten met
`python -m tools.evalueer_fotos`.

| Foto | Wat erop staat | Rooster | Letters juist | Woorden gevonden |
|---|---|---|---|---|
| test 2 | 16×16, schuin, scherp, moiré van het scherm | 16×16 juist | 256/256 (100%) | 20/20 (100%) |
| test 1 | 16×21, sterk schuin, hele pagina met woordenlijst, onderaan rechts onscherp | 16×21 juist | niet geteld | 23/38 (61%) |

Bij test 2 zijn de letters met de hand vergeleken met de foto. Bij test 1 zijn ze niet geteld: in de onscherpe
hoek kunnen we de letters zelf niet met zekerheid lezen. Alle 23 gevonden woorden liggen op de juiste plaats.

De 15 gemiste woorden van test 1 hebben twee oorzaken:

- **IJ in één vakje.** Deze puzzel zet "IJ" als één letter in een cel, zoals in Nederlandse puzzelboekjes
  gebruikelijk is. Ons programma kent enkel A-Z. 6 van de 15 gemiste woorden bevatten IJ (BIJROLLEN, HUWELIJK,
  LORETTA SCHRIJVER, TERUGKIJKEN, VRIJWILLIGERSWERK, WENDY VAN DIJK). Alternatief: een extra klasse "IJ" in het
  lettermodel en IJ als één teken behandelen in stap 6.
- **Onscherpte.** De gsm stelde scherp op het midden; de rechteronderhoek van het rooster ligt buiten de
  scherptediepte. Daar leest stap 5 veel letters fout. De andere 9 gemiste woorden lopen vermoedelijk door die
  hoek (niet nagegaan, want de oplossing van deze puzzel hebben we niet).

Twee foto's zijn te weinig om een percentage op te baseren, maar ze bevestigen de simulatie: rooster, perspectief en
raster werken op echte foto's, en onscherpte is de zwakste schakel (zoals `bewegingsonscherpte` en `onscherp`
in de testset).

## Besluit

De keten haalt 95,8% op gesimuleerde foto's met lettertypes die ze nooit zag, en minstens 99,2% op onze eigen puzzels.
De belangrijkste afwijkingen van de proposal, telkens op basis van metingen:

| Stap | Proposal | Gekozen | Waarom |
|---|---|---|---|
| 1 | grootste vierhoek | inhoudscontrole | 85,7% → 98,5% gevonden |
| 3 | adaptieve threshold | achtergronddeling | IoU 0,61 → 0,76 |
| 4 | clustering | regelmatig rooster | 96,5% → 100% juist |
| 5 | templates | templates + HOG-k-NN | 64,2% → 80,1% foutloze roosters |

**Wat nog ontbreekt:** een grotere meting op echte foto's, ook van papier. De simulatie kent geen weerspiegeling,
gekreukt papier, kleurzweem of echte autofocus; de twee echte foto's tot nu toe bevestigen dat onscherpte daar
het grootste probleem is.
