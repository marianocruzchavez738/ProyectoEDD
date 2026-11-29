import json
import urllib.request

import pydeck as pdk
import streamlit as st

from edd.datos_lima import cargar_grafo
from edd.dijkstra import CRITERIOS, UNIDADES, ruta_simple
from edd.rutas_multiples import ruta_personalizada, ruta_varios_destinos


@st.cache_resource
def obtener_grafo():
    return cargar_grafo()





def coords_camino(grafo, camino):
    puntos = []
    for nombre in camino:
        lugar = grafo.lugares[nombre]
        puntos.append([lugar.lon, lugar.lat])
    return puntos


@st.cache_data(show_spinner=False)
def geometria_calle(lon1, lat1, lon2, lat2):
    # obtiene la geometria por calles usando OSRM (solo para dibujar)
    url = (
        "https://router.project-osrm.org/route/v1/driving/"
        f"{lon1},{lat1};{lon2},{lat2}?overview=full&geometries=geojson"
    )
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "edd-rutas/1.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        coords = data["routes"][0]["geometry"]["coordinates"]
        return [[float(lon), float(lat)] for lon, lat in coords]
    except Exception:
        # si falla, se usa linea recta
        return [[lon1, lat1], [lon2, lat2]]


def coords_camino_calles(grafo, camino):
    if len(camino) < 2:
        return coords_camino(grafo, camino)
    ruta = []
    for i in range(len(camino) - 1):
        a = grafo.lugares[camino[i]]
        b = grafo.lugares[camino[i + 1]]
        tramo = geometria_calle(a.lon, a.lat, b.lon, b.lat)
        if ruta and tramo:
            tramo = tramo[1:]  # evitar punto repetido
        ruta.extend(tramo)
    return ruta


def mostrar_resultado(grafo, resultado):
    if not resultado["ok"]:
        st.error(resultado["mensaje"])
        return None

    # mostrar orden si existe
    if "orden" in resultado:
        st.write("**Orden de visita:**", " -> ".join(resultado["orden"]))

    st.write("**Recorrido:**", " -> ".join(resultado["camino"]))
    unidad = UNIDADES[resultado["criterio"]]
    st.write("**Costo total (aprox):**", resultado["costo"], unidad)

    # mostrar costos por tramo si existen
    if "costos_tramos" in resultado:
        datos = []
        tramos = resultado["tramos"]
        for i, tramo in enumerate(tramos):
            datos.append({
                "Tramo": tramo[0] + " -> " + tramo[-1],
                "Costo": resultado["costos_tramos"][i],
                "Unidad": unidad,
            })
        st.table(datos)

    return coords_camino_calles(grafo, resultado["camino"])


def dibujar_mapa(grafo, ruta_coords):
    capas = []

    # puntos de todos los lugares
    puntos = []
    for nombre, lugar in grafo.lugares.items():
        puntos.append({"nombre": nombre, "pos": [lugar.lon, lugar.lat]})
    capas.append(pdk.Layer(
        "ScatterplotLayer", puntos, get_position="pos",
        get_fill_color=[30, 100, 200], get_radius=35,
        radius_min_pixels=3, radius_max_pixels=6, pickable=True,
    ))

    # resaltar ruta
    if ruta_coords and len(ruta_coords) >= 2:
        capas.append(pdk.Layer(
            "PathLayer", [{"path": ruta_coords}],
            get_path="path", get_color=[255, 60, 60], width_min_pixels=4,
        ))
        capas.append(pdk.Layer(
            "ScatterplotLayer",
            [{"pos": p} for p in ruta_coords],
            get_position="pos", get_fill_color=[255, 60, 60],
            get_radius=45, radius_min_pixels=4, radius_max_pixels=7,
        ))

    # centrar en Lima
    st.pydeck_chart(pdk.Deck(
        layers=capas,
        initial_view_state=pdk.ViewState(latitude=-12.08, longitude=-77.04, zoom=11),
        tooltip={"text": "{nombre}"},
        map_style=None,
    ))


# ---- interfaz ----
st.title("Rutas turisticas (sin tilde) de Lima")

grafo = obtener_grafo()
nombres = sorted(grafo.lugares.keys())

st.sidebar.title("Menu")
tipo = st.sidebar.selectbox(
    "Tipo de ruta",
    ["Ruta Simple", "Ruta con varios destinos", "Ruta personalizada"],
)
criterio = st.sidebar.selectbox("Criterio", CRITERIOS)

if "ruta_coords" not in st.session_state:
    st.session_state["ruta_coords"] = None
if "resultado" not in st.session_state:
    st.session_state["resultado"] = None

enviado = False

if tipo == "Ruta Simple":
    with st.form("form_simple"):
        origen = st.selectbox("Origen", nombres)
        destino = st.selectbox("Destino", nombres, index=min(1, len(nombres) - 1))
        enviado = st.form_submit_button("Calcular ruta")
    if enviado:
        st.session_state["resultado"] = ruta_simple(grafo, origen, destino, criterio)

elif tipo == "Ruta con varios destinos":
    st.sidebar.write("El sistema calcula el mejor orden para visitar los destinos.")
    with st.form("form_varios"):
        origen = st.selectbox("Origen", nombres)
        destinos = st.multiselect("Destinos (2 a 8)", nombres, max_selections=8)
        enviado = st.form_submit_button("Calcular ruta")
    if enviado:
        if len(destinos) < 2:
            st.session_state["resultado"] = {"ok": False, "mensaje": "Debe seleccionar al menos 2 destinos."}
        elif origen in destinos:
            st.session_state["resultado"] = {"ok": False, "mensaje": "El origen no puede estar entre los destinos."}
        elif len(set(destinos)) != len(destinos):
            st.session_state["resultado"] = {"ok": False, "mensaje": "Los destinos no pueden repetirse."}
        else:
            st.session_state["resultado"] = ruta_varios_destinos(grafo, origen, destinos, criterio)

elif tipo == "Ruta personalizada":
    st.sidebar.write("La ruta se calcula en el orden que selecciones.")
    with st.form("form_personalizada"):
        origen = st.selectbox("Origen", nombres)
        destinos = st.multiselect("Destinos en orden (1 a 8)", nombres, max_selections=8)
        final = st.selectbox("Destino final", nombres, index=min(1, len(nombres) - 1))
        enviado = st.form_submit_button("Calcular ruta")
    if enviado:
        lista = list(destinos) + [final]
        if len(destinos) == 0:
            st.session_state["resultado"] = {"ok": False, "mensaje": "Debe seleccionar al menos un destino intermedio."}
        else:
            st.session_state["resultado"] = ruta_personalizada(grafo, origen, lista, criterio)

# mostrar resultado guardado
resultado = st.session_state.get("resultado")
if resultado:
    st.session_state["ruta_coords"] = mostrar_resultado(grafo, resultado)
else:
    st.session_state["ruta_coords"] = None

dibujar_mapa(grafo, st.session_state.get("ruta_coords"))
