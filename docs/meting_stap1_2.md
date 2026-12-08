# Meting stap 1 en 2

500 beelden, 25 condities.

## Stap 1: totaal

| methode | gevonden | hoekfout mediaan (px) | hoekfout p95 (px) | p95 vlak | p95 krom | vals alarm zonder kader | tijd (ms) |
|---|---|---|---|---|---|---|---|
| adaptief + grootste | 85.7% | 0.89 | 2.15 | 2.17 | 1.42 | 50.0% | 10 |
| otsu + grootste | 62.4% | 0.60 | 2.35 | 2.57 | 1.24 | 50.0% | 4 |
| canny + grootste | 85.9% | 2.32 | 3.92 | 4.01 | 2.72 | 50.0% | 6 |
| adaptief + inhoud | 98.5% | 0.95 | 2.14 | 2.15 | 1.42 | 0.0% | 13 |
| otsu + inhoud | 69.1% | 0.62 | 2.41 | 2.60 | 1.24 | 0.0% | 6 |
| canny + inhoud | 98.3% | 2.41 | 3.88 | 3.92 | 2.72 | 0.0% | 8 |
| adaptief + inhoud, globale verfijning | 98.3% | 0.99 | 3.93 | 2.11 | 10.01 | 0.0% | 13 |
| adaptief + inhoud, zonder verfijning | 98.5% | 1.23 | 2.70 | 2.74 | 1.62 | 0.0% | 11 |

## Stap 1: gevonden per conditie

| conditie | adaptief + grootste | otsu + grootste | canny + grootste | adaptief + inhoud | otsu + inhoud | canny + inhoud |
|---|---|---|---|---|---|---|
| basis | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |
| kantel_25 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |
| kantel_40 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |
| rotatie | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |
| lichtverloop | 100.0% | 0.0% | 100.0% | 95.0% | 0.0% | 95.0% |
| schaduw | 100.0% | 0.0% | 100.0% | 100.0% | 0.0% | 100.0% |
| donker_ruis | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |
| onscherp | 100.0% | 90.0% | 100.0% | 100.0% | 90.0% | 100.0% |
| dun_kader | 100.0% | 80.0% | 100.0% | 100.0% | 80.0% | 100.0% |
| extra_kader | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |
| donkere_tafel | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |
| combinatie | 100.0% | 0.0% | 95.0% | 100.0% | 0.0% | 95.0% |
| hele_pagina | 0.0% | 0.0% | 0.0% | 100.0% | 80.0% | 100.0% |
| hele_pagina_extra_kader | 0.0% | 0.0% | 0.0% | 100.0% | 55.0% | 100.0% |
| lens | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |
| gebogen | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |
| vinger | 70.0% | 85.0% | 80.0% | 70.0% | 85.0% | 80.0% |
| bewegingsonscherpte | 100.0% | 80.0% | 100.0% | 100.0% | 80.0% | 100.0% |
| echt_basis | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |
| echt_kantel_25 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |
| echt_hele_pagina | 0.0% | 0.0% | 0.0% | 100.0% | 20.0% | 90.0% |
| echt_schaduw | 100.0% | 0.0% | 100.0% | 100.0% | 0.0% | 100.0% |
| echt_combinatie | 100.0% | 0.0% | 100.0% | 100.0% | 0.0% | 100.0% |

## Stap 2: afwijking van vierkante cellen (%)

| hoekpunten | methode | mediaan | p95 | max |
|---|---|---|---|---|
| echt | zijden | 0.45 | 9.73 | 32.4 |
| echt | geometrie | 0.03 | 1.36 | 14.8 |
| echt | steek | 0.04 | 0.16 | 1.6 |
| gevonden | zijden | 0.46 | 9.88 | 32.4 |
| gevonden | geometrie | 0.05 | 1.36 | 13.7 |
| gevonden | steek | 0.04 | 0.15 | 1.4 |

## Stap 2: p95-afwijking per conditie (%), gevonden hoekpunten, en restfout

| conditie | zijden | geometrie | steek | restfout mediaan (cel) | restfout max (cel) |
|---|---|---|---|---|---|
| basis | 0.88 | 0.64 | 0.10 | 0.002 | 0.014 |
| kantel_25 | 9.09 | 0.35 | 0.13 | 0.005 | 0.008 |
| kantel_40 | 28.27 | 0.43 | 0.11 | 0.007 | 0.022 |
| rotatie | 0.77 | 0.45 | 0.11 | 0.002 | 0.005 |
| lichtverloop | 1.08 | 0.86 | 0.15 | 0.003 | 0.010 |
| schaduw | 0.92 | 0.49 | 0.11 | 0.003 | 0.023 |
| donker_ruis | 0.64 | 0.20 | 0.11 | 0.003 | 0.009 |
| onscherp | 0.85 | 0.85 | 0.14 | 0.003 | 0.008 |
| dun_kader | 0.61 | 0.51 | 0.15 | 0.002 | 0.009 |
| extra_kader | 0.79 | 0.71 | 0.13 | 0.002 | 0.011 |
| donkere_tafel | 0.88 | 0.47 | 0.13 | 0.002 | 0.023 |
| combinatie | 8.08 | 5.51 | 0.11 | 0.006 | 0.022 |
| hele_pagina | 1.37 | 1.37 | 0.09 | 0.006 | 0.053 |
| hele_pagina_extra_kader | 7.66 | 4.41 | 0.15 | 0.011 | 0.041 |
| lens | 9.53 | 8.69 | 0.81 | 0.086 | 0.241 |
| gebogen | 0.55 | 0.55 | 0.22 | 0.062 | 0.106 |
| vinger | 0.83 | 0.56 | 0.12 | 0.002 | 0.051 |
| bewegingsonscherpte | 1.05 | 0.71 | 0.10 | 0.005 | 0.016 |
| echt_basis | 0.91 | 0.91 | 0.08 | 0.002 | 0.009 |
| echt_kantel_25 | 10.43 | 0.33 | 0.08 | 0.005 | 0.016 |
| echt_hele_pagina | 1.56 | 1.56 | 0.08 | 0.009 | 0.053 |
| echt_schaduw | 0.63 | 0.56 | 0.06 | 0.004 | 0.020 |
| echt_combinatie | 6.89 | 0.15 | 0.04 | 0.009 | 0.024 |

## Niet gevonden met 'adaptief + inhoud'

- lichtverloop_005.jpg: niets gevonden
- vinger_004.jpg: niets gevonden
- vinger_005.jpg: niets gevonden
- vinger_011.jpg: niets gevonden
- vinger_012.jpg: niets gevonden
- vinger_016.jpg: niets gevonden
- vinger_018.jpg: niets gevonden
