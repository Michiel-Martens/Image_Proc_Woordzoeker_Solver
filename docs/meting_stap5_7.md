# Meting stap 5 tot 7

453 roosters, 93337 letters.

## Stap 5: totaal

| methode | letters juist | rooster foutloos | tijd per rooster (ms) |
|---|---|---|---|
| template (zacht) | 97.81% | 64.2% | 2 |
| template (binair) | 97.08% | 57.6% | 2 |
| hog_knn (zacht) | 97.36% | 71.5% | 49 |
| hog_knn (binair) | 96.16% | 41.5% | 47 |
| hog_svm (zacht) | 96.19% | 47.0% | 22 |
| hog_svm (binair) | 94.69% | 26.7% | 21 |
| hu_knn (zacht) | 66.98% | 0.0% | 21 |
| hu_knn (binair) | 66.00% | 0.0% | 21 |
| combi (zacht) | 98.25% | 80.1% | 51 |
| combi (binair) | 97.70% | 70.9% | 50 |

## Stap 5: letters juist per lettertype en conditie (zachte inkt)

| groep | template | hog_knn | hog_svm | hu_knn | combi |
|---|---|---|---|---|---|
| font arial | 99.55% | 99.96% | 99.28% | 79.15% | 99.98% |
| font calibri | 99.84% | 99.85% | 99.79% | 86.61% | 99.87% |
| font comic | 99.28% | 98.88% | 97.00% | 54.23% | 99.44% |
| font cour | 91.65% | 89.29% | 86.08% | 43.69% | 92.76% |
| font echt | 99.16% | 99.14% | 98.67% | 61.03% | 99.56% |
| font georgia | 96.15% | 94.73% | 92.28% | 66.69% | 96.30% |
| font tahoma | 98.82% | 96.97% | 94.90% | 79.90% | 98.78% |
| font times | 95.72% | 96.77% | 96.02% | 63.43% | 97.09% |
| font verdana | 98.23% | 97.79% | 97.61% | 79.95% | 98.54% |
| basis | 99.45% | 99.83% | 98.91% | 74.81% | 100.00% |
| kantel_25 | 99.56% | 99.74% | 99.00% | 77.66% | 99.85% |
| kantel_40 | 99.77% | 99.94% | 99.23% | 77.73% | 99.97% |
| rotatie | 99.61% | 99.82% | 98.99% | 75.14% | 100.00% |
| lichtverloop | 99.50% | 99.55% | 98.85% | 72.18% | 99.78% |
| schaduw | 98.61% | 98.85% | 97.49% | 69.06% | 99.01% |
| donker_ruis | 98.83% | 98.64% | 97.69% | 69.74% | 99.37% |
| onscherp | 93.36% | 95.04% | 92.33% | 59.03% | 95.75% |
| dun_kader | 99.60% | 99.73% | 98.82% | 74.69% | 99.92% |
| extra_kader | 99.77% | 99.81% | 98.84% | 75.37% | 100.00% |
| donkere_tafel | 99.32% | 99.54% | 98.36% | 69.28% | 99.50% |
| combinatie | 99.63% | 99.57% | 98.70% | 67.51% | 99.91% |
| hele_pagina | 95.28% | 95.70% | 94.62% | 62.98% | 96.08% |
| hele_pagina_extra_kader | 96.94% | 97.59% | 97.06% | 62.79% | 97.87% |
| lens | 99.76% | 99.79% | 98.62% | 72.54% | 99.92% |
| gebogen | 99.75% | 99.62% | 98.27% | 66.92% | 99.97% |
| vinger | 99.40% | 99.81% | 99.55% | 77.48% | 99.78% |
| bewegingsonscherpte | 78.34% | 65.25% | 58.22% | 46.47% | 78.05% |
| echt_basis | 100.00% | 100.00% | 99.84% | 63.19% | 100.00% |
| echt_kantel_25 | 100.00% | 100.00% | 99.68% | 67.42% | 100.00% |
| echt_hele_pagina | 98.90% | 98.12% | 98.02% | 56.94% | 99.15% |
| echt_schaduw | 99.91% | 100.00% | 99.85% | 59.57% | 100.00% |
| echt_combinatie | 97.13% | 97.67% | 96.14% | 58.75% | 98.71% |

## Stap 5: kwartslag

Rechtop herkend: 100.0%. Gedraaide letters juist teruggedraaid: 100.0%.

## Stap 5: vaakste verwarringen met combi (zacht)

- E gelezen als F: 64
- L gelezen als I: 54
- R gelezen als B: 48
- E gelezen als B: 43
- M gelezen als N: 38
- C gelezen als I: 38
- T gelezen als I: 37
- Y gelezen als V: 36
- T gelezen als J: 33
- B gelezen als S: 25
- I gelezen als J: 23
- T gelezen als F: 22

## Stap 6: woorden gevonden op de juiste plaats

| zoekmethode | woorden juist | fout geplaatst | afwezig woord toch gemeld |
|---|---|---|---|
| exact | 95.8% | 0.0% | 0.00% |
| tolerant | 97.3% | 0.0% | 0.02% |

Zoektijd per woord: 0.3 ms.

## Stap 7: afstand tussen gemarkeerd en echt lettermidden in het camerabeeld (cel, mediaan / max van de slechtste letter)

| methode | vlak | krom |
|---|---|---|
| raster uit stap 4 + inverse homografie | 0.010 / 0.053 | 0.015 / 0.194 |
| kader gelijk verdelen + inverse homografie | 0.093 / 0.930 | 0.208 / 0.634 |

## Volledige keten: woorden juist gemarkeerd, per conditie (mislukte roosters tellen als 0)

| conditie | woorden juist | aantal |
|---|---|---|
| basis | 100.0% | 240 |
| kantel_25 | 99.6% | 240 |
| kantel_40 | 100.0% | 240 |
| rotatie | 100.0% | 240 |
| lichtverloop | 95.0% | 240 |
| schaduw | 97.5% | 240 |
| donker_ruis | 97.5% | 240 |
| onscherp | 95.0% | 240 |
| dun_kader | 99.6% | 240 |
| extra_kader | 100.0% | 240 |
| donkere_tafel | 99.6% | 240 |
| combinatie | 98.8% | 240 |
| hele_pagina | 91.2% | 240 |
| hele_pagina_extra_kader | 95.4% | 240 |
| lens | 100.0% | 240 |
| gebogen | 100.0% | 240 |
| vinger | 69.2% | 240 |
| bewegingsonscherpte | 65.8% | 240 |
| echt_basis | 100.0% | 238 |
| echt_kantel_25 | 100.0% | 285 |
| echt_hele_pagina | 99.3% | 278 |
| echt_schaduw | 100.0% | 257 |
| echt_combinatie | 99.2% | 254 |
| **totaal** | 95.8% | 5632 |
