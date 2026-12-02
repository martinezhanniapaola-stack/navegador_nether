from pathlib import Path

from busqueda_orden import (
    busqueda_binaria_waypoint,
    calcular_equivalente_dimension,
    cargar_json_lista,
    guardar_json_lista,
    quicksort_diccionarios,
)

from cola_trafico import ColaTraficoTunel
from grafo_nether import GrafoNether
from heap_seguridad import AsistenteSeguridadHeap, calcular_peligro


def mostrar_menu() -> None:
    """Imprime en consola las opciones requeridas por la ficha técnica."""
    print("\n========================================================")
    print("   NAVEGADOR DEL NETHER Y RED DE PORTALES (IAD-2401)")
    print("========================================================")
    print("1. Buscar coordenada / Waypoint (QuickSort + Búsqueda Binaria)")
    print("2. Calcular ruta con menos transbordos (Grafo + BFS)")
    print("3. Auditar conectividad de la red (BFS Completo)")
    print("4. Consultar ruta más segura (Min-Heap)")
    print("5. Control de tráfico en túneles (Cola FIFO)")
    print("6. Ver ranking de rutas por distancia (QuickSort)")
    print("7. Actualizar coordenadas de un waypoint")
    print("0. Salir")


def opcion_buscar_waypoint(waypoints: list[dict]) -> None:
    """
    Opción 1: Muestra una lista de waypoints ordenados con QuickSort.
    Permite seleccionar uno por número y encontrarlo con Búsqueda Binaria.
    """

    if not waypoints:
        print("El directorio de waypoints está vacío.")
        return

    # Ordenamos los waypoints alfabéticamente.
    waypoints_ordenados = quicksort_diccionarios(waypoints, clave="nombre")

    print("\n========== WAYPOINTS DISPONIBLES ==========")

    # Mostramos todos los nombres con un número.
    for i, waypoint in enumerate(waypoints_ordenados, start=1):
        print(f"{i}. {waypoint['nombre']}")

    print("0. Volver al menú")

    # Pedimos que el usuario seleccione un número.
    try:
        opcion = int(input("\nSelecciona un waypoint (número): "))
    except ValueError:
        print("[!] Debes ingresar un número válido.")
        return

    # Si selecciona 0, regresa al menú principal.
    if opcion == 0:
        return

    # Comprobamos que el número esté dentro del rango.
    if opcion < 1 or opcion > len(waypoints_ordenados):
        print("[!] Opción no válida.")
        return

    # Obtenemos el nombre correspondiente al número seleccionado.
    nombre = waypoints_ordenados[opcion - 1]["nombre"]

    # Buscamos el waypoint utilizando Búsqueda Binaria.
    encontrado = busqueda_binaria_waypoint(waypoints_ordenados, nombre)

    if not encontrado:
        print("[!] No se encontró el waypoint.")
        return

    # Calculamos las coordenadas equivalentes.
    equiv = calcular_equivalente_dimension(encontrado)

    print(f"\n[OK] Waypoint encontrado: {encontrado['nombre']}")

    print(
        f"     Coordenadas ({encontrado['dimension']}): "
        f"X={encontrado['x']}, Y={encontrado['y']}, Z={encontrado['z']}"
    )

    print(
        f"     Equivalente ({equiv['dimension_equivalente']}): "
        f"X={equiv['x']}, Y={equiv['y']}, Z={equiv['z']}"
    )



