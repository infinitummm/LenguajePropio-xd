"""
Librería de Machine Learning Propia - Motor de Inteligencia Artificial MomoLang XD
==================================================================================
Asignatura: Lenguajes de Programación y Transducción (2026-2)
Universidad Sergio Arboleda

Implementación 100% desde cero en Python puro (sin Scikit-learn, PyTorch ni TensorFlow).
Proporciona los algoritmos canónicos de aprendizaje automático extraídos de la literatura
académica (Tom Mitchell, Russell & Norvig):
1. Regresión Lineal por Mínimos Cuadrados Ordinarios (Predicción continua).
2. Perceptrón Simple de Rosenblatt (Clasificación binaria lineal).
3. Red Neuronal Multicapa / MLP con Retropropagación (Clasificación no lineal).
4. Árbol de Decisión CART basado en Impureza de Gini (Clasificación por reglas).
5. K-Means / K-Medias de Lloyd (Agrupamiento no supervisado).
"""

import math
import random
from collections import Counter


# =============================================================================
# FUNCIONES MATEMÁTICAS AUXILIARES
# =============================================================================

def sigmoide(z):
    """Función de activación sigmoide acotada numéricamente."""
    if z < -500.0:
        return 0.0
    if z > 500.0:
        return 1.0
    return 1.0 / (1.0 + math.exp(-z))


def derivada_sigmoide(a):
    """Derivada de la sigmoide en función de su valor activado a = sigmoide(z)."""
    return a * (1.0 - a)


def distancia_euclidiana(p1, p2):
    """Calcula la distancia euclidiana entre dos vectores multidimensionales."""
    return math.sqrt(sum((a - b) ** 2 for a, b in zip(p1, p2)))


def media_aritmetica(valores):
    """Calcula la media de una lista numérica."""
    if not valores:
        return 0.0
    return sum(valores) / len(valores)


# =============================================================================
# 1. REGRESIÓN LINEAL (PREDICCIÓN NUMÉRICA CONTINUA - OLS)
# =============================================================================

class RegresionLinealMomera:
    """
    Ajuste de recta por Mínimos Cuadrados Ordinarios (Ordinary Least Squares).
    Ecuación canónica: y = m * x + b
    """

    def __init__(self):
        self.pendiente_m = 0.0
        self.intercepto_b = 0.0
        self.r_cuadrado = 0.0
        self.entrenado = False

    def entrenar(self, X, y):
        """
        Entrena el modelo recibiendo listas o vectores X e y.
        Si X es lista de listas (ej. [[1], [2]]), toma el primer elemento.
        """
        x_vals = [float(fila[0] if isinstance(fila, (list, tuple)) else fila) for fila in X]
        y_vals = [float(v) for v in y]

        n = len(x_vals)
        if n != len(y_vals):
            raise ValueError(f"Longitud incompatible entre X ({n}) e y ({len(y_vals)}) xd")
        if n < 2:
            raise ValueError("Se requieren al menos 2 muestras para entrenar regresión lineal xd")

        media_x = media_aritmetica(x_vals)
        media_y = media_aritmetica(y_vals)

        numerador = sum((x - media_x) * (y - media_y) for x, y in zip(x_vals, y_vals))
        denominador = sum((x - media_x) ** 2 for x in x_vals)

        if abs(denominador) < 1e-12:
            self.pendiente_m = 0.0
        else:
            self.pendiente_m = numerador / denominador

        self.intercepto_b = media_y - (self.pendiente_m * media_x)

        # Cálculo de R²
        ss_tot = sum((y - media_y) ** 2 for y in y_vals)
        ss_res = sum((y - (self.pendiente_m * x + self.intercepto_b)) ** 2 for x, y in zip(x_vals, y_vals))
        self.r_cuadrado = 1.0 - (ss_res / ss_tot) if ss_tot > 1e-12 else 1.0

        self.entrenado = True
        return self

    def predecir(self, x):
        """Realiza una predicción para un valor x escalar o vector."""
        if not self.entrenado:
            raise RuntimeError("El modelo de regresión no ha sido entrenado aún xd")

        if isinstance(x, (list, tuple)):
            if len(x) > 0 and isinstance(x[0], (list, tuple)):
                return [self.predecir(item) for item in x]
            elif len(x) == 1:
                x_val = float(x[0])
            else:
                return [self.predecir(item) for item in x]
        else:
            x_val = float(x)

        return (self.pendiente_m * x_val) + self.intercepto_b

    def coeficientes(self):
        """Retorna un diccionario con m, b y R²."""
        return {
            "pendiente": round(self.pendiente_m, 6),
            "intercepto": round(self.intercepto_b, 6),
            "r2": round(self.r_cuadrado, 6)
        }

    def __repr__(self):
        return f"RegresionLinealMomera(y = {self.pendiente_m:.4f}x + {self.intercepto_b:.4f}, R²={self.r_cuadrado:.4f})"


