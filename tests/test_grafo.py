# Pruebas del grafo, rutas con datos reales y pruebas aleatorias grandes.
import itertools
import random

from edd.grafo import Grafo, Lugar, Conexion, CRITERIOS
from edd.datos_lima import cargar_grafo, LUGARES
from edd.dijkstra import ruta_simple, dijkstra
from edd.rutas_multiples import ruta_varios_destinos, ruta_personalizada, unir_tramos, MAX_DESTINOS

INF = float("inf")


def floyd(g, criterio):
    # costos minimos entre todos los pares (referencia independiente)
    nodos = list(g.adyacencia.keys())
    d = {a: {b: (0 if a == b else INF) for b in nodos} for a in nodos}
    for a in nodos:
        for c in g.obtener_vecinos(a):
            d[a][c.destino] = min(d[a][c.destino], c.obtener_peso(criterio))
    for k in nodos:
        for i in nodos:
            dik = d[i][k]
            if dik == INF:
                continue
            for j in nodos:
                nd = dik + d[k][j]
                if nd < d[i][j]:
                    d[i][j] = nd
    return d


def costo_camino(g, camino, criterio):
    total = 0
    for a, b in zip(camino, camino[1:]):
        pesos = [c.obtener_peso(criterio) for c in g.obtener_vecinos(a) if c.destino == b]
        assert pesos, "arista inexistente " + a + "-" + b
        total += min(pesos)
    return total


# ---- 1) Validaciones del grafo ----

def test_validaciones_grafo():
    g = Grafo()
    g.agregar_lugar("A", 0, 0, 1)

    # nombre unico
    try:
        g.agregar_lugar("A", 1, 1, 2)
        assert False, "debio rechazar nombre duplicado"
    except ValueError:
        pass

    # riesgo fuera de rango
    try:
        g.agregar_lugar("B", 0, 0, 0)
        assert False, "debio rechazar riesgo 0"
    except ValueError:
        pass
    try:
        g.agregar_lugar("B", 0, 0, 6)
        assert False, "debio rechazar riesgo 6"
    except ValueError:
        pass

    # pesos <= 0
    g.agregar_lugar("B", 0, 0, 2)
    try:
        g.agregar_conexion("A", "B", {"distancia": 0, "tiempo": 1, "precio": 1, "seguridad": 1})
        assert False, "debio rechazar peso 0"
    except ValueError:
        pass
    try:
        g.agregar_conexion("A", "B", {"distancia": -1, "tiempo": 1, "precio": 1, "seguridad": 1})
        assert False, "debio rechazar peso negativo"
    except ValueError:
        pass

    # conexion valida bidireccional con mismos pesos
    pesos = {"distancia": 1.5, "tiempo": 3.0, "precio": 4.0, "seguridad": 1.5}
    g.agregar_conexion("A", "B", pesos)
    vecinos_a = g.obtener_vecinos("A")
    vecinos_b = g.obtener_vecinos("B")
    assert len(vecinos_a) == 1 and vecinos_a[0].destino == "B"
    assert len(vecinos_b) == 1 and vecinos_b[0].destino == "A"
    for c in CRITERIOS:
        assert vecinos_a[0].obtener_peso(c) == pesos[c]
        assert vecinos_b[0].obtener_peso(c) == pesos[c]

    # no duplicar conexion
    try:
        g.agregar_conexion("A", "B", pesos)
        assert False, "debio rechazar conexion duplicada"
    except ValueError:
        pass

    print("OK validaciones grafo")


# ---- 2) Rutas con grafo real contra Floyd-Warshall ----

