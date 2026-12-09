# Woordzoeker-scanner

Michiel Martens en Lennert Engelen

## Doel

Een programma in Python en OpenCV dat een gedrukte woordzoeker op een foto herkent, de letters
uitleest, de woorden uit een woordenlijst zoekt en ze op de originele foto markeert. Per gevonden woord komt
er een foto bij met dat woord en alle vorige gemarkeerd. De nadruk ligt op de image processing.

| Stap | Gekozen methode |
|---|---|
| 1. Rooster vinden | adaptieve threshold, vierhoeken, inhoudscontrole, lokale hoekverfijning |
| 2. Perspectief rechttrekken | homografie, verhouding uit de gemeten celafstand |
| 3. Letters isoleren | achtergronddeling + Otsu, opening, connected components |
| 4. Rasterafmetingen | regelmatig rooster op de letterposities, kwadratische verfijning |
| 5. Letters herkennen | templates + HOG met k-NN |
| 6. Woorden zoeken | 8 richtingen, met beperkte fouttolerantie |
| 7. Markeren | inverse homografie naar het originele beeld |

## Demo

![Markeringen per woord](docs/afbeeldingen/stap7.jpg)

*Eerste, middelste en laatste foto van twee reeksen. De puzzel is echt, de camera gesimuleerd.*

![Gevonden rooster en rechtgetrokken resultaat](docs/afbeeldingen/stap1_2.png)

*Stap 1 en 2: gevonden kader (links) en rechtgetrokken rooster (rechts).*

![Gevonden rooster, geïsoleerde letters en raster](docs/afbeeldingen/stap3_4.png)

*Stap 3 en 4: gevonden kader, geïsoleerde letterinkt, raster met een vak per letter.*

## Gebruik

Nodig: Python met OpenCV 5 en een foto van een woordzoeker met een kader. Het volledige kader moet in beeld
zijn. In `Woordzoekers/` staan vier voorbeelden.

```
pip install -r requirements.txt
python scanner.py --beeld Woordzoekers/huisdieren_woordzoeker.png
python scanner.py --beeld mijn_foto.jpg --woorden woordenlijsten/voetbal.txt
python demo.py --beeld Woordzoekers/huisdieren_woordzoeker.png
```

`scanner.py` bewaart per puzzel een map in `resultaten/scans`: de originele foto en per gevonden woord een foto.
De woordenlijsten staan in `woordenlijsten/`, met een woord per regel; het programma kiest zelf de lijst die het
best past (of geef er een met `--woorden`). `demo.py` bewaart de tussenbeelden van stap 1 tot 4 in
`resultaten/demo`.

## Meten en testen

```
python -m tools.maak_testset --per-conditie 20 --seed 2026
python -m tools.evalueer
python -m tools.evalueer_stap3_4
python -m tools.evalueer_stap5_7
python -m tools.evalueer_fotos
python -m unittest
```

`python -m tools.maak_letters` bouwt het lettermodel opnieuw op. De testset en het lettermodel gebruiken
lettertypes uit `C:/Windows/Fonts`; het programma zelf heeft die niet nodig.

## Links

- [Opstelling](docs/OPSTELLING.md): wat hebben we geprobeerd, waarom en hoe? Begint met een overzicht van alle
  gebruikte image processing-technieken.
- [Resultaten](docs/RESULTATEN.md): hoe hebben we geëvalueerd en wat zijn de resultaten?
- Code per stap: [1](woordzoeker/rooster.py), [2](woordzoeker/perspectief.py), [3](woordzoeker/letters.py),
  [4](woordzoeker/raster.py), [5](woordzoeker/herkenning.py), [6](woordzoeker/zoeken.py),
  [7](woordzoeker/markeren.py), [hoofdprogramma](scanner.py)
- Meten: [testset](tools/maak_testset.py), [lettermodel](tools/maak_letters.py), [stap 1-2](tools/evalueer.py),
  [stap 3-4](tools/evalueer_stap3_4.py), [stap 5-7](tools/evalueer_stap5_7.py),
  [echte foto's](tools/evalueer_fotos.py) op de foto's in [TestFotos](TestFotos)