def opcion_actualizar_waypoint(waypoints, ruta_json):
    print("\n--- Actualizar coordenadas ---")

    if not waypoints:
        print("[!] No hay waypoints registrados.")
        return

    for i, w in enumerate(waypoints, 1):
        print(f"{i}. {w['nombre']}")

    print("0. Volver al menú")

    try:
        opcion = int(input("\nSelecciona un waypoint: "))

        if opcion == 0:
            print("[!] Regresando al menú principal...")
            return

        if opcion < 1 or opcion > len(waypoints):
            print("[!] Opción no válida.")
            return

        # Solicitamos las coordenadas.
        entrada_x = input("Nueva X (o escribe cancelar): ")
        if entrada_x.lower() == "cancelar":
            print("[!] Actualización cancelada.")
            return
        nueva_x = int(entrada_x)

        entrada_y = input("Nueva Y (o escribe cancelar): ")
        if entrada_y.lower() == "cancelar":
            print("[!] Actualización cancelada.")
            return
        nueva_y = int(entrada_y)

        entrada_z = input("Nueva Z (o escribe cancelar): ")
        if entrada_z.lower() == "cancelar":
            print("[!] Actualización cancelada.")
            return
        nueva_z = int(entrada_z)

        # Modificamos únicamente cuando todas las coordenadas son válidas.
        w = waypoints[opcion - 1]
        w["x"] = nueva_x
        w["y"] = nueva_y
        w["z"] = nueva_z

        guardar_json_lista(ruta_json, waypoints)
        print("[OK] Coordenadas guardadas correctamente.")

    except ValueError:
        print("[!] Debes ingresar números enteros. No se modificaron las coordenadas.")



def opcion_ruta_bfs(grafo: GrafoNether) -> None:
    """
    Opción 2: Calcula el camino con menor cantidad de transbordos usando BFS.
    El usuario selecciona el origen y destino mediante un menú.
    """

    waypoints = cargar_json_lista(str(Path(__file__).resolve().parent / "waypoints.json"))

    if not waypoints:
        print("[!] No hay waypoints disponibles.")
        return

    def seleccionar_portal(mensaje):
        print(f"\n--- {mensaje} ---")

        for i, waypoint in enumerate(waypoints, start=1):
            print(f"{i}. {waypoint['nombre']}")

        print("0. Cancelar")

        try:
            seleccion = int(input("\nSelecciona un portal (número): "))

            if seleccion == 0:
                return None

            if seleccion < 1 or seleccion > len(waypoints):
                print("[!] Selección no válida.")
                return None

            return waypoints[seleccion - 1]["nombre"]

        except ValueError:
            print("[!] Debes introducir un número.")
            return None

    origen = seleccionar_portal("PORTAL DE ORIGEN")
    if origen is None:
        return

    destino = seleccionar_portal("PORTAL DE DESTINO")
    if destino is None:
        return

    camino, tuneles, _ = grafo.bfs_camino_mas_corto(origen, destino)

    if camino is None:
        print(f"[!] No existe ruta conectada entre '{origen}' y '{destino}'.")
        return

    print(f"\n[OK] Ruta más corta encontrada ({tuneles} túnel(es) / transbordo(s)):")
    print("     " + " -> ".join(camino))



def opcion_auditoria_bfs(grafo):
    print("\n--- Auditoría de conectividad (BFS) ---")

    nucleo = input(
        "Estación núcleo para auditar (Enter para 'hub_central'): "
    ).strip().lower()

    if not nucleo:
        nucleo = "hub_central"

    # Validar que la estación exista en el grafo.
    if nucleo not in grafo.adyacencia:
        print(f"[!] La estación '{nucleo}' no existe en la red.")
        print("[INFO] No se realizó la auditoría.")
        return

    resultado = grafo.bfs_auditoria_conectividad(nucleo)

    conectados = resultado["conectados"]
    aislados = resultado["aislados"]

    print(f"\nEstación núcleo: {nucleo}")
    print(f"\nEstaciones conectadas ({len(conectados)}):")

    for estacion in conectados:
        print(f"  - {estacion}")

    print(f"\nEstaciones aisladas ({len(aislados)}):")

    if aislados:
        for estacion in aislados:
            print(f"  - {estacion}")
    else:
        print("  Ninguna estación aislada.")


