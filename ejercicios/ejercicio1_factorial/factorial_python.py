import os
import time
import tracemalloc

try:
    import resource
except ImportError:
    resource = None


def obtener_rss_mb() -> float:
    if os.path.exists("/proc/self/status"):
        try:
            with open("/proc/self/status", "r", encoding="utf-8") as f:
                for linea in f:
                    if linea.startswith("VmHWM:"):
                        return int(linea.split()[1]) / 1024.0
        except OSError:
            pass
    if resource is not None:
        rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        return (rss / (1024.0 * 1024.0)) if os.uname().sysname == "Darwin" else (rss / 1024.0)
    return 0.0


def factorial(n: int) -> int:
    if n < 0:
        return 0
    if n <= 1:
        return 1
    acum = 1
    idx = 2
    while idx <= n:
        acum *= idx
        idx += 1
    return acum


def ejecutar():
    ya_activo = tracemalloc.is_tracing()
    if not ya_activo:
        tracemalloc.start()
    t0 = time.perf_counter()

    resultados_fact = []
    for num in range(5, 101):
        valor_fact = factorial(num)
        resultados_fact.append(valor_fact)
        print(f"{num}! = {valor_fact}")

    tiempo_ms = (time.perf_counter() - t0) * 1000.0
    _, pico_b = tracemalloc.get_traced_memory()
    if not ya_activo:
        tracemalloc.stop()

    heap_pico_kb = pico_b / 1024.0
    rss_mb = obtener_rss_mb()
    print(
        f"[Rendimiento - Python] "
        f"Tiempo: {tiempo_ms:.2f} ms | "
        f"Heap pico: {heap_pico_kb:.2f} KB | "
        f"RSS: {rss_mb:.2f} MB"
    )
    return resultados_fact


if __name__ == "__main__":
    ejecutar()
