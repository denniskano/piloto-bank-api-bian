# Piloto OFB × BIAN v14

Parser OpenAPI y score de alineación entre el catálogo de **Open Finance Brasil** y los Service Domains de **BIAN v14**.

OFB es la muestra de este piloto. El objeto de la tesis sigue siendo el contrato OpenAPI bancario. No hay YAML de un banco emisor, no se inventa un Service Domain y no se puntúan las 38 APIs contra los 258 dominios.

| | BIAN v14 | Open Finance Brasil | Total |
|--|----------|---------------------|-------|
| Contratos | 258 | 38 | 296 |
| Operaciones | 4 580 | 160 | 4 740 |

Instancias oficiales: I1–I6 (n = 7). I1 con I2, e I3a con I3b, comparten el mismo YAML de OFB. I6 (`enrollments` 2.1.0 × Payment Order Initiation) es un control negativo: no comparte recurso.

| ID | OFB | BIAN |
|----|-----|------|
| I1 | `accounts` 2.4.2 | Savings Account |
| I2 | el mismo YAML | Current Account |
| I3a | `opendata-accounts` 1.0.1 | Savings Account |
| I3b | el mismo YAML | Current Account |
| I4 | `payments` 4.0.0 | Payment Order Initiation |
| I5 | `automatic-payments` 2.0.0 | Payment Order Initiation |
| I6 | `enrollments` 2.1.0 | Payment Order Initiation |

## Cómo reproducirlo

Python 3.11 o superior. Desde la raíz del repositorio:

```bash
git clone https://github.com/denniskano/piloto-bank-api-bian.git
cd piloto-bank-api-bian
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
```

`pip install -e ".[figures]"` instala matplotlib y Pillow, solo para regenerar los PNG. El score no los necesita.

El orden importa. Cada paso lee la salida del anterior. Los CSV del parser no vienen en el clon: hay que generarlos.

```bash
python -m ofb_bian.procesar_openapi
python -m ofb_bian.matching_v0
python -m ofb_bian.matching_s1
python -m ofb_bian.mapa_ofb_bian
```

En el `Makefile`: `make parse`, `make match-v0`, `make match-s1`, `make mapa`.

| Paso | Qué hace | Dónde queda |
|------|----------|-------------|
| `procesar_openapi` | Lee `data/` y firma OE1 (296/296) | `results/consolidado/`, `results/por_contrato/` |
| `matching_v0` | I1–I6: E greedy, S léxico, C de CR/BQ | `results/matching/` |
| `matching_s1` | Coseno MiniLM sobre los pares que congeló E. La primera vez descarga el modelo | `results/matching_s1/` |
| `mapa_ofb_bian` | Catálogo extra (loans, cards, investments). No sustituye n = 7 | `results/matching/catalogo/MAPA.md` |

Una sola instancia: `python -m ofb_bian.matching_v0 --solo I1`.