# =============================================================================
# 2. PERCEPTRÓN SIMPLE (CLASIFICACIÓN LINEAL)
# =============================================================================

class PerceptronMomero:
    """
    Perceptrón simple de Rosenblatt con función de activación sigmoide o escalón.
    """

    def __init__(self, num_entradas, tipo_activacion="sigmoide"):
        self.num_entradas = int(num_entradas)
        self.tipo_activacion = tipo_activacion.lower()
        # Inicialización de pesos y sesgo pequeños
        self.pesos = [random.uniform(-0.5, 0.5) for _ in range(self.num_entradas)]
        self.sesgo = random.uniform(-0.1, 0.1)

    def _activar(self, z):
        if self.tipo_activacion == "escalon":
            return 1.0 if z >= 0.0 else 0.0
        return sigmoide(z)

    def predecir(self, x):
        """Calcula la salida de la neurona ante un vector de entrada x."""
        x_vec = [float(v) for v in (x if isinstance(x, (list, tuple)) else [x])]
        if len(x_vec) != self.num_entradas:
            raise ValueError(f"La neurona espera {self.num_entradas} entradas pero recibió {len(x_vec)} xd")

        z = sum(w * val for w, val in zip(self.pesos, x_vec)) + self.sesgo
        return self._activar(z)

    def entrenar(self, X, y, epocas=100, tasa_aprendizaje=0.1):
        """Entrena la neurona ajustando pesos y sesgo mediante descenso por error."""
        epocas = int(epocas)
        tasa = float(tasa_aprendizaje)

        for _ in range(epocas):
            for x_i, y_real in zip(X, y):
                prediccion = self.predecir(x_i)
                error = float(y_real) - prediccion
                # Actualización de pesos y sesgo
                for j in range(self.num_entradas):
                    self.pesos[j] += tasa * error * float(x_i[j])
                self.sesgo += tasa * error
        return self

    def __repr__(self):
        return f"PerceptronMomero(entradas={self.num_entradas}, pesos={[round(w, 3) for w in self.pesos]}, sesgo={self.sesgo:.3f})"


# =============================================================================
# 3. RED NEURONAL MULTICAPA / CEREBRO MOMERO (MLP CON BACKPROPAGATION)
# =============================================================================

