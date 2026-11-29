# Proyecto EDD - Rutas turisticas de Lima

Proyecto de Estructura de Datos. Modela lugares turisticos de Lima como un grafo y calcula rutas usando el algoritmo de Dijkstra.

## Funcionalidades

- **Ruta simple**: ruta de menor costo entre un origen y un destino.
- **Ruta con varios destinos**: el sistema prueba los ordenes posibles y elige el de menor costo total.
- **Ruta personalizada**: calcula la ruta respetando el orden indicado por el usuario.

## Criterios de peso

Cada conexion tiene 4 pesos y Dijkstra minimiza el criterio seleccionado:

- **distancia**: kilometros entre lugares (Haversine).
- **tiempo**: minutos estimados, calculados como `distancia / velocidad`.
- **precio**: costo estimado en soles, calculado como `tarifa_base + tarifa_km * distancia`.
- **seguridad**: promedio del riesgo de los dos lugares. El riesgo va de 1 a 5, donde 1 es el menor riesgo; como Dijkstra minimiza, se prefieren rutas con menor riesgo acumulado.

## Estructura

- `app.py`: punto de entrada de la interfaz Streamlit.
- `src/edd/grafo.py`: clases `Lugar`, `Conexion` y `Grafo`.
- `src/edd/datos_lima.py`: carga 18 lugares turisticos de Lima y sus conexiones.
- `src/edd/dijkstra.py`: Dijkstra y ruta simple.
- `src/edd/rutas_multiples.py`: ruta con varios destinos y ruta personalizada.
- `tests/test_grafo.py`: pruebas del grafo y rutas.
- `tests/test_rutas_multiples.py`: pruebas de rutas multiples.

## Requisitos

- Python >= 3.12
- [uv](https://docs.astral.sh/uv/)

## Obtener el mapa OSM (opcional)

La capa de calles del mapa es opcional. Si quieres mostrarla, descarga el archivo de Peru desde Geofabrik:

1. Entra a https://download.geofabrik.de/south-america/peru.html
2. Descarga `peru-latest.osm.pbf`
3. Coloca el archivo en la raiz del proyecto con el nombre `peru-latest.osm.pbf`

Si el archivo no existe, la aplicacion igual funciona y muestra solo la ruta calculada.

## Instalacion

```bash
uv sync
```

## Ejecutar la aplicacion

```bash
uv run streamlit run app.py
```

## Ejecutar tests

```bash
PYTHONPATH=src uv run python tests/test_grafo.py
PYTHONPATH=src uv run python tests/test_rutas_multiples.py
```

También puedes correrlos con pytest si lo tienes instalado:

```bash
uv run python -m pytest
```
