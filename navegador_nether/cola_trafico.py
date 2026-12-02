from collections import deque
import json


class ColaTraficoTunel:
    """Cola FIFO para controlar el tráfico de túneles."""

    def __init__(self) -> None:
        self._elementos: deque[str] = deque()
        self._ruta_archivo = None

    def enqueue(self, solicitud: str) -> None:
        """Agrega una solicitud al final."""
        self._elementos.append(solicitud)

    def dequeue(self) -> str | None:
        """Retira la primera solicitud."""
        if not self._elementos:
            return None
        return self._elementos.popleft()

    def frente(self) -> str | None:
        """Consulta el primer elemento."""
        if not self._elementos:
            return None
        return self._elementos[0]

    def esta_vacia(self) -> bool:
        return len(self._elementos) == 0

    def obtener_todos(self) -> list[str]:
        return list(self._elementos)

    def cargar_desde_json(self, ruta_archivo: str) -> None:
        """Carga las solicitudes desde el JSON."""
        self._ruta_archivo = ruta_archivo
        with open(ruta_archivo, "r", encoding="utf-8") as archivo:
            datos = json.load(archivo)
        self._elementos = deque(datos)

    def recargar(self) -> None:
        """Actualiza la cola leyendo nuevamente el JSON."""
        if self._ruta_archivo:
            self.cargar_desde_json(self._ruta_archivo)

    def guardar_en_json(self, ruta_archivo: str) -> None:
        """Guarda el orden actual de la cola."""
        with open(ruta_archivo, "w", encoding="utf-8") as archivo:
            json.dump(
                list(self._elementos),
                archivo,
                indent=4,
                ensure_ascii=False
            )