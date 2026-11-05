import math
import random
from collections import Counter


def sigmoide(z):
    if z < -500.0:
        return 0.0
    if z > 500.0:
        return 1.0
    return 1.0 / (1.0 + math.exp(-z))


def derivada_sigmoide(a):
    return a * (1.0 - a)


def distancia_euclidiana(p1, p2):
    return math.sqrt(sum((a - b) ** 2 for a, b in zip(p1, p2)))


def media_aritmetica(valores):
    return sum(valores) / len(valores) if valores else 0.0


class RegresionLinealMomera:

    def __init__(self):
        self.pendiente_m = 0.0
        self.intercepto_b = 0.0
        self.r_cuadrado = 0.0
        self.historial_costo = []
        self.entrenado = False

    def entrenar(self, X, y, epocas=None, tasa_aprendizaje=0.01):
        x_vals = [float(fila[0] if isinstance(fila, (list, tuple)) else fila) for fila in X]
        y_vals = [float(v) for v in y]
        n = len(x_vals)
        if n != len(y_vals) or n < 2:
            raise ValueError("Datos invalidos para regresion lineal")

        if epocas is not None:
            self.pendiente_m = 0.0
            self.intercepto_b = 0.0
            self.historial_costo = []
            ep = int(epocas)
            lr = float(tasa_aprendizaje)
            for _ in range(ep):
                preds = [self.pendiente_m * x + self.intercepto_b for x in x_vals]
                errores = [p - yr for p, yr in zip(preds, y_vals)]
                costo = sum(e ** 2 for e in errores) / (2.0 * n)
                self.historial_costo.append(round(costo, 6))
                grad_m = sum(e * x for e, x in zip(errores, x_vals)) / n
                grad_b = sum(errores) / n
                self.pendiente_m -= lr * grad_m
                self.intercepto_b -= lr * grad_b
        else:
            mx = media_aritmetica(x_vals)
            my = media_aritmetica(y_vals)
            num = sum((x - mx) * (y - my) for x, y in zip(x_vals, y_vals))
            den = sum((x - mx) ** 2 for x in x_vals)
            self.pendiente_m = num / den if abs(den) > 1e-12 else 0.0
            self.intercepto_b = my - (self.pendiente_m * mx)

        my = media_aritmetica(y_vals)
        ss_tot = sum((y - my) ** 2 for y in y_vals)
        ss_res = sum((y - (self.pendiente_m * x + self.intercepto_b)) ** 2 for x, y in zip(x_vals, y_vals))
        self.r_cuadrado = 1.0 - (ss_res / ss_tot) if ss_tot > 1e-12 else 1.0
        self.entrenado = True
        return self

    def predecir(self, x):
        if not self.entrenado:
            raise RuntimeError("Modelo no entrenado")
        if isinstance(x, (list, tuple)):
            if len(x) == 1 and not isinstance(x[0], (list, tuple)):
                return (self.pendiente_m * float(x[0])) + self.intercepto_b
            return [self.predecir(item) for item in x]
        return (self.pendiente_m * float(x)) + self.intercepto_b

    def coeficientes(self):
        return {
            "pendiente": round(self.pendiente_m, 6),
            "intercepto": round(self.intercepto_b, 6),
            "r2": round(self.r_cuadrado, 6)
        }

    def __repr__(self):
        return f"RegresionLinealMomera(m={self.pendiente_m:.4f}, b={self.intercepto_b:.4f}, R2={self.r_cuadrado:.4f})"


class PerceptronMomero:

    def __init__(self, num_entradas, tipo_activacion="sigmoide"):
        self.num_entradas = int(num_entradas)
        self.tipo_activacion = tipo_activacion.lower()
        self.pesos = [random.uniform(-0.5, 0.5) for _ in range(self.num_entradas)]
        self.sesgo = random.uniform(-0.1, 0.1)
        self.historial_costo = []

    def _activar(self, z):
        if self.tipo_activacion == "escalon":
            return 1.0 if z >= 0.0 else 0.0
        return sigmoide(z)

    def predecir(self, x):
        x_vec = [float(v) for v in (x if isinstance(x, (list, tuple)) else [x])]
        if len(x_vec) != self.num_entradas:
            raise ValueError(f"Se esperaban {self.num_entradas} entradas, recibido {len(x_vec)}")
        z = sum(w * val for w, val in zip(self.pesos, x_vec)) + self.sesgo
        return self._activar(z)

    def entrenar(self, X, y, epocas=100, tasa_aprendizaje=0.1):
        epocas = int(epocas)
        tasa = float(tasa_aprendizaje)
        self.historial_costo = []
        n = len(X)

        for _ in range(epocas):
            costo_epoca = 0.0
            for x_i, y_real in zip(X, y):
                pred = self.predecir(x_i)
                err = pred - float(y_real)
                costo_epoca += 0.5 * (err ** 2)
                derivada = derivada_sigmoide(pred) if self.tipo_activacion != "escalon" else 1.0
                grad_delta = err * derivada
                for j in range(self.num_entradas):
                    self.pesos[j] -= tasa * grad_delta * float(x_i[j])
                self.sesgo -= tasa * grad_delta
            self.historial_costo.append(round(costo_epoca / n, 6))
        return self

    def __repr__(self):
        return f"PerceptronMomero(pesos={[round(w, 4) for w in self.pesos]}, sesgo={self.sesgo:.4f})"


