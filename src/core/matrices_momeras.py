"""
Librería de Álgebra Matricial Propia - Motor Matricial MomoLang XD
==================================================================
Asignatura: Lenguajes de Programación y Transducción (2026-2)
Universidad Sergio Arboleda

Implementación 100% desde cero en Python puro (equivalente a NumPy)
sin librerías externas. Proporciona estructuras matriciales bidimensionales,
operaciones aritméticas elemento a elemento, producto punto (multiplicación
matricial), transpuesta y constructores de matrices especiales.
"""

import random


class MatrizMomera:
    """
    Estructura matricial bidimensional optimizada para operaciones de álgebra
    lineal, algoritmos de Machine Learning y transformaciones numéricas.
    """

    def __init__(self, datos=None, filas=None, columnas=None):
        if datos is not None:
            if isinstance(datos, MatrizMomera):
                self._datos = [list(fila) for fila in datos._datos]
                self._filas = datos._filas
                self._columnas = datos._columnas
            elif isinstance(datos, (list, tuple)):
                if len(datos) > 0 and isinstance(datos[0], (list, tuple)):
                    self._datos = [[float(val) for val in fila] for fila in datos]
                    self._filas = len(self._datos)
                    self._columnas = len(self._datos[0]) if self._filas > 0 else 0
                else:
                    # Vector fila
                    self._datos = [[float(val) for val in datos]]
                    self._filas = 1
                    self._columnas = len(datos)
            else:
                raise TypeError(f"Formato no válido para inicializar MatrizMomera: {type(datos).__name__}")
        elif filas is not None and columnas is not None:
            self._filas = int(filas)
            self._columnas = int(columnas)
            self._datos = [[0.0 for _ in range(self._columnas)] for _ in range(self._filas)]
        else:
            self._datos = []
            self._filas = 0
            self._columnas = 0

    @property
    def filas(self):
        """Retorna el número de filas."""
        return self._filas

    @property
    def columnas(self):
        """Retorna el número de columnas."""
        return self._columnas

    @property
    def forma(self):
        """Retorna las dimensiones como tupla (filas, columnas)."""
        return (self._filas, self._columnas)

    @property
    def datos(self):
        """Retorna la lista bidimensional de datos en Python nativo."""
        return self._datos

    def a_lista(self):
        """Retorna una copia profunda de los datos en lista nativa."""
        return [list(fila) for fila in self._datos]

    @classmethod
    def ceros(cls, filas, columnas):
        """Crea una matriz de ceros de dimensiones (filas x columnas)."""
        return cls([[0.0 for _ in range(columnas)] for _ in range(filas)])

    @classmethod
    def unos(cls, filas, columnas):
        """Crea una matriz de unos de dimensiones (filas x columnas)."""
        return cls([[1.0 for _ in range(columnas)] for _ in range(filas)])

    @classmethod
    def identidad(cls, n):
        """Crea una matriz identidad cuadrada de dimensión (n x n)."""
        mat = [[1.0 if i == j else 0.0 for j in range(n)] for i in range(n)]
        return cls(mat)

    @classmethod
    def aleatoria(cls, filas, columnas, min_val=-1.0, max_val=1.0):
        """Crea una matriz con valores pseudoaleatorios continuos uniformes."""
        mat = [
            [random.uniform(min_val, max_val) for _ in range(columnas)]
            for _ in range(filas)
        ]
        return cls(mat)

    def __len__(self):
        return self._filas

    def __getitem__(self, idx):
        return self._datos[idx]

    def __setitem__(self, idx, valor):
        self._datos[idx] = list(valor)

    def suma(self, otra):
        """Suma de matrices elemento a elemento."""
        if isinstance(otra, (int, float)):
            nuevos = [[self._datos[i][j] + otra for j in range(self._columnas)] for i in range(self._filas)]
            return MatrizMomera(nuevos)

        if not isinstance(otra, MatrizMomera):
            otra = MatrizMomera(otra)

        if self.forma != otra.forma:
            raise ValueError(f"Dimensiones incompatibles para suma de matrices: {self.forma} vs {otra.forma}")

        nuevos = [
            [self._datos[i][j] + otra._datos[i][j] for j in range(self._columnas)]
            for i in range(self._filas)
        ]
        return MatrizMomera(nuevos)

    def resta(self, otra):
        """Resta de matrices elemento a elemento."""
        if isinstance(otra, (int, float)):
            nuevos = [[self._datos[i][j] - otra for j in range(self._columnas)] for i in range(self._filas)]
            return MatrizMomera(nuevos)

        if not isinstance(otra, MatrizMomera):
            otra = MatrizMomera(otra)

        if self.forma != otra.forma:
            raise ValueError(f"Dimensiones incompatibles para resta de matrices: {self.forma} vs {otra.forma}")

        nuevos = [
            [self._datos[i][j] - otra._datos[i][j] for j in range(self._columnas)]
            for i in range(self._filas)
        ]
        return MatrizMomera(nuevos)

    def multiplicar_escalar(self, k):
        """Multiplica cada elemento de la matriz por un escalar."""
        k = float(k)
        nuevos = [[self._datos[i][j] * k for j in range(self._columnas)] for i in range(self._filas)]
        return MatrizMomera(nuevos)

    def multiplicar_elementos(self, otra):
        """Producto elemento a elemento (Hadamard product)."""
        if not isinstance(otra, MatrizMomera):
            otra = MatrizMomera(otra)
        if self.forma != otra.forma:
            raise ValueError(f"Dimensiones incompatibles para producto Hadamard: {self.forma} vs {otra.forma}")
        nuevos = [
            [self._datos[i][j] * otra._datos[i][j] for j in range(self._columnas)]
            for i in range(self._filas)
        ]
        return MatrizMomera(nuevos)

    def producto_punto(self, otra):
        """
        Producto matricial (multiplicación de matrices O(N*M*P)).
        Si A es (M x K) y B es (K x N), retorna C de (M x N).
        """
        if not isinstance(otra, MatrizMomera):
            otra = MatrizMomera(otra)

        if self._columnas != otra._filas:
            raise ValueError(
                f"No se pueden multiplicar matrices: columnas de A ({self._columnas}) "
                f"!= filas de B ({otra._filas})"
            )

        filas_a = self._filas
        cols_b = otra._columnas
        comun = self._columnas

        resultado = [[0.0 for _ in range(cols_b)] for _ in range(filas_a)]
        for i in range(filas_a):
            for k in range(comun):
                elem_a = self._datos[i][k]
                for j in range(cols_b):
                    resultado[i][j] += elem_a * otra._datos[k][j]

        return MatrizMomera(resultado)

    def transponer(self):
        """Retorna la matriz transpuesta (A^T)."""
        nuevos = [
            [self._datos[i][j] for i in range(self._filas)]
            for j in range(self._columnas)
        ]
        return MatrizMomera(nuevos)

    def __add__(self, otra):
        return self.suma(otra)

    def __sub__(self, otra):
        return self.resta(otra)

    def __mul__(self, otra):
        if isinstance(otra, (int, float)):
            return self.multiplicar_escalar(otra)
        return self.multiplicar_elementos(otra)

    def __matmul__(self, otra):
        return self.producto_punto(otra)

    def __repr__(self):
        return f"MatrizMomera(forma={self.forma}, datos={self._datos})"

    def __str__(self):
        lineas = []
        lineas.append(f"MatrizMomera ({self._filas}x{self._columnas}):")
        for fila in self._datos:
            formato_fila = [f"{v:8.3f}" if isinstance(v, float) else f"{v:8}" for v in fila]
            lineas.append("  [ " + " ".join(formato_fila) + " ]")
        return "\n".join(lineas)