def test_rutas_grafo_real():
    g = cargar_grafo()
    nombres = list(g.adyacencia.keys())
    assert len(nombres) >= 15

    # verificar conexo: desde cualquier nodo se llega a todos
    costo, _ = dijkstra(g, nombres[0], "distancia")
    for n in nombres:
        assert costo[n] < INF, "grafo no conexo en " + n

    for criterio in CRITERIOS:
        ref = floyd(g, criterio)

        # ruta_simple para algunos pares
        pares = [("Plaza Mayor de Lima", "Larcomar"),
                 ("Museo Larco", "Punta Negra"),
                 ("Fortaleza del Real Felipe", "Pantanos de Villa")]
        for origen, destino in pares:
            r = ruta_simple(g, origen, destino, criterio)
            esperado = ref[origen][destino]
            assert r["ok"], r["mensaje"]
            assert abs(r["costo"] - esperado) < 1e-6, (criterio, origen, destino, r["costo"], esperado)
            assert r["camino"][0] == origen and r["camino"][-1] == destino
            assert abs(costo_camino(g, r["camino"], criterio) - esperado) < 1e-6

        # ruta_varios_destinos
        origen = "Plaza Mayor de Lima"
        destinos = ["Parque Kennedy", "Museo Larco", "Barranco Puente de los Suspiros"]
        mejor = INF
        for orden in itertools.permutations(destinos):
            c, act = 0, origen
            for s in orden:
                c += ref[act][s]
                act = s
            mejor = min(mejor, c)
        r = ruta_varios_destinos(g, origen, destinos, criterio)
        assert r["ok"], r["mensaje"]
        assert abs(r["costo"] - mejor) < 1e-6
        assert abs(costo_camino(g, r["camino"], criterio) - mejor) < 1e-6
        assert sorted(r["orden"]) == sorted(destinos)

        # ruta_personalizada
        orden = ["Museo de Arte de Lima", "Parque El Olivar", "Larcomar"]
        puntos = [origen] + orden
        esperado = sum(ref[a][b] for a, b in zip(puntos, puntos[1:]))
        r = ruta_personalizada(g, origen, orden, criterio)
        assert r["ok"], r["mensaje"]
        assert abs(r["costo"] - esperado) < 1e-6
        assert abs(costo_camino(g, r["camino"], criterio) - esperado) < 1e-6
        assert r["camino"][0] == origen and r["camino"][-1] == orden[-1]

    print("OK rutas grafo real vs Floyd-Warshall")


# ---- 3) Pruebas aleatorias con 100 y 200 nodos ----

def grafo_aleatorio(n, semilla):
    rnd = random.Random(semilla)
    g = Grafo()
    nombres = ["N" + str(i) for i in range(n)]
    for nombre in nombres:
        # riesgo 1-5, coords ficticias
        g.agregar_lugar(nombre, -12.0 + rnd.random(), -77.0 + rnd.random(), rnd.randint(1, 5))

    # asegurar grafo conexo: cadena base
    for i in range(n - 1):
        a, b = nombres[i], nombres[i + 1]
        pesos = pesos_aleatorios(rnd)
        g.agregar_conexion(a, b, pesos)

    # aristas extra
    extra = n * 2
    intentos = 0
    agregadas = 0
    while agregadas < extra and intentos < extra * 10:
        intentos += 1
        a, b = rnd.sample(nombres, 2)
        # evitar duplicado
        if any(c.destino == b for c in g.obtener_vecinos(a)):
            continue
        g.agregar_conexion(a, b, pesos_aleatorios(rnd))
        agregadas += 1
    return g, nombres


def pesos_aleatorios(rnd):
    return {
        "distancia": float(rnd.randint(1, 20)),
        "tiempo": float(rnd.randint(1, 60)),
        "precio": float(rnd.randint(1, 15)),
        "seguridad": float(rnd.randint(1, 5)),
    }


def test_aleatorios_grandes():
    for n in [100, 200]:
        g, nombres = grafo_aleatorio(n, semilla=n)
        # probar algunos criterios y pares para no hacerlo muy pesado
        rnd = random.Random(n + 1)
        for criterio in ["distancia", "tiempo", "precio", "seguridad"]:
            ref = floyd(g, criterio)
            for _ in range(5):
                a, b = rnd.sample(nombres, 2)
                r = ruta_simple(g, a, b, criterio)
                esperado = ref[a][b]
                assert r["ok"]
                assert abs(r["costo"] - esperado) < 1e-6
                assert abs(costo_camino(g, r["camino"], criterio) - esperado) < 1e-6
        print("OK aleatorio", n, "nodos")


# ---- 4) Repetir test_rutas_multiples con Grafo real ----

def probar_aleatorios_reales():
    # version adaptada de test_rutas_multiples.py usando Grafo real
    rnd = random.Random(7)
    casos = 0
    sin_camino = 0
    for semilla in range(30):
        n = rnd.randint(6, 10)
        # construir grafo aleatorio con clase Grafo real
        g = Grafo()
        nombres = ["L" + str(i) for i in range(n)]
        for nombre in nombres:
            g.agregar_lugar(nombre, rnd.random(), rnd.random(), rnd.randint(1, 5))
        # conexiones aleatorias
        creadas = set()
        for a, b in itertools.combinations(nombres, 2):
            if rnd.random() < 0.4:
                key = tuple(sorted([a, b]))
                if key in creadas:
                    continue
                g.agregar_conexion(a, b, pesos_aleatorios(rnd))
                creadas.add(key)

        for criterio in CRITERIOS:
            ref = floyd(g, criterio)
            k = rnd.randint(2, 4)
            elegidos = rnd.sample(nombres, k + 1)
            origen, destinos = elegidos[0], elegidos[1:]

            # Funcionalidad 2
            mejor = INF
            for orden in itertools.permutations(destinos):
                c, act = 0, origen
                for s in orden:
                    c += ref[act][s]
                    if c == INF:
                        break
                    act = s
                if c < mejor:
                    mejor = c
            r = ruta_varios_destinos(g, origen, destinos, criterio)
            if mejor == INF:
                assert not r["ok"]
                sin_camino += 1
            else:
                assert r["ok"] and abs(r["costo"] - mejor) < 1e-6
                assert abs(costo_camino(g, r["camino"], criterio) - mejor) < 1e-6
                assert sorted(r["orden"]) == sorted(destinos)
            casos += 1

            # Funcionalidad 3
            orden = destinos[:]
            rnd.shuffle(orden)
            puntos = [origen] + orden
            esperado = sum(ref[a][b] for a, b in zip(puntos, puntos[1:]))
            r = ruta_personalizada(g, origen, orden, criterio)
            if esperado == INF:
                assert not r["ok"]
                sin_camino += 1
            else:
                assert r["ok"] and abs(r["costo"] - esperado) < 1e-6
                assert abs(costo_camino(g, r["camino"], criterio) - esperado) < 1e-6
            casos += 1
    return casos, sin_camino