def opcion_min_heap(heap_seguridad, rutas_json, ruta_json):
    """Administra las rutas usando un Min-Heap y guarda los cambios en JSON."""

    print("\n--- Asistente de Seguridad (Min-Heap) ---")
    print("a) Registrar ruta")
    print("b) Extraer ruta más segura")
    print("c) Consultar ruta más segura")
    print("d) Salir")

    accion = input("Elige una acción (a/b/c/d): ").strip().lower()

    # Opción para salir del asistente.
    if accion == "d":
        print("[INFO] Regresando al menú principal...")
        return

    # Registrar una nueva ruta.
    elif accion == "a":
        nombre = input("Nombre de la ruta (o 'cancelar' para salir): ").strip()

        if nombre.lower() == "cancelar":
            print("[INFO] Registro cancelado.")
            return

        if not nombre or any(r["nombre_ruta"] == nombre for r in rutas_json):
            print("[!] Nombre vacío o ruta ya existente.")
            return

        distancia_texto = input(
            "Distancia en bloques (o 'cancelar' para salir): "
        ).strip()

        if distancia_texto.lower() == "cancelar":
            print("[INFO] Registro cancelado.")
            return

        try:
            distancia = int(distancia_texto)

            if distancia <= 0:
                print("[!] La distancia debe ser mayor que cero.")
                return

        except ValueError:
            print("[!] Ingresa un número válido.")
            return

        riesgos_texto = input(
            "Riesgos separados por coma (o 'cancelar' para salir): "
        ).strip()

        if riesgos_texto.lower() == "cancelar":
            print("[INFO] Registro cancelado.")
            return

        riesgos = [
            r.strip()
            for r in riesgos_texto.split(",")
            if r.strip()
        ]

        peligro = calcular_peligro(riesgos)

        rutas_json.append({
            "nombre_ruta": nombre,
            "distancia_bloques": distancia,
            "riesgos": riesgos
        })

        guardar_json_lista(ruta_json, rutas_json)
        heap_seguridad.registrar_ruta(nombre, peligro, distancia)

        print(f"[OK] Ruta '{nombre}' guardada. Peligro: {peligro}.")

    # Extraer la ruta más segura.
    elif accion == "b":
        ruta = heap_seguridad.extraer_ruta_mas_segura()

        if ruta is None:
            print("[!] No hay rutas registradas.")
            return

        peligro, nombre, distancia = ruta

        rutas_json[:] = [
            r for r in rutas_json
            if r["nombre_ruta"] != nombre
        ]

        guardar_json_lista(ruta_json, rutas_json)

        print(f"[OK] Ruta '{nombre}' extraída y eliminada del JSON.")

    # Consultar la ruta más segura.
    elif accion == "c":
        ruta = heap_seguridad.ver_ruta_mas_segura()

        if ruta:
            print(
                f"[INFO] Ruta más segura: {ruta[1]} "
                f"| Peligro: {ruta[0]}"
            )
        else:
            print("[!] No hay rutas registradas.")

    else:
        print("[!] Acción no válida.")



