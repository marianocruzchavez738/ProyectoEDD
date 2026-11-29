# datos_lima.py - lugares turisticos de Lima y construccion del grafo
import math
from .grafo import Grafo

# Velocidad promedio estimada en ciudad (km/h) y tarifas simples
VELOCIDAD_KMH = 25.0
TARIFA_BASE = 2.0
TARIFA_KM = 1.5


def distancia_km(lat1, lon1, lat2, lon2):
    # Haversine para distancia aproximada en km
    r = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (math.sin(dlat / 2) ** 2
         + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2))
         * math.sin(dlon / 2) ** 2)
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return r * c


def calcular_pesos(lugar_a, lugar_b):
    dist = distancia_km(lugar_a.lat, lugar_a.lon, lugar_b.lat, lugar_b.lon)
    # evitar peso cero por coordenadas muy cercanas
    if dist < 0.1:
        dist = 0.1
    tiempo = (dist / VELOCIDAD_KMH) * 60  # minutos
    precio = TARIFA_BASE + TARIFA_KM * dist
    seguridad = (lugar_a.riesgo + lugar_b.riesgo) / 2.0
    return {
        "distancia": round(dist, 3),
        "tiempo": round(tiempo, 3),
        "precio": round(precio, 3),
        "seguridad": round(seguridad, 3),
    }


# 18 lugares turisticos de Lima (nombre, lat, lon, riesgo 1-5)
LUGARES = [
    ("Plaza Mayor de Lima", -12.046374, -77.042793, 2),
    ("Parque Kennedy", -12.121114, -77.030594, 1),
    ("Circuito Magico del Agua", -12.070954, -77.005012, 2),
    ("Larcomar", -12.131860, -77.030540, 1),
    ("Huaca Pucllana", -12.111069, -77.033600, 1),
    ("Museo Larco", -12.072499, -77.070791, 2),
    ("Costa Verde Miraflores", -12.127500, -77.040500, 1),
    ("Barranco Puente de los Suspiros", -12.149180, -77.022520, 2),
    ("Catedral de Lima", -12.045922, -77.030618, 2),
    ("Parque de las Leyendas", -12.068191, -77.088326, 2),
    ("Malecon de Miraflores", -12.119900, -77.046300, 1),
    ("Plaza San Martin", -12.051620, -77.034580, 3),
    ("Museo de Arte de Lima", -12.060520, -77.037030, 2),
    ("Fortaleza del Real Felipe", -12.062410, -77.149160, 3),
    ("Punta Negra", -12.365000, -76.795000, 2),
    ("Pantanos de Villa", -12.212000, -76.991000, 2),
    ("Barranco Malecon", -12.145500, -77.022000, 2),
    ("Parque El Olivar", -12.099400, -77.036500, 1),
]

# Conexiones por nombre (grafo conexo, calles/rutas aproximadas)
CONEXIONES = [
    ("Plaza Mayor de Lima", "Catedral de Lima"),
    ("Plaza Mayor de Lima", "Plaza San Martin"),
    ("Catedral de Lima", "Plaza San Martin"),
    ("Plaza San Martin", "Museo de Arte de Lima"),
    ("Museo de Arte de Lima", "Circuito Magico del Agua"),
    ("Circuito Magico del Agua", "Museo Larco"),
    ("Museo Larco", "Parque de las Leyendas"),
    ("Museo de Arte de Lima", "Parque El Olivar"),
    ("Parque El Olivar", "Huaca Pucllana"),
    ("Huaca Pucllana", "Parque Kennedy"),
    ("Parque Kennedy", "Malecon de Miraflores"),
    ("Malecon de Miraflores", "Larcomar"),
    ("Larcomar", "Costa Verde Miraflores"),
    ("Costa Verde Miraflores", "Barranco Malecon"),
    ("Barranco Malecon", "Barranco Puente de los Suspiros"),
    ("Barranco Puente de los Suspiros", "Pantanos de Villa"),
    ("Pantanos de Villa", "Punta Negra"),
    ("Parque Kennedy", "Larcomar"),
    ("Parque El Olivar", "Parque Kennedy"),
    ("Museo Larco", "Fortaleza del Real Felipe"),
    ("Parque de las Leyendas", "Fortaleza del Real Felipe"),
    ("Huaca Pucllana", "Malecon de Miraflores"),
    ("Circuito Magico del Agua", "Parque El Olivar"),
]


def cargar_grafo():
    g = Grafo()
    for nombre, lat, lon, riesgo in LUGARES:
        g.agregar_lugar(nombre, lat, lon, riesgo)

    for a, b in CONEXIONES:
        la = g.lugares[a]
        lb = g.lugares[b]
        pesos = calcular_pesos(la, lb)
        g.agregar_conexion(a, b, pesos)

    return g
