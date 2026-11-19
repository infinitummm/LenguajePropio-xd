"""
Comparación de uso de memoria: Python Puro vs MomoLang XD
Ejercicio 1 - Cálculo del factorial de 5! a 100!

Ejecuta ambos programas (sin modificar el lenguaje base) y mide:
  1. Memoria asignada en heap de Python con `tracemalloc` (pico y actual en KB / bytes)
     para la ejecución completa de cada programa.
  2. Memoria física máxima del proceso completo (Peak RSS / ru_maxrss) mediante
     subprocesos aislados (python3 factorial_python.py vs python3 ejecutar_dsl.py factorial.xd).
  3. Tiempo de ejecución en milisegundos.
"""

import io
import os
import resource
import subprocess
import sys
import time
import tracemalloc
from contextlib import redirect_stdout

RAIZ_PROYECTO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if RAIZ_PROYECTO not in sys.path:
    sys.path.insert(0, RAIZ_PROYECTO)

RUTA_XD = os.path.join(RAIZ_PROYECTO, "ejercicios", "ejercicio1_factorial", "factorial.xd")
RUTA_PY = os.path.join(RAIZ_PROYECTO, "ejercicios", "ejercicio1_factorial", "factorial_python.py")
RUTA_DSL = os.path.join(RAIZ_PROYECTO, "ejecutar_dsl.py")


def medir_tracemalloc_python():
    """Mide memoria en heap (tracemalloc) y tiempo para el algoritmo en Python puro."""
    from ejercicios.ejercicio1_factorial.factorial_python import ejecutar

    buf = io.StringIO()
    tracemalloc.start()
    t0 = time.perf_counter()
    with redirect_stdout(buf):
        resultados = ejecutar()
    t1 = time.perf_counter()
    actual, pico = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    return {
        "actual_bytes": actual,
        "pico_bytes": pico,
        "tiempo_ms": (t1 - t0) * 1000.0,
        "total_calculados": len(resultados),
        "ultimo_valor": resultados[-1],
    }


def medir_tracemalloc_momolang():
    """Mide memoria en heap (tracemalloc) y tiempo al parsear y ejecutar factorial.xd en MomoLang XD."""
    from src.validador_momo_xd import validar_archivo_momo
    from src.semantica import VisitorEjecutor

    buf = io.StringIO()
    tracemalloc.start()
    t0 = time.perf_counter()
    with redirect_stdout(buf):
        resultado = validar_archivo_momo(RUTA_XD)
        if not resultado["aceptado"]:
            raise RuntimeError(f"Error sintactico en {RUTA_XD}: {resultado['errores']}")
        visitor = VisitorEjecutor()
        visitor.visit(resultado["arbol"])
    t1 = time.perf_counter()
    actual, pico = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    resultados = visitor.ts.obtener("resultados_fact")
    return {
        "actual_bytes": actual,
        "pico_bytes": pico,
        "tiempo_ms": (t1 - t0) * 1000.0,
        "total_calculados": len(resultados),
        "ultimo_valor": resultados[-1],
    }


def medir_proceso_aislado(comando):
    """Ejecuta el comando en un subproceso aislado y mide tiempo y Peak RSS (VmHWM / ru_maxrss)."""
    codigo_wrapper = (
        "import io, os, resource, runpy, sys, time\n"
        "from contextlib import redirect_stdout\n"
        "script = sys.argv[1]\n"
        "sys.argv = sys.argv[1:]\n"
        "buf = io.StringIO()\n"
        "t0 = time.perf_counter()\n"
        "with redirect_stdout(buf):\n"
        "    try:\n"
        "        runpy.run_path(script, run_name='__main__')\n"
        "    except SystemExit as e:\n"
        "        if e.code not in (0, None):\n"
        "            raise\n"
        "t1 = time.perf_counter()\n"
        "rss_kb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss\n"
        "if os.path.exists('/proc/self/status'):\n"
        "    with open('/proc/self/status', 'r', encoding='utf-8') as f:\n"
        "        for linea in f:\n"
        "            if linea.startswith('VmHWM:'):\n"
        "                rss_kb = int(linea.split()[1])\n"
        "                break\n"
        "print(f'{rss_kb}|{(t1 - t0) * 1000.0:.3f}')\n"
    )
    env = os.environ.copy()
    env["MOMO_HEADLESS"] = "1"
    proc = subprocess.run(
        [sys.executable, "-c", codigo_wrapper, *comando],
        cwd=RAIZ_PROYECTO,
        capture_output=True,
        text=True,
        check=True,
        env=env,
    )
    ultima_linea = proc.stdout.strip().splitlines()[-1]
    rss_kb_str, tiempo_ms_str = ultima_linea.split("|")
    return {
        "rss_kb": float(rss_kb_str),
        "rss_mb": float(rss_kb_str) / 1024.0,
        "tiempo_ms": float(tiempo_ms_str),
    }