def opcion_cola_trafico(cola: ColaTraficoTunel, ruta_json: str) -> None:
    """Administra el tráfico de túneles mediante una cola FIFO."""

    print("\n--- Control de Tráfico de Vagonetas (Cola FIFO) ---")
    print("a) Agregar solicitud a la cola (enqueue)")
    print("b) Ver quién está al frente (frente)")
    print("c) Despachar siguiente turno (dequeue)")
    print("d) Mostrar toda la cola")
    print("e) Salir")

    accion = input("Elige una acción (a/b/c/d/e): ").strip().lower()

    # Recargar la cola para obtener los datos actualizados del JSON.
    cola.recargar()

    # Salir del control de tráfico.
    if accion == "e":
        print("[INFO] Regresando al menú principal...")
        return

    # Agregar solicitud a la cola.
    elif accion == "a":
        solicitud = input(
            "Nombre del jugador o vagoneta (o 'cancelar' para salir): "
        ).strip()

        if solicitud.lower() == "cancelar":
            print("[INFO] Registro cancelado.")
            return

        if not solicitud:
            print("[!] Debes ingresar un nombre válido.")
            return

        cola.enqueue(solicitud)
        cola.guardar_en_json(ruta_json)

        print(f"[OK] '{solicitud}' entró al final de la cola.")

    # Consultar quién está al frente.
    elif accion == "b":
        primero = cola.frente()

        if primero:
            print(f"[INFO] Al frente de la cola: {primero}")
        else:
            print("[INFO] La cola está vacía.")

    # Despachar siguiente turno.
    elif accion == "c":
        despachado = cola.dequeue()

        if despachado:
            cola.guardar_en_json(ruta_json)
            print(f"[OK] Despachado para cruzar el túnel: {despachado}")
        else:
            print("[INFO] No hay turnos pendientes para despachar.")

    # Mostrar toda la cola.
    elif accion == "d":
        elementos = cola.obtener_todos()

        if not elementos:
            print("[INFO] Cola vacía.")
        else:
            print(
                "[INFO] Orden de espera (Frente -> Final): "
                + " -> ".join(elementos)
            )

    else:
        print("[!] Acción no válida.")


def opcion_ranking_rutas(rutas: list[dict]) -> None:
    """
    Extra útil (Opción 6): Ordena las rutas descubiertas de menor a mayor distancia
    en bloques utilizando el mismo QuickSort modularizado.
    """
    if not rutas:
        print("[!] No hay rutas registradas en rutas_peligro.json.")
        return

    ordenadas = quicksort_diccionarios(rutas, clave="distancia_bloques")
    print("\n--- Ranking de Rutas (Menor a Mayor Distancia) ---")
    for i, ruta in enumerate(ordenadas, start=1):
        peligro = calcular_peligro(ruta.get("riesgos", []))
        print(
            f"{i}. {ruta['nombre_ruta']} -> {ruta['distancia_bloques']} bloques "
            f"(Peligro calculado: {peligro})"
        )



def main() -> None:
    """Punto de entrada: actualiza los JSON antes de cada operación."""

    base_dir = Path(__file__).resolve().parent

    while True:
        mostrar_menu()
        opcion = input("Selecciona una opción: ").strip()

        if opcion == "0":
            print("Saliendo del sistema. ¡Buen viaje por el Nether!")
            break

        # Recargar los archivos JSON antes de ejecutar cada opción.
        grafo = GrafoNether.desde_json(
            str(base_dir / "red_nether.json")
        )

        waypoints = cargar_json_lista(
            str(base_dir / "waypoints.json")
        )

        rutas_json = cargar_json_lista(
            str(base_dir / "rutas_peligro.json")
        )

        # Actualizar Min-Heap.
        heap_seguridad = AsistenteSeguridadHeap()
        heap_seguridad.cargar_desde_json(
            str(base_dir / "rutas_peligro.json")
        )

        # Actualizar Cola FIFO.
        cola_trafico = ColaTraficoTunel()
        cola_trafico.cargar_desde_json(
            str(base_dir / "cola_trafico.json")
        )

        # Ejecutar la opción seleccionada.
        if opcion == "1":
            opcion_buscar_waypoint(waypoints)

        elif opcion == "2":
            opcion_ruta_bfs(grafo)

        elif opcion == "3":
            opcion_auditoria_bfs(grafo)

        elif opcion == "4":
            opcion_min_heap(
                heap_seguridad,
                rutas_json,
                str(base_dir / "rutas_peligro.json")
            )

        elif opcion == "5":
            opcion_cola_trafico(
                cola_trafico,
                str(base_dir / "cola_trafico.json")
            )

        elif opcion == "6":
            opcion_ranking_rutas(rutas_json)

        elif opcion == "7":
            opcion_actualizar_waypoint(
                waypoints,
                str(base_dir / "waypoints.json")
            )

        else:
            print("[!] Opción no válida. Intenta nuevamente.")


if __name__ == "__main__":
    main()