class CerebroMomero:
    """
    Red Neuronal Artificial (Perceptrón Multicapa / MLP) con propagación
    hacia adelante, retropropagación del error y función sigmoide.
    """

    def __init__(self, capas=None):
        # capas: lista de enteros con el número de neuronas por capa, ej. [2, 4, 1]
        self.capas = [int(c) for c in (capas or [2, 4, 1])]
        self.num_capas = len(self.capas)

        # Pesos: matriz W[l] de tamaño (capas[l+1] x capas[l])
        # Sesgos: vector b[l] de tamaño (capas[l+1])
        self.pesos = []
        self.sesgos = []
        for l in range(self.num_capas - 1):
            n_in = self.capas[l]
            n_out = self.capas[l + 1]
            # Inicialización Xavier / Glorot uniforme
            limite = math.sqrt(6.0 / (n_in + n_out))
            w_capa = [[random.uniform(-limite, limite) for _ in range(n_in)] for _ in range(n_out)]
            b_capa = [0.0 for _ in range(n_out)]
            self.pesos.append(w_capa)
            self.sesgos.append(b_capa)

        self.historial_perdida = []

    def propagar_adelante(self, x):
        """Realiza el forward pass y retorna todas las activaciones capa por capa."""
        activaciones = [[float(v) for v in x]]
        for l in range(self.num_capas - 1):
            a_ant = activaciones[-1]
            w = self.pesos[l]
            b = self.sesgos[l]
            a_actual = []
            for j in range(len(w)):
                z = sum(w[j][k] * a_ant[k] for k in range(len(a_ant))) + b[j]
                a_actual.append(sigmoide(z))
            activaciones.append(a_actual)
        return activaciones

    def predecir(self, x):
        """Retorna la salida final predicha por la red."""
        activaciones = self.propagar_adelante(x)
        salida = activaciones[-1]
        return salida[0] if len(salida) == 1 else salida

    def entrenar(self, X, y, epocas=300, tasa_aprendizaje=0.1):
        """Entrena el cerebro momero con descenso de gradiente y backpropagation."""
        epocas = int(epocas)
        tasa = float(tasa_aprendizaje)
        self.historial_perdida = []

        # Asegurar formato de etiquetas como lista de listas
        y_formato = []
        for valor in y:
            if isinstance(valor, (list, tuple)):
                y_formato.append([float(v) for v in valor])
            else:
                y_formato.append([float(valor)])

        for epoca in range(epocas):
            error_total_epoca = 0.0

            for x_i, y_i in zip(X, y_formato):
                # 1. Forward pass
                activaciones = self.propagar_adelante(x_i)
                salida_red = activaciones[-1]

                # 2. Medir error cuadrático (MSE)
                for out_j, y_j in zip(salida_red, y_i):
                    error_total_epoca += 0.5 * ((out_j - y_j) ** 2)

                # 3. Retropropagación (Backpropagation)
                # Deltas en capa de salida
                deltas = [[] for _ in range(self.num_capas - 1)]
                delta_salida = []
                for j in range(len(salida_red)):
                    err = salida_red[j] - y_i[j]
                    delta_salida.append(err * derivada_sigmoide(salida_red[j]))
                deltas[-1] = delta_salida

                # Propagar deltas hacia capas ocultas
                for l in range(self.num_capas - 3, -1, -1):
                    delta_siguiente = deltas[l + 1]
                    w_siguiente = self.pesos[l + 1]
                    a_actual = activaciones[l + 1]
                    delta_actual = []
                    for j in range(len(a_actual)):
                        # Suma de w_kj * delta_k
                        suma_peso_delta = sum(w_siguiente[k][j] * delta_siguiente[k] for k in range(len(delta_siguiente)))
                        delta_actual.append(suma_peso_delta * derivada_sigmoide(a_actual[j]))
                    deltas[l] = delta_actual

                # 4. Actualización de pesos y sesgos
                for l in range(self.num_capas - 1):
                    a_ant = activaciones[l]
                    delta_l = deltas[l]
                    for j in range(len(self.pesos[l])):
                        for k in range(len(a_ant)):
                            self.pesos[l][j][k] -= tasa * delta_l[j] * a_ant[k]
                        self.sesgos[l][j] -= tasa * delta_l[j]

            # Registrar pérdida promedio de la época
            mse_epoca = error_total_epoca / len(X)
            self.historial_perdida.append(mse_epoca)

        return self

    def obtener_historial_perdida(self):
        """Retorna la lista de pérdidas cuadráticas por época."""
        return list(self.historial_perdida)

    def __repr__(self):
        return f"CerebroMomero(arquitectura={self.capas}, perd_final={self.historial_perdida[-1] if self.historial_perdida else 'N/A'})"


# =============================================================================
# 4. ÁRBOL DE DECISIÓN (CLASIFICACIÓN BINARIA Y MULTICLASE - CART / GINI)
# =============================================================================

