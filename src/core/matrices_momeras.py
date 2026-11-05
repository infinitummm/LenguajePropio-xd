import random


class MatrizMomera:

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
                    self._datos = [[float(val) for val in datos]]
                    self._filas = 1
                    self._columnas = len(datos)
            else:
                raise TypeError(f"Formato no valido para MatrizMomera: {type(datos).__name__}")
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
        return self._filas

    @property
    def columnas(self):
        return self._columnas

    @property
    def forma(self):
        return (self._filas, self._columnas)

    @property
    def datos(self):
        return self._datos

    def a_lista(self):
        return [list(fila) for fila in self._datos]

    @classmethod
    def ceros(cls, filas, columnas):
        return cls([[0.0 for _ in range(columnas)] for _ in range(filas)])

    @classmethod
    def unos(cls, filas, columnas):
        return cls([[1.0 for _ in range(columnas)] for _ in range(filas)])

    @classmethod
    def identidad(cls, n):
        return cls([[1.0 if i == j else 0.0 for j in range(n)] for i in range(n)])

    @classmethod
    def aleatoria(cls, filas, columnas, min_val=-1.0, max_val=1.0):
        return cls([[random.uniform(min_val, max_val) for _ in range(columnas)] for _ in range(filas)])

    def __len__(self):
        return self._filas

    def __getitem__(self, idx):
        return self._datos[idx]

    def __setitem__(self, idx, valor):
        self._datos[idx] = list(valor)

    def suma(self, otra):
        if isinstance(otra, (int, float)):
            return MatrizMomera([[self._datos[i][j] + otra for j in range(self._columnas)] for i in range(self._filas)])
        if not isinstance(otra, MatrizMomera):
            otra = MatrizMomera(otra)
        if self.forma != otra.forma:
            raise ValueError(f"Dimensiones incompatibles: {self.forma} vs {otra.forma}")
        return MatrizMomera([[self._datos[i][j] + otra._datos[i][j] for j in range(self._columnas)] for i in range(self._filas)])

    def resta(self, otra):
        if isinstance(otra, (int, float)):
            return MatrizMomera([[self._datos[i][j] - otra for j in range(self._columnas)] for i in range(self._filas)])
        if not isinstance(otra, MatrizMomera):
            otra = MatrizMomera(otra)
        if self.forma != otra.forma:
            raise ValueError(f"Dimensiones incompatibles: {self.forma} vs {otra.forma}")
        return MatrizMomera([[self._datos[i][j] - otra._datos[i][j] for j in range(self._columnas)] for i in range(self._filas)])

    def multiplicar_escalar(self, k):
        k = float(k)
        return MatrizMomera([[self._datos[i][j] * k for j in range(self._columnas)] for i in range(self._filas)])

    def multiplicar_elementos(self, otra):
        if not isinstance(otra, MatrizMomera):
            otra = MatrizMomera(otra)
        if self.forma != otra.forma:
            raise ValueError(f"Dimensiones incompatibles: {self.forma} vs {otra.forma}")
        return MatrizMomera([[self._datos[i][j] * otra._datos[i][j] for j in range(self._columnas)] for i in range(self._filas)])

    def producto_punto(self, otra):
        if not isinstance(otra, MatrizMomera):
            otra = MatrizMomera(otra)
        if self._columnas != otra._filas:
            raise ValueError(f"Columnas de A ({self._columnas}) != filas de B ({otra._filas})")
        res = [[0.0 for _ in range(otra._columnas)] for _ in range(self._filas)]
        for i in range(self._filas):
            for k in range(self._columnas):
                elem_a = self._datos[i][k]
                for j in range(otra._columnas):
                    res[i][j] += elem_a * otra._datos[k][j]
        return MatrizMomera(res)

    def transponer(self):
        return MatrizMomera([[self._datos[i][j] for i in range(self._filas)] for j in range(self._columnas)])

    def determinante(self):
        if self._filas != self._columnas or self._filas == 0:
            raise ValueError("El determinante requiere una matriz cuadrada no vacia")
        n = self._filas
        mat = [list(fila) for fila in self._datos]
        signo = 1.0
        for i in range(n):
            max_fila = max(range(i, n), key=lambda r: abs(mat[r][i]))
            if abs(mat[max_fila][i]) < 1e-12:
                return 0.0
            if max_fila != i:
                mat[i], mat[max_fila] = mat[max_fila], mat[i]
                signo *= -1.0
            pivote = mat[i][i]
            for r in range(i + 1, n):
                factor = mat[r][i] / pivote
                for c in range(i, n):
                    mat[r][c] -= factor * mat[i][c]
        det = signo
        for i in range(n):
            det *= mat[i][i]
        return round(det, 10)

    def gauss_jordan(self):
        mat = [list(fila) for fila in self._datos]
        filas, cols = self._filas, self._columnas
        fila_piv = 0
        for col in range(cols):
            if fila_piv >= filas:
                break
            max_r = max(range(fila_piv, filas), key=lambda r: abs(mat[r][col]))
            if abs(mat[max_r][col]) < 1e-12:
                continue
            mat[fila_piv], mat[max_r] = mat[max_r], mat[fila_piv]
            piv = mat[fila_piv][col]
            mat[fila_piv] = [val / piv for val in mat[fila_piv]]
            for r in range(filas):
                if r != fila_piv and abs(mat[r][col]) > 1e-12:
                    factor = mat[r][col]
                    mat[r] = [mat[r][c] - factor * mat[fila_piv][c] for c in range(cols)]
            fila_piv += 1
        mat_limpia = [[round(v, 8) if abs(v) > 1e-12 else 0.0 for v in f] for f in mat]
        return MatrizMomera(mat_limpia)

    def inversa(self):
        if self._filas != self._columnas or self._filas == 0:
            raise ValueError("Solo las matrices cuadradas tienen inversa")
        n = self._filas
        aumentada = [
            list(self._datos[i]) + [1.0 if i == j else 0.0 for j in range(n)]
            for i in range(n)
        ]
        for i in range(n):
            max_r = max(range(i, n), key=lambda r: abs(aumentada[r][i]))
            if abs(aumentada[max_r][i]) < 1e-12:
                raise ValueError("La matriz es singular (determinante 0) y no tiene inversa")
            aumentada[i], aumentada[max_r] = aumentada[max_r], aumentada[i]
            piv = aumentada[i][i]
            aumentada[i] = [v / piv for v in aumentada[i]]
            for r in range(n):
                if r != i:
                    factor = aumentada[r][i]
                    aumentada[r] = [aumentada[r][c] - factor * aumentada[i][c] for c in range(2 * n)]
        inv = [[round(v, 8) if abs(v) > 1e-12 else 0.0 for v in fila[n:]] for fila in aumentada]
        return MatrizMomera(inv)

    def resolver_sistema(self, b):
        if self._filas != self._columnas:
            raise ValueError("La matriz de coeficientes A debe ser cuadrada")
        n = self._filas
        vec_b = [float(x[0] if isinstance(x, (list, tuple)) else x) for x in b]
        if len(vec_b) != n:
            raise ValueError(f"Dimension de b ({len(vec_b)}) no coincide con A ({n})")
        aumentada = [list(self._datos[i]) + [vec_b[i]] for i in range(n)]
        reducida = MatrizMomera(aumentada).gauss_jordan()
        for i in range(n):
            if abs(reducida[i][i] - 1.0) > 1e-6:
                raise ValueError("El sistema no tiene solucion unica")
        return [round(reducida[i][n], 8) for i in range(n)]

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
        lineas = [f"MatrizMomera ({self._filas}x{self._columnas}):"]
        for fila in self._datos:
            formato_fila = [f"{v:8.3f}" if isinstance(v, float) else f"{v:8}" for v in fila]
            lineas.append("  [ " + " ".join(formato_fila) + " ]")
        return "\n".join(lineas)
