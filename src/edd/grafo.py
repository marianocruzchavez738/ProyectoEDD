# grafo.py - clases basicas para representar el mapa de lugares

CRITERIOS = ["distancia", "tiempo", "precio", "seguridad"]


class Lugar:
    def __init__(self, nombre, lat, lon, riesgo):
        if not nombre or not str(nombre).strip():
            raise ValueError("El nombre no puede estar vacio.")
        if riesgo < 1 or riesgo > 5:
            raise ValueError("El riesgo debe estar entre 1 y 5.")
        self.nombre = str(nombre).strip()
        self.lat = float(lat)
        self.lon = float(lon)
        self.riesgo = int(riesgo)


class Conexion:
    def __init__(self, destino, pesos):
        self.destino = destino
        self.pesos = dict(pesos)
        # validar que esten los criterios y pesos positivos
        for c in CRITERIOS:
            if c not in self.pesos:
                raise ValueError("Falta el peso: " + c)
            if self.pesos[c] <= 0:
                raise ValueError("El peso debe ser mayor a 0: " + c)

    def obtener_peso(self, criterio):
        return self.pesos[criterio]


class Grafo:
    def __init__(self):
        self.adyacencia = {}  # nombre -> lista de Conexion
        self.lugares = {}     # nombre -> Lugar

    def existe_lugar(self, nombre):
        return nombre in self.adyacencia

    def agregar_lugar(self, nombre, lat=0.0, lon=0.0, riesgo=1):
        # si ya existe, rechazar por nombre unico
        if nombre in self.lugares:
            raise ValueError("El lugar ya existe: " + nombre)
        lugar = Lugar(nombre, lat, lon, riesgo)
        self.lugares[lugar.nombre] = lugar
        self.adyacencia[lugar.nombre] = []
        return lugar

    def obtener_vecinos(self, nombre):
        return self.adyacencia[nombre]

    def agregar_conexion(self, a, b, pesos):
        if not self.existe_lugar(a):
            raise ValueError("No existe el lugar: " + a)
        if not self.existe_lugar(b):
            raise ValueError("No existe el lugar: " + b)
        if a == b:
            raise ValueError("No se puede conectar un lugar consigo mismo.")

        # evitar conexion duplicada
        for c in self.adyacencia[a]:
            if c.destino == b:
                raise ValueError("La conexion ya existe: " + a + " - " + b)

        # se crean dos objetos Conexion con los mismos pesos (bidireccional)
        pesos_copia = dict(pesos)
        self.adyacencia[a].append(Conexion(b, pesos_copia))
        self.adyacencia[b].append(Conexion(a, dict(pesos_copia)))