class CerebroMomero:

    def __init__(self, capas=None):
        self.capas = [int(c) for c in (capas or [2, 4, 1])]
        self.num_capas = len(self.capas)
        self.pesos = []
        self.sesgos = []
        for l in range(self.num_capas - 1):
            n_in, n_out = self.capas[l], self.capas[l + 1]
            lim = math.sqrt(6.0 / (n_in + n_out))
            self.pesos.append([[random.uniform(-lim, lim) for _ in range(n_in)] for _ in range(n_out)])
            self.sesgos.append([0.0 for _ in range(n_out)])
        self.historial_perdida = []

    def propagar_adelante(self, x):
        activaciones = [[float(v) for v in x]]
        for l in range(self.num_capas - 1):
            a_ant = activaciones[-1]
            w, b = self.pesos[l], self.sesgos[l]
            a_act = [sigmoide(sum(w[j][k] * a_ant[k] for k in range(len(a_ant))) + b[j]) for j in range(len(w))]
            activaciones.append(a_act)
        return activaciones

    def predecir(self, x):
        salida = self.propagar_adelante(x)[-1]
        return salida[0] if len(salida) == 1 else salida

    def entrenar(self, X, y, epocas=300, tasa_aprendizaje=0.1):
        epocas = int(epocas)
        tasa = float(tasa_aprendizaje)
        self.historial_perdida = []
        y_fmt = [[float(v) for v in val] if isinstance(val, (list, tuple)) else [float(val)] for val in y]

        for _ in range(epocas):
            err_epoca = 0.0
            for x_i, y_i in zip(X, y_fmt):
                acts = self.propagar_adelante(x_i)
                salida = acts[-1]
                for out_j, y_j in zip(salida, y_i):
                    err_epoca += 0.5 * ((out_j - y_j) ** 2)

                deltas = [[] for _ in range(self.num_capas - 1)]
                deltas[-1] = [(salida[j] - y_i[j]) * derivada_sigmoide(salida[j]) for j in range(len(salida))]

                for l in range(self.num_capas - 3, -1, -1):
                    d_sig = deltas[l + 1]
                    w_sig = self.pesos[l + 1]
                    a_act = acts[l + 1]
                    deltas[l] = [
                        sum(w_sig[k][j] * d_sig[k] for k in range(len(d_sig))) * derivada_sigmoide(a_act[j])
                        for j in range(len(a_act))
                    ]

                for l in range(self.num_capas - 1):
                    a_ant = acts[l]
                    d_l = deltas[l]
                    for j in range(len(self.pesos[l])):
                        for k in range(len(a_ant)):
                            self.pesos[l][j][k] -= tasa * d_l[j] * a_ant[k]
                        self.sesgos[l][j] -= tasa * d_l[j]

            self.historial_perdida.append(round(err_epoca / len(X), 6))
        return self

    def obtener_historial_perdida(self):
        return list(self.historial_perdida)

    def __repr__(self):
        return f"CerebroMomero(capas={self.capas})"


class NodoArbol:

    def __init__(self, columna=None, umbral=None, izquierda=None, derecha=None, valor_hoja=None):
        self.columna = columna
        self.umbral = umbral
        self.izquierda = izquierda
        self.derecha = derecha
        self.valor_hoja = valor_hoja

    @property
    def es_hoja(self):
        return self.valor_hoja is not None


