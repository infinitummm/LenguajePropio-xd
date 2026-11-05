import os
import unittest
from src.core.matrices_momeras import MatrizMomera
from src.core.ia_momera import (
    RegresionLinealMomera,
    PerceptronMomero,
    CerebroMomero,
    ArbolDecisionMomero,
    KMeansMomero
)
from src.core.datos_momeros import TablaMomo
from src.core.graficas_momeras import graficar_curva_perdida


class TestMatrizMomera(unittest.TestCase):

    def test_creacion_y_dimensiones(self):
        m = MatrizMomera([[1, 2], [3, 4]])
        self.assertEqual(m.forma, (2, 2))
        self.assertEqual(m.filas, 2)
        self.assertEqual(m.columnas, 2)

    def test_ceros_y_unos(self):
        ceros = MatrizMomera.ceros(2, 3)
        self.assertEqual(ceros.datos, [[0.0, 0.0, 0.0], [0.0, 0.0, 0.0]])
        unos = MatrizMomera.unos(2, 2)
        self.assertEqual(unos.datos, [[1.0, 1.0], [1.0, 1.0]])

    def test_producto_punto_y_transpuesta(self):
        a = MatrizMomera([[1, 2], [3, 4]])
        b = MatrizMomera([[2, 0], [1, 2]])
        c = a.producto_punto(b)
        self.assertEqual(c.datos, [[4.0, 4.0], [10.0, 8.0]])
        t = a.transponer()
        self.assertEqual(t.datos, [[1.0, 3.0], [2.0, 4.0]])

    def test_determinante_e_inversa(self):
        a = MatrizMomera([[4, 7], [2, 6]])
        self.assertAlmostEqual(a.determinante(), 10.0)
        inv = a.inversa()
        self.assertAlmostEqual(inv[0][0], 0.6)
        self.assertAlmostEqual(inv[0][1], -0.7)
        self.assertAlmostEqual(inv[1][0], -0.2)
        self.assertAlmostEqual(inv[1][1], 0.4)

    def test_gauss_jordan_sistema(self):
        a = MatrizMomera([[2, 1, 1], [1, 3, 2], [1, 1, 4]])
        sol = a.resolver_sistema([7, 13, 15])
        self.assertEqual(sol, [1.0, 2.0, 3.0])


class TestMachineLearningMomero(unittest.TestCase):

    def test_regresion_lineal_ols_y_gradiente(self):
        reg = RegresionLinealMomera()
        reg.entrenar([1, 2, 3, 4, 5], [3, 5, 7, 9, 11])
        coefs = reg.coeficientes()
        self.assertAlmostEqual(coefs["pendiente"], 2.0, places=4)
        self.assertAlmostEqual(coefs["intercepto"], 1.0, places=4)

        reg_gd = RegresionLinealMomera()
        reg_gd.entrenar([1, 2, 3, 4, 5], [3, 5, 7, 9, 11], epocas=800, tasa_aprendizaje=0.05)
        self.assertAlmostEqual(reg_gd.predecir(6), 13.0, places=1)
        self.assertLess(reg_gd.historial_costo[-1], reg_gd.historial_costo[0])

    def test_perceptron_simple(self):
        p = PerceptronMomero(2, tipo_activacion="sigmoide")
        p.entrenar([[0, 0], [0, 1], [1, 0], [1, 1]], [0, 1, 1, 1], epocas=300, tasa_aprendizaje=0.2)
        self.assertGreater(p.predecir([1, 1]), 0.8)
        self.assertLess(p.predecir([0, 0]), 0.4)

    def test_cerebro_momero_mlp(self):
        mlp = CerebroMomero([2, 4, 1])
        mlp.entrenar([[0, 0], [0, 1], [1, 0], [1, 1]], [0, 1, 1, 0], epocas=200, tasa_aprendizaje=0.2)
        self.assertEqual(len(mlp.historial_perdida), 200)
        self.assertTrue(all(p >= 0 for p in mlp.historial_perdida))

    def test_arbol_decision(self):
        arbol = ArbolDecisionMomero(max_profundidad=3)
        X = [[10, 100], [12, 110], [50, 500], [55, 520]]
        y = ["Bajo", "Bajo", "Alto", "Alto"]
        arbol.entrenar(X, y)
        self.assertEqual(arbol.predecir([11, 105]), "Bajo")
        self.assertEqual(arbol.predecir([52, 510]), "Alto")

    def test_kmeans_clustering(self):
        km = KMeansMomero(k=2, max_iter=20)
        X = [[1, 1], [2, 1], [10, 10], [11, 10]]
        km.ajustar(X)
        self.assertEqual(len(km.centroides), 2)
        self.assertEqual(km.etiquetas[0], km.etiquetas[1])
        self.assertEqual(km.etiquetas[2], km.etiquetas[3])
        self.assertNotEqual(km.etiquetas[0], km.etiquetas[2])

    def test_graficar_curva_perdida(self):
        reg = RegresionLinealMomera()
        reg.entrenar([1, 2, 3], [2, 4, 6], epocas=15, tasa_aprendizaje=0.01)
        ruta = "salidas/test_curva_perdida.png"
        res = graficar_curva_perdida(reg, ruta)
        self.assertTrue(os.path.exists(ruta))
        with open(ruta, "rb") as f:
            firma = f.read(8)
        self.assertEqual(firma, b"\x89PNG\r\n\x1a\n")


class TestDatosNoCSV(unittest.TestCase):

    def test_desde_json_y_txt(self):
        datos = [{"a": 1, "b": "momo"}, {"a": 2, "b": "grasa"}]
        tabla = TablaMomo.desde_json(datos)
        self.assertEqual(tabla.columnas, ["a", "b"])
        self.assertEqual(len(tabla), 2)

        tabla_txt = TablaMomo.desde_txt("datos/kaggle_ecommerce_clientes.txt")
        self.assertIn("gasto_usd", tabla_txt.columnas)
        self.assertEqual(len(tabla_txt), 15)

    def test_crear_en_memoria(self):
        tabla = TablaMomo.crear_en_memoria(["col1", "col2"], [[10, 20], [30, 40]])
        self.assertEqual(tabla.columnas, ["col1", "col2"])
        self.assertEqual(len(tabla), 2)


if __name__ == "__main__":
    unittest.main()