def formato_kb(n_bytes):
    return f"{n_bytes / 1024.0:.2f} KB ({n_bytes:,} B)"


def main():
    print("=" * 78)
    print("  COMPARACION DE MEMORIA: PYTHON PURO vs MOMOLANG XD (Factorial 5! a 100!)")
    print("=" * 78)

    # Medir subprocesos aislados ANTES de importar ANTLR4 en el proceso padre
    proc_py = medir_proceso_aislado([RUTA_PY])
    proc_momo = medir_proceso_aislado([RUTA_DSL, RUTA_XD])

    tm_py = medir_tracemalloc_python()
    tm_momo = medir_tracemalloc_momolang()

    coincide_100 = tm_py["ultimo_valor"] == tm_momo["ultimo_valor"]

    print("\n1) Memoria asignada en Heap durante la ejecucion (tracemalloc):")
    print(f"   {'Metrica':<28} | {'Python Puro':<22} | {'MomoLang XD':<22}")
    print("   " + "-" * 76)
    print(f"   {'Pico de memoria (Heap)':<28} | {formato_kb(tm_py['pico_bytes']):<22} | {formato_kb(tm_momo['pico_bytes']):<22}")
    print(f"   {'Memoria actual al finalizar':<28} | {formato_kb(tm_py['actual_bytes']):<22} | {formato_kb(tm_momo['actual_bytes']):<22}")
    print(f"   {'Tiempo (en proceso)':<28} | {tm_py['tiempo_ms']:.2f} ms{'':<14} | {tm_momo['tiempo_ms']:.2f} ms")

    factor_heap = tm_momo["pico_bytes"] / tm_py["pico_bytes"] if tm_py["pico_bytes"] > 0 else 0.0
    diff_heap_kb = (tm_momo["pico_bytes"] - tm_py["pico_bytes"]) / 1024.0

    print("\n2) Memoria fisica maxima del proceso completo (Peak RSS - subproceso aislado):")
    print(f"   {'Metrica':<28} | {'Python Puro':<22} | {'MomoLang XD':<22}")
    print("   " + "-" * 76)
    print(f"   {'Peak RSS (KB / MB)':<28} | {proc_py['rss_kb']:,.0f} KB ({proc_py['rss_mb']:.2f} MB) | {proc_momo['rss_kb']:,.0f} KB ({proc_momo['rss_mb']:.2f} MB)")
    print(f"   {'Tiempo total del proceso':<28} | {proc_py['tiempo_ms']:.2f} ms{'':<14} | {proc_momo['tiempo_ms']:.2f} ms")

    factor_rss = proc_momo["rss_kb"] / proc_py["rss_kb"] if proc_py["rss_kb"] > 0 else 0.0
    diff_rss_mb = proc_momo["rss_mb"] - proc_py["rss_mb"]

    print("\n3) Resumen comparativo y verificacion:")
    print(f"   - Total factoriales calculados:   {tm_momo['total_calculados']} (del 5! al 100!)")
    print(f"   - Digitos de 100!:                {len(str(tm_momo['ultimo_valor']))} digitos")
    print(f"   - Resultado 100! identico:        {'SI' if coincide_100 else 'NO'}")
    print(f"   - Diferencia pico Heap:           +{diff_heap_kb:.2f} KB (MomoLang usa {factor_heap:.2f}x mas heap)")
    print(f"   - Diferencia Peak RSS proceso:    +{diff_rss_mb:.2f} MB (MomoLang usa {factor_rss:.2f}x RSS)")
    print("   - Motivo: MomoLang XD construye el arbol sintactico ANTLR4 (lexer/parser),")
    print("     la tabla de simbolos y ejecuta el visitor interpretado sobre Python.")
    print("=" * 78)


if __name__ == "__main__":
    main()