Los 296 YAML ya están en el clon. `python -m ofb_bian.descargar_bian` vuelve a bajar los de BIAN desde `bian-official/public`. Los de OFB no tienen descarga: están en `data/ofb/`, tomados de [OpenBanking-Brasil/openapi](https://github.com/OpenBanking-Brasil/openapi).

Los números oficiales de I1–I6, después de correr `matching_s1`, quedan en `results/matching_s1/COMPARACION_V0_V1.md`.

## Arquitectura

Cuatro programas, un paquete (`src/ofb_bian`). No hay servicio ni base de datos. Cada programa escribe archivos que el siguiente lee.

```mermaid
flowchart LR
  yaml["data/ofb y data/bian"] --> parser["procesar_openapi"]
  parser --> csv["results/consolidado"]
  csv --> v0["matching_v0"]
  v0 --> pares["pares estructurales congelados"]
  pares --> s1["matching_s1 MiniLM"]
  v0 --> score["AlignmentScore"]
  s1 --> score
```

![Arquitectura del piloto](figures/arquitectura-piloto.png)

1. **Parser.** `procesar_openapi` abre cada YAML de OpenAPI 3.x y deja una fila por operación: ruta, verbo, `operationId`, esquema y texto (`summary`, `description`). No aplana `allOf`. No copia tags `CR` ni `BQ` al YAML de OFB. Esos tags solo existen en BIAN. La firma OE1 compara lo extraído con lo que el YAML declara y escribe `results/matching/oe1_firma.json`.
2. **Estructural.** `matching_v0` arma pares uno a uno entre las operaciones OFB y las de un Service Domain. Esos pares quedan escritos y no se vuelven a buscar.
3. **Semántico.** Sobre esos pares hay dos SemanticScore. v0 es léxico y corre dentro de `matching_v0`. v1 es MiniLM y corre en `matching_s1`. v1 no abre pares nuevos y no toca E ni C.
4. **Agregación.** `AlignmentScore = (S + E + C) / 3`. El nivel sale de cortes fijos.

`mapa_ofb_bian` es un catálogo aparte, con el baseline v0. No entra en n = 7.

## Modelos que se ejecutan

Ninguno se entrena aquí. No hay clasificador, no hay fine-tuning y no hay un modelo generativo armando el par.

### StructuralScore (E) — reglas, no una red

Un candidato entra si se cumple alguna de estas tres:

- Jaccard del nombre ≥ 0,40
- el último segmento de la ruta OFB toca los tokens del recurso del Service Domain
- el verbo cae en el mismo grupo y el Jaccard del nombre ≥ 0,25

El par vale

`e_pair = 0,40·nombre + 0,25·ruta + 0,20·verbo + 0,15·profundidad`

El verbo vale 1 si es el mismo, 0,5 si ambos son de lectura (`GET`, `HEAD`) o ambos de escritura (`POST`, `PUT`, `PATCH`, `DELETE`), y 0 si cruzan esos grupos. GET y PUT pueden emparejarse: exigir el mismo verbo dejaría a OFB en cero. Si la ruta toca el recurso, la similitud de ruta no baja de 0,80.

El greedy ordena los candidatos por `e_pair` y asigna cada operación una sola vez. La operación OFB sin par entra como 0. **E es la media de `e_pair` sobre todas las operaciones OFB**, incluidos esos ceros.

### SemanticScore v0 — Jaccard y TF-IDF

Solo sobre los pares que armó E. Para cada par,

`s_pair = (Jaccard de tokens + coseno TF-IDF) / 2`

Sin par, el valor de esa fila es 0 y **no entra en la media**. S v0 es la media de `s_pair` de los pares. Es el techo léxico: el texto de OFB está en portugués y el de BIAN en inglés. No usa GPU.

### SemanticScore v1 — MiniLM

Modelo: `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`.

Ya viene entrenado. El script lo carga con `SentenceTransformer`, codifica el texto crudo de cada lado del par, normaliza los vectores y el coseno es el producto punto. La primera ejecución lo descarga de Hugging Face.

S v1 es la media de esos cosenos sobre los mismos pares. E y C se leen del `scores.json` de v0 y no se recalculan. Los cortes 0,45 / 0,55 / 0,65 se guardan como sensibilidad: cuentan cuántos pares pasan el corte. No recortan el S oficial.

### CoverageScore (C)

C es la fracción de tags `CR - …` y `BQ - …` del Service Domain que recibieron al menos un par. Un tag cubierto cuenta una vez, aunque tenga varias operaciones.

### AlignmentScore y nivel

Pesos oficiales iguales: `(S + E + C) / 3`.

La sensibilidad, sin cambiar el score oficial, usa `(0,50, 0,30, 0,20)` y `(0,20, 0,50, 0,30)`.

| Nivel | Corte |
|-------|--------|
| Alta | ≥ 0,80 |
| Media | 0,60–0,79 |
| Baja | 0,40–0,59 |
| Nula | < 0,40 |

Esos cortes son convención de diseño. No salen de etiquetas.

## Resultados ya calculados

OE1 firmado: `results/matching/oe1_firma.json`.

El detalle de I1–I6 está en `results/matching_s1/COMPARACION_V0_V1.md`. I1–I6 no se reemplazan por el catálogo.

Catálogo extra, baseline v0 (`results/matching/catalogo/MAPA.md`):

| OFB | BIAN | Nivel v0 |
|-----|------|----------|
| credit-cards | CreditCard | Baja (0,46) |
| loans | Loan | Nula (0,27) |
| opendata-loans | Loan | Nula (0,28) |
| opendata-creditcards | CreditCard | Nula (0,30) |
| investments | InvestmentAccount | Nula (0,19) |

## Presentación

```bash
cd docs/slides && latexmk -pdf Piloto_OFB_BIAN_slides.tex
```

## Qué no hace

No copia tags CR/BQ al YAML de OFB, no puntúa BIAN contra BIAN, no entrena un clasificador y no usa GPT. El nivel sale de los umbrales de arriba, no de etiquetas a mano.

## Licencia

El código está bajo MIT (`LICENSE`). Los YAML de `data/ofb/` y `data/bian/` siguen con la licencia de Open Finance Brasil y de BIAN.
