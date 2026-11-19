"""
Ejercicio 1: Cálculo del Factorial de 5! a 100! en Python Puro
(Equivalente directo de factorial.xd para comparación de memoria)
"""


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
    print("=================================================================")
    print("  EJERCICIO 1: FACTORIAL DEL 5! AL 100! EN PYTHON PURO")
    print("=================================================================")
    resultados_fact = []
    for num in range(5, 101):
        valor_fact = factorial(num)
        resultados_fact.append(valor_fact)
        print(f"{num}! = {valor_fact}")
    print("-----------------------------------------------------------------")
    print(f"Total de factoriales calculados (5! a 100!): {len(resultados_fact)}")
    print("=================================================================")
    return resultados_fact


if __name__ == "__main__":
    ejecutar()