def probar_invalidos_reales():
    # mismos casos invalidos que test_rutas_multiples pero con Grafo real
    g = Grafo()
    for x in "ABCDE":
        g.agregar_lugar(x, 0, 0, 1)
    p = {"distancia": 1.0, "tiempo": 1.0, "precio": 1.0, "seguridad": 1.0}
    g.agregar_conexion("A", "B", p)
    g.agregar_conexion("B", "C", p)
    g.agregar_conexion("D", "E", p)  # D-E aislados de A-B-C

    casos = [
        (ruta_varios_destinos, (g, "A", ["B", "C"], "peso"), "Criterio no valido."),
        (ruta_varios_destinos, (g, "Z", ["B", "C"], "distancia"), "El origen no existe en el mapa."),
        (ruta_varios_destinos, (g, "A", ["B", "Z"], "distancia"), "El destino Z no existe en el mapa."),
        (ruta_varios_destinos, (g, "A", [], "distancia"), "Debe indicar al menos un destino."),
        (ruta_varios_destinos, (g, "A", ["B"], "distancia"), "Debe indicar al menos dos destinos."),
        (ruta_varios_destinos, (g, "A", ["B", "B"], "distancia"), "Los destinos no pueden repetirse."),
        (ruta_varios_destinos, (g, "A", ["A", "B"], "distancia"), "El origen no puede estar entre los destinos."),
        (ruta_varios_destinos, (g, "A", ["B", "D"], "distancia"), "No existe un recorrido que conecte todos los destinos."),
        (ruta_personalizada, (g, "A", [], "distancia"), "Debe indicar al menos un destino."),
        (ruta_personalizada, (g, "A", ["A", "B"], "distancia"), "Dos lugares consecutivos no pueden ser iguales: A."),
        (ruta_personalizada, (g, "A", ["B", "B"], "distancia"), "Dos lugares consecutivos no pueden ser iguales: B."),
        (ruta_personalizada, (g, "A", ["B", "D"], "distancia"), "No existe camino entre B y D."),
        (ruta_personalizada, (g, "A", ["Z"], "distancia"), "El destino Z no existe en el mapa."),
    ]
    for funcion, args, mensaje in casos:
        r = funcion(*args)
        assert not r["ok"] and r["mensaje"] == mensaje, (funcion.__name__, r)

    # limite destinos
    grande = Grafo()
    nombres = ["N" + str(i) for i in range(MAX_DESTINOS + 2)]
    for n in nombres:
        grande.agregar_lugar(n, 0, 0, 1)
    r = ruta_varios_destinos(grande, nombres[0], nombres[1:], "distancia")
    assert not r["ok"] and "maximo" in r["mensaje"]

    # repetido no consecutivo valido
    r = ruta_personalizada(g, "A", ["B", "A"], "distancia")
    assert r["ok"] and r["camino"] == ["A", "B", "A"] and r["costo"] == 2

    assert unir_tramos([["A", "B"], ["B", "C", "D"], ["D", "E"]]) == ["A", "B", "C", "D", "E"]
    return len(casos) + 3


def test_rutas_multiples_con_grafo_real():
    n_inv = probar_invalidos_reales()
    print("Casos invalidos reales correctos:", n_inv)
    n, sin = probar_aleatorios_reales()
    print("Casos aleatorios reales correctos:", n, "sin camino:", sin)


if __name__ == "__main__":
    test_validaciones_grafo()
    test_rutas_grafo_real()
    test_aleatorios_grandes()
    test_rutas_multiples_con_grafo_real()
    print("TODO OK")
