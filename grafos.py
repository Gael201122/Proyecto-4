# Título: Grafo y algoritmo de Dijkstra
# Autor: Roberto Gael Torres Cervantes
# Fecha: 01/12/2026
# Descripción: Clases Nodo y Grafo con Dijkstra, lógica base del Proyecto 4
"""Algoritmo de Dijkstra con Programación Orientada a Objetos.

Programación III - 2026B. Encuentra la ruta más barata en un grafo
ponderado. Se reutiliza como lógica de negocio de la interfaz web
(app.py) y se alimenta con los datos que entrega db_handler.py.
"""

import heapq
import math
from typing import Any

Peso = int | float


def validar_peso(valor: object) -> Peso:
    """Convierte el peso a número y lanza ValueError si no es válido."""
    try:
        peso = float(str(valor).strip())
    except ValueError:
        raise ValueError("El peso debe ser un número.") from None
    except (TypeError, OverflowError):
        raise ValueError("El peso no se pudo convertir.") from None
    if not math.isfinite(peso):
        raise ValueError("El peso debe ser un número finito.")
    if peso < 0:
        raise ValueError("Dijkstra no admite pesos negativos")
    return int(peso) if peso.is_integer() else peso


class Nodo:
    """Representa un nodo (estación/ciudad) del grafo."""

    def __init__(self, nombre: str) -> None:
        """Crea un nodo sin vecinos."""
        self.nombre = nombre
        self.vecinos: dict["Nodo", Peso] = {}

    def agregar_vecino(self, vecino: "Nodo", peso: Peso) -> None:
        """Registra una conexión hacia otro nodo con su peso."""
        self.vecinos[vecino] = peso

    def __repr__(self) -> str:
        """Texto corto para depuración."""
        return f"Nodo({self.nombre})"


class Grafo:
    """Grafo ponderado no dirigido."""

    def __init__(self) -> None:
        """Crea un grafo vacío."""
        self.nodos: dict[str, Nodo] = {}
        # Detalle del último Dijkstra (lo usa la tabla de la interfaz)
        self.pasos: list[dict[str, Any]] = []

    def agregar_nodo(self, nombre: str) -> Nodo:
        """Crea el nodo si no existe y lo devuelve."""
        if nombre not in self.nodos:
            self.nodos[nombre] = Nodo(nombre)
        return self.nodos[nombre]

    def nombre_canonico(self, texto: str | None) -> str:
        """Devuelve el nombre ya registrado que coincide sin importar
        mayúsculas, o el texto limpio si el nodo todavía no existe."""
        nombre = (texto or "").strip()
        for existente in self.nodos:
            if existente.lower() == nombre.lower():
                return existente
        return nombre

    def validar_arista(self, origen: str | None, destino: str | None,
                       peso: object) -> tuple[str, str, Peso]:
        """Valida una conexión y la devuelve limpia (origen, destino, peso).

        Lanza ValueError si falta un nodo, si son iguales o si el peso
        no es un número válido.
        """
        nombre_origen = self.nombre_canonico(origen)
        nombre_destino = self.nombre_canonico(destino)
        if not nombre_origen or not nombre_destino:
            raise ValueError("Origen y destino no pueden estar vacíos.")
        if nombre_origen.lower() == nombre_destino.lower():
            raise ValueError("Origen y destino deben ser distintos.")
        return nombre_origen, nombre_destino, validar_peso(peso)

    def agregar_arista(self, origen: str, destino: str,
                       peso: object) -> None:
        """Agrega una conexión en ambos sentidos (grafo no dirigido)."""
        origen, destino, peso = self.validar_arista(origen, destino, peso)
        a = self.agregar_nodo(origen)
        b = self.agregar_nodo(destino)
        a.agregar_vecino(b, peso)
        b.agregar_vecino(a, peso)

    def resolver_nodo(self, texto: str | None) -> str:
        """Devuelve el nombre del nodo o lanza KeyError si no existe."""
        nombre = self.nombre_canonico(texto)
        if nombre not in self.nodos:
            raise KeyError(f"El nodo '{(texto or '').strip()}' no existe.")
        return nombre

    def nombres(self) -> list[str]:
        """Lista de nombres de nodos en el orden en que se registraron."""
        return list(self.nodos)

    def peso(self, origen: str, destino: str) -> Peso:
        """Peso de la conexión directa entre dos nodos."""
        return self.nodos[origen].vecinos[self.nodos[destino]]

    def aristas(self) -> list[tuple[str, str, Peso]]:
        """Lista de conexiones únicas como tuplas (origen, destino, peso)."""
        vistas: set[frozenset[str]] = set()
        resultado: list[tuple[str, str, Peso]] = []
        for nodo in self.nodos.values():
            for vecino, peso in nodo.vecinos.items():
                par = frozenset((nodo.nombre, vecino.nombre))
                if par not in vistas:
                    vistas.add(par)
                    resultado.append((nodo.nombre, vecino.nombre, peso))
        return resultado

    def dijkstra(self, origen: str,
                 destino: str) -> tuple[float, list[str]]:
        """Devuelve (distancia_total, ruta) o (inf, []) si no hay camino."""
        if origen not in self.nodos or destino not in self.nodos:
            raise KeyError("Origen o destino no existe en el grafo")

        self.pasos = []
        inicio = self.nodos[origen]
        fin = self.nodos[destino]

        distancias = {n: float("inf") for n in self.nodos.values()}
        previo: dict[Nodo, Nodo] = {}
        distancias[inicio] = 0
        # (distancia, nombre) evita comparar objetos Nodo
        cola: list[tuple[float, str]] = [(0, inicio.nombre)]
        visitados: set[Nodo] = set()

        while cola:
            dist_actual, nombre = heapq.heappop(cola)
            actual = self.nodos[nombre]
            if actual in visitados:
                continue
            visitados.add(actual)
            # Estado al fijar cada nodo (tabla paso a paso de la interfaz)
            self.pasos.append({
                "visita": nombre,
                "dist": {n.nombre: d for n, d in distancias.items()},
                "fijos": {n.nombre for n in visitados},
            })
            if actual is fin:
                break
            for vecino, peso in actual.vecinos.items():
                nueva = dist_actual + peso
                if nueva < distancias[vecino]:
                    distancias[vecino] = nueva
                    previo[vecino] = actual
                    heapq.heappush(cola, (nueva, vecino.nombre))

        if distancias[fin] == float("inf"):
            return float("inf"), []

        ruta: list[str] = []
        nodo = fin
        while nodo is not inicio:
            ruta.append(nodo.nombre)
            nodo = previo[nodo]
        ruta.append(inicio.nombre)
        ruta.reverse()
        return distancias[fin], ruta