class NodoArbol:
    """Nodo interno o terminal de un árbol de decisión momero."""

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
    """
    Árbol de decisión para clasificación numérica/continua basado en Impureza de Gini.
    """

    def __init__(self, max_profundidad=4, min_muestras_split=2):
        self.max_profundidad = int(max_profundidad)
        self.min_muestras_split = int(min_muestras_split)
        self.raiz = None

    def _calcular_gini(self, y):
        """Calcula la impureza de Gini para una colección de etiquetas."""
        if not y:
            return 0.0
        conteo = Counter(y)
        total = len(y)
        impureza = 1.0 - sum((cant / total) ** 2 for cant in conteo.values())
        return impureza

    def _dividir_datos(self, X, y, columna, umbral):
        """Divide las muestras según el valor de corte en la columna dada."""
        x_izq, y_izq, x_der, y_der = [], [], [], []
        for fila, etiqueta in zip(X, y):
            if fila[columna] <= umbral:
                x_izq.append(fila)
                y_izq.append(etiqueta)
            else:
                x_der.append(fila)
                y_der.append(etiqueta)
        return x_izq, y_izq, x_der, y_der

    def _mejor_corte(self, X, y):
        """Encuentra la mejor columna y umbral que maximice la ganancia de Gini."""
        mejor_ganancia = -1.0
        mejor_columna = None
        mejor_umbral = None

        gini_padre = self._calcular_gini(y)
        total_muestras = len(y)
        num_columnas = len(X[0])

        for col in range(num_columnas):
            valores_unicos = sorted(set(fila[col] for fila in X))
            for i in range(len(valores_unicos) - 1):
                # Punto medio entre valores consecutivos
                umbral = (valores_unicos[i] + valores_unicos[i + 1]) / 2.0
                _, y_izq, _, y_der = self._dividir_datos(X, y, col, umbral)

                if not y_izq or not y_der:
                    continue

                peso_izq = len(y_izq) / total_muestras
                peso_der = len(y_der) / total_muestras
                gini_hijos = (peso_izq * self._calcular_gini(y_izq)) + (peso_der * self._calcular_gini(y_der))
                ganancia = gini_padre - gini_hijos

                if ganancia > mejor_ganancia:
                    mejor_ganancia = ganancia
                    mejor_columna = col
                    mejor_umbral = umbral

        return mejor_columna, mejor_umbral, mejor_ganancia

    def _construir_arbol(self, X, y, profundidad=0):
        conteo = Counter(y)
        clase_mayoritaria = conteo.most_common(1)[0][0]

        # Casos de parada
        if (profundidad >= self.max_profundidad or
                len(conteo) == 1 or
                len(y) < self.min_muestras_split):
            return NodoArbol(valor_hoja=clase_mayoritaria)

        col, umbral, ganancia = self._mejor_corte(X, y)
        if ganancia <= 1e-7 or col is None:
            return NodoArbol(valor_hoja=clase_mayoritaria)

        x_izq, y_izq, x_der, y_der = self._dividir_datos(X, y, col, umbral)
        nodo_izq = self._construir_arbol(x_izq, y_izq, profundidad + 1)
        nodo_der = self._construir_arbol(x_der, y_der, profundidad + 1)

        return NodoArbol(columna=col, umbral=umbral, izquierda=nodo_izq, derecha=nodo_der)

    def entrenar(self, X, y):
        """Entrena el árbol con pares (X, y)."""
        x_limpio = [[float(v) for v in fila] for fila in X]
        self.raiz = self._construir_arbol(x_limpio, list(y))
        return self

    def _predecir_nodo(self, nodo, x):
        if nodo.es_hoja:
            return nodo.valor_hoja
        if x[nodo.columna] <= nodo.umbral:
            return self._predecir_nodo(nodo.izquierda, x)
        return self._predecir_nodo(nodo.derecha, x)

    def predecir(self, x):
        """Predice la clase para una muestra o lista de muestras."""
        if self.raiz is None:
            raise RuntimeError("El árbol de decisión no ha sido entrenado xd")

        if isinstance(x, (list, tuple)) and len(x) > 0 and isinstance(x[0], (list, tuple)):
            return [self.predecir(fila) for fila in x]

        x_vec = [float(v) for v in x]
        return self._predecir_nodo(self.raiz, x_vec)

    def mostrar_arbol(self, nodo=None, profundidad=0, nombres_columnas=None):
        """Muestra una representación en texto del árbol con sangría jerárquica."""
        if nodo is None:
            nodo = self.raiz
        if nodo is None:
            return "Arbol Vacio xd"

        sangria = "  " * profundidad
        if nodo.es_hoja:
            return f"{sangria}-> Prediccion: {nodo.valor_hoja}\n"

        nombre_col = f"Col_{nodo.columna}"
        if nombres_columnas and nodo.columna < len(nombres_columnas):
            nombre_col = nombres_columnas[nodo.columna]

        linea = f"{sangria}?[{nombre_col} <= {nodo.umbral:.3f}]:\n"
        linea += self.mostrar_arbol(nodo.izquierda, profundidad + 1, nombres_columnas)
        linea += f"{sangria}?[{nombre_col} > {nodo.umbral:.3f}]:\n"
        linea += self.mostrar_arbol(nodo.derecha, profundidad + 1, nombres_columnas)
        return linea

    def __repr__(self):
        return f"ArbolDecisionMomero(max_prof={self.max_profundidad})"


