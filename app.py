import os
import threading

import pydeck as pdk
import streamlit as st

from edd.datos_lima import cargar_grafo
from edd.dijkstra import CRITERIOS, UNIDADES, ruta_simple
from edd.rutas_multiples import ruta_personalizada, ruta_varios_destinos

PBF = "peru-latest.osm.pbf"
BBOX = (-77.20, -12.45, -76.75, -11.95)  # zona amplia de Lima
MAX_VIAS = 30_000


@st.cache_resource
def obtener_grafo():
    return cargar_grafo()


def cargar_calles():
    # carga opcional de calles desde el .pbf
    estado = {"vias": [], "fin": False}
    if not os.path.exists(PBF):
        estado["fin"] = True
        estado["error"] = "No se encontro el archivo .pbf, se muestra solo la ruta."
        return estado

    def cargar():
        try:
            import osmium

            x0, y0, x1, y1 = BBOX
            fp = (
                osmium.FileProcessor(PBF, osmium.osm.WAY)
                .with_locations()
                .with_filter(osmium.filter.KeyFilter("highway"))
            )
            for way in fp:
                if len(estado["vias"]) >= MAX_VIAS:
                    break
                pts = [(n.lon, n.lat) for n in way.nodes if n.location.valid()]
                if any(x0 <= lon <= x1 and y0 <= lat <= y1 for lon, lat in pts):
                    estado["vias"].append({"path": pts})
            estado["fin"] = True
        except Exception as e:
            estado["fin"] = True
            estado["error"] = "No se pudo cargar el .pbf: " + str(e)

    threading.Thread(target=cargar, daemon=True).start()
    return estado


@st.cache_resource
def iniciar_calles():
    return cargar_calles()


def coords_camino(grafo, camino):
    puntos = []
    for nombre in camino:
        lugar = grafo.lugares[nombre]
        puntos.append([lugar.lon, lugar.lat])
    return puntos


def mostrar_resultado(grafo, resultado):
    if not resultado["ok"]:
        st.error(resultado["mensaje"])
        return None

    # mostrar orden si existe
    if "orden" in resultado:
        st.write("**Orden de visita:**", " -> ".join(resultado["orden"]))

    st.write("**Recorrido:**", " -> ".join(resultado["camino"]))
    unidad = UNIDADES[resultado["criterio"]]
    st.write("**Costo total:**", resultado["costo"], unidad)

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

    return coords_camino(grafo, resultado["camino"])


def dibujar_mapa(grafo, ruta_coords):
    estado = iniciar_calles()
    vias = list(estado.get("vias", []))

    capas = []
    # capa opcional de calles OSM
    if len(vias) > 0:
        capas.append(pdk.Layer(
            "PathLayer", vias, get_path="path",
            get_color=[180, 180, 200], width_min_pixels=1,
        ))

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

    if "error" in estado:
        st.info(estado["error"])
    elif not estado.get("fin", False):
        st.caption("Cargando calles del .pbf...")


# ---- interfaz ----
st.title("Rutas turisticas de Lima")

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
