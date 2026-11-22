# Piloto OFB × BIAN v14

Parser OpenAPI y score de alineación entre el catálogo de **Open Finance Brasil** y los Service Domains de **BIAN v14**.

OFB es la muestra de este piloto. El objeto de la tesis sigue siendo el contrato OpenAPI bancario. No hay YAML de un banco emisor, no se inventa un Service Domain y no se puntúan las 38 APIs contra los 258 dominios.

| | BIAN v14 | Open Finance Brasil | Total |
|--|----------|---------------------|-------|
| Contratos | 258 | 38 | 296 |
| Operaciones | 4 580 | 160 | 4 740 |

Instancias oficiales: I1–I6 (n = 7). MiniLM solo recalcula SemanticScore sobre los pares que ya congeló el matching v0.

## Estructura

```
src/ofb_bian/     paquete: descarga, parser, matching v0, MiniLM, mapa
data/ofb/         38 YAML de Open Finance Brasil
data/bian/        258 YAML de BIAN v14 (release 14.0.0)
results/matching/          scores v0 de I1–I6
results/matching_s1/       S MiniLM sobre esos pares
results/matching/catalogo/ mapa extra (no sustituye n = 7)
figures/          gráficos y el diagrama de arquitectura
docs/slides/      Beamer y libreto
```

`results/consolidado/` y `results/por_contrato/` los escribe el parser y no se versionan: se regeneran.

## Instalación

Python 3.11 o superior.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[figures]"
```

`figures` instala matplotlib y Pillow, solo para regenerar los PNG. El score no los necesita: `pip install -e .` alcanza.

## Ejecución

Desde la raíz de este repositorio, con el entorno activo. El orden importa: cada paso lee la salida del anterior.

```bash
python -m ofb_bian.procesar_openapi
python -m ofb_bian.matching_v0
python -m ofb_bian.matching_s1
python -m ofb_bian.mapa_ofb_bian
```

Los mismos comandos están en el `Makefile` (`make parse`, `make match-v0`, `make match-s1`, `make mapa`) y como scripts `ofb-procesar`, `ofb-matching-v0`, `ofb-matching-s1`, `ofb-mapa`.

| Paso | Qué hace | Dónde queda |
|------|----------|-------------|
| `procesar_openapi` | Lee `data/` y firma OE1 (296/296) | `results/consolidado/`, `results/por_contrato/` |
| `matching_v0` | I1–I6: E greedy, S léxico, C de CR/BQ | `results/matching/` |
| `matching_s1` | Coseno MiniLM sobre los pares congelados. La primera vez descarga el modelo | `results/matching_s1/` |
| `mapa_ofb_bian` | Catálogo extra (loans, cards, investments) | `results/matching/catalogo/MAPA.md` |

Una sola instancia: `python -m ofb_bian.matching_v0 --solo I1`.

`python -m ofb_bian.descargar_bian` vuelve a bajar los YAML de BIAN desde `bian-official/public`. Los de OFB no tienen descarga: están en `data/ofb/`, tomados de [OpenBanking-Brasil/openapi](https://github.com/OpenBanking-Brasil/openapi).

## Resultados ya calculados

OE1 firmado: `results/matching/oe1_firma.json`.

Catálogo extra, baseline v0 (`results/matching/catalogo/MAPA.md`):

| OFB | BIAN | Nivel v0 |
|-----|------|----------|
| credit-cards | CreditCard | Baja (0,46) |
| loans | Loan | Nula (0,27) |
| opendata-loans | Loan | Nula (0,28) |
| opendata-creditcards | CreditCard | Nula (0,30) |
| investments | InvestmentAccount | Nula (0,19) |

El detalle de I1–I6 está en `results/matching_s1/COMPARACION_V0_V1.md`. I1–I6 no se reemplazan por el catálogo.

## Presentación

```bash
cd docs/slides && latexmk -pdf Piloto_OFB_BIAN_slides.tex
```

Libreto: `docs/slides/LIBRETO_SLIDES.md`.

## Qué no hace

No copia tags CR/BQ al YAML de OFB, no puntúa BIAN contra BIAN, no entrena un clasificador y no usa GPT. El nivel sale de umbrales fijos (0,80 / 0,60 / 0,40), no de etiquetas a mano.