class ArbolDecisionMomero:

    def __init__(self, max_profundidad=4, min_muestras_split=2):
        self.max_profundidad = int(max_profundidad)
        self.min_muestras_split = int(min_muestras_split)
        self.raiz = None

    def _calcular_gini(self, y):
        if not y:
            return 0.0
        conteo = Counter(y)
        n = len(y)
        return 1.0 - sum((c / n) ** 2 for c in conteo.values())

    def _dividir_datos(self, X, y, col, umbral):
        x_i, y_i, x_d, y_d = [], [], [], []
        for f, et in zip(X, y):
            if f[col] <= umbral:
                x_i.append(f)
                y_i.append(et)
            else:
                x_d.append(f)
                y_d.append(et)
        return x_i, y_i, x_d, y_d

    def _mejor_corte(self, X, y):
        mejor_gan, mejor_col, mejor_umb = -1.0, None, None
        gini_padre = self._calcular_gini(y)
        n = len(y)
        for col in range(len(X[0])):
            unicos = sorted(set(f[col] for f in X))
            for i in range(len(unicos) - 1):
                umb = (unicos[i] + unicos[i + 1]) / 2.0
                _, y_i, _, y_d = self._dividir_datos(X, y, col, umb)
                if not y_i or not y_d:
                    continue
                gan = gini_padre - ((len(y_i) / n) * self._calcular_gini(y_i) + (len(y_d) / n) * self._calcular_gini(y_d))
                if gan > mejor_gan:
                    mejor_gan, mejor_col, mejor_umb = gan, col, umb
        return mejor_col, mejor_umb, mejor_gan

    def _construir_arbol(self, X, y, prof=0):
        conteo = Counter(y)
        mayoritaria = conteo.most_common(1)[0][0]
        if prof >= self.max_profundidad or len(conteo) == 1 or len(y) < self.min_muestras_split:
            return NodoArbol(valor_hoja=mayoritaria)
        col, umb, gan = self._mejor_corte(X, y)
        if gan <= 1e-7 or col is None:
            return NodoArbol(valor_hoja=mayoritaria)
        x_i, y_i, x_d, y_d = self._dividir_datos(X, y, col, umb)
        return NodoArbol(col, umb, self._construir_arbol(x_i, y_i, prof + 1), self._construir_arbol(x_d, y_d, prof + 1))

    def entrenar(self, X, y):
        self.raiz = self._construir_arbol([[float(v) for v in f] for f in X], list(y))
        return self

    def _predecir_nodo(self, nodo, x):
        if nodo.es_hoja:
            return nodo.valor_hoja
        return self._predecir_nodo(nodo.izquierda if x[nodo.columna] <= nodo.umbral else nodo.derecha, x)

    def predecir(self, x):
        if self.raiz is None:
            raise RuntimeError("Arbol no entrenado")
        if isinstance(x, (list, tuple)) and len(x) > 0 and isinstance(x[0], (list, tuple)):
            return [self.predecir(f) for f in x]
        return self._predecir_nodo(self.raiz, [float(v) for v in x])

    def mostrar_arbol(self, nodo=None, prof=0, nombres_columnas=None):
        if nodo is None:
            nodo = self.raiz
        if nodo is None:
            return "Arbol Vacio"
        ind = "  " * prof
        if nodo.es_hoja:
            return f"{ind}-> {nodo.valor_hoja}\n"
        nom = nombres_columnas[nodo.columna] if nombres_columnas and nodo.columna < len(nombres_columnas) else f"Col_{nodo.columna}"
        txt = f"{ind}?[{nom} <= {nodo.umbral:.3f}]:\n"
        txt += self.mostrar_arbol(nodo.izquierda, prof + 1, nombres_columnas)
        txt += f"{ind}?[{nom} > {nodo.umbral:.3f}]:\n"
        txt += self.mostrar_arbol(nodo.derecha, prof + 1, nombres_columnas)
        return txt


class KMeansMomero:

    def __init__(self, k=3, max_iter=100):
        self.k = int(k)
        self.max_iter = int(max_iter)
        self.centroides = []
        self.etiquetas = []
        self.inercia = 0.0

    def ajustar(self, X):
        datos = [[float(v) for v in f] for f in X]
        n = len(datos)
        if n < self.k:
            raise ValueError(f"Muestras insuficientes ({n}) para k={self.k}")
        dim = len(datos[0])
        self.centroides = [list(datos[i]) for i in random.sample(range(n), self.k)]
        prev = None
        for _ in range(self.max_iter):
            self.etiquetas = [
                min(range(self.k), key=lambda idx: distancia_euclidiana(p, self.centroides[idx]))
                for p in datos
            ]
            if self.etiquetas == prev:
                break
            prev = list(self.etiquetas)
            for idx in range(self.k):
                pts = [datos[i] for i in range(n) if self.etiquetas[i] == idx]
                if pts:
                    self.centroides[idx] = [sum(p[d] for p in pts) / len(pts) for d in range(dim)]
        self.inercia = sum(distancia_euclidiana(datos[i], self.centroides[self.etiquetas[i]]) ** 2 for i in range(n))
        return self

    def predecir(self, x):
        x_vec = [float(v) for v in x]
        return min(range(self.k), key=lambda idx: distancia_euclidiana(x_vec, self.centroides[idx]))
