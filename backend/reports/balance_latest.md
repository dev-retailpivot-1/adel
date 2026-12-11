# Balance de economía · simulación ampliada

- Partidas mixtas IA: **200** · perfiles de estrés: **60** cada uno
- Rondas por partida (media): 13.0

## Estrategias IA (partidas mixtas)
| Estrategia | Victorias | IC 95 % | Score | Deuda media | % con deuda | % daño grave | Var. NPV |
|---|---|---|---|---|---|---|---|
| cautious | 39.0 % | [32.5, 45.9] | 68.43 | 0.0 $M | 0.0 % | 0.0 % | 1520.06 |
| aggressive | 21.0 % | [15.9, 27.2] | 64.92 | 0.0 $M | 0.0 % | 16.5 % | 765.92 |
| opportunist | 40.0 % | [33.5, 46.9] | 67.84 | 0.0 $M | 0.0 % | 0.0 % | 1342.94 |
- Máximo: **40.0 %** · equilibrado (≤40 %): sí

## Perfiles de estrés (humano sintético vs dos cautelosos)
| Perfil | Victorias | IC 95 % | Score | Deuda media | % con deuda | % daño grave | Var. NPV |
|---|---|---|---|---|---|---|---|
| todo_a | 43.3 % | [31.6, 55.9] | 62.54 | 22.55 $M | 38.3 % | 0.0 % | 5560.82 |
| todo_b | 43.3 % | [31.6, 55.9] | 68.48 | 0.0 $M | 0.0 % | 0.0 % | 2006.06 |
| todo_c | 0.0 % | [0.0, 6.0] | 52.3 | 0.0 $M | 0.0 % | 100.0 % | 19.27 |
| random | 1.7 % | [0.3, 8.9] | 61.35 | 0.0 $M | 0.0 % | 26.7 % | 300.42 |

## Deuda y daño globales (partidas mixtas)
- Grupos en deuda: 0 (0.0 %) · deuda media: 0.0 $M
- Grupos con explosión: 33 (5.5 %)
- Eventos por etapa: {'travesia': 33, 'minado': 0, 'vuelta': 0}

## Distribución del score por criterio (mixtas)
| Criterio | Media | Varianza | Min | Max |
|---|---|---|---|---|
| score | 67.07 | 22.57 | 50.1 | 76.3 |
| npv | -23.83 | 1257.16 | -62.75 | 46.09 |
| seguridad | 98.62 | 32.48 | 75.0 | 100.0 |
| reputacion | 48.08 | 63.67 | 15.0 | 50.0 |
| calibracion | 90.04 | 18.87 | 73.0 | 99.2 |

## Economía
- Ingresos medios: 59.03 $M · toneladas medias: 121.97 t
- Producción media: 121.97 t · presupuesto final medio: 79.71 $M