# =============================================================================
# 5. K-MEANS / K-MEDIAS (AGRUPAMIENTO NO SUPERVISADO / CLUSTERING)
# =============================================================================

class KMeansMomero:
    """
    Algoritmo de clustering K-Means implementado con distancias euclidianas.
    """

    def __init__(self, k=3, max_iter=100):
        self.k = int(k)
        self.max_iter = int(max_iter)
        self.centroides = []
        self.etiquetas = []
        self.inercia = 0.0

    def ajustar(self, X):
        """Ejecuta el algoritmo de agrupamiento sobre las muestras X."""
        datos = [[float(v) for v in fila] for fila in X]
        n_muestras = len(datos)
        if n_muestras < self.k:
            raise ValueError(f"No hay suficientes datos ({n_muestras}) para formar {self.k} clusters xd")

        dim = len(datos[0])
        # 1. Inicialización de centroides aleatorios entre muestras
        indices_iniciales = random.sample(range(n_muestras), self.k)
        self.centroides = [list(datos[idx]) for idx in indices_iniciales]

        etiquetas_previas = None
        for _ in range(self.max_iter):
            # 2. Asignación al centroide más cercano
            self.etiquetas = []
            for punto in datos:
                distancias = [distancia_euclidiana(punto, centro) for centro in self.centroides]
                cluster_cercano = distancias.index(min(distancias))
                self.etiquetas.append(cluster_cercano)

            if self.etiquetas == etiquetas_previas:
                break
            etiquetas_previas = list(self.etiquetas)

            # 3. Recálculo de centroides
            nuevos_centroides = []
            for k_idx in range(self.k):
                puntos_cluster = [datos[i] for i in range(n_muestras) if self.etiquetas[i] == k_idx]
                if puntos_cluster:
                    nuevo_centro = [
                        sum(p[d] for p in puntos_cluster) / len(puntos_cluster)
                        for d in range(dim)
                    ]
                else:
                    nuevo_centro = list(self.centroides[k_idx])
                nuevos_centroides.append(nuevo_centro)
            self.centroides = nuevos_centroides

        # 4. Cálculo de inercia (suma de distancias al cuadrado al centroide)
        self.inercia = sum(
            distancia_euclidiana(datos[i], self.centroides[self.etiquetas[i]]) ** 2
            for i in range(n_muestras)
        )
        return self

    def predecir(self, x):
        """Asigna un nuevo punto al centroide más cercano."""
        if not self.centroides:
            raise RuntimeError("KMeans no ha sido ajustado todavía xd")
        x_vec = [float(v) for v in x]
        distancias = [distancia_euclidiana(x_vec, centro) for centro in self.centroides]
        return distancias.index(min(distancias))

    def __repr__(self):
        return f"KMeansMomero(k={self.k}, inercia={self.inercia:.2f})"
