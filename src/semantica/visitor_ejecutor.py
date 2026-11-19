"""
Visitor Intérprete y Ejecutor Semántico - MomoLang XD
=====================================================
Asignatura: Lenguajes de Programación y Transducción (2026-2)
Universidad Sergio Arboleda

Recorre el Árbol de Análisis Sintáctico (Parse Tree) de ANTLR4,
evalúa semánticamente las sentencias, gestiona ámbitos en la Tabla de Símbolos,
ejecuta funciones de usuario, bucles (while/for), condicionales y operaciones
vectoriales y tabulares.
"""

import math
import os
import time
import tracemalloc
try:
    import resource
except ImportError:
    resource = None
from src.parser.LenguajeMomoXDVisitor import LenguajeMomoXDVisitor
from src.parser.LenguajeMomoXDParser import LenguajeMomoXDParser
from src.core.datos_momeros import TablaMomo, SerieMomo, AgrupamientoMomo
from src.core.matematica_momera import (
    VectorMomo,
    sumar_papus,
    multiplicacion,
    resta,
    division,
    momo_random
)
from src.core.estructuras_momeras import PilaMomera, ColaMomera, ListaMomera, MapaMomero
from src.core.matrices_momeras import MatrizMomera
from src.core.ia_momera import (
    RegresionLinealMomera,
    PerceptronMomero,
    CerebroMomero,
    ArbolDecisionMomero,
    KMeansMomero,
    sigmoide as _sigmoide_fn
)
from src.core.graficas_momeras import (
    graficar_barras,
    graficar_lineas,
    graficar_dispersion,
    graficar_histograma,
    graficar_cajas,
    graficar_curva_perdida,
    graficar_perdida
)
from src.semantica.tabla_simbolos import TablaSimbolos, ErrorSemantico, SimboloFuncion


class RetornoMomoException(Exception):
    """Excepción interna para desenrollar la pila en sentencias de retorno (suelta_el_momo)."""

    def __init__(self, valor=None):
        self.valor = valor


class VisitorEjecutor(LenguajeMomoXDVisitor):
    """
    Intérprete semántico que recorre el Parse Tree y ejecuta el programa .xd
    """

    def __init__(self, tabla_simbolos=None):
        super().__init__()
        self.ts = tabla_simbolos or TablaSimbolos()
        self.tabla_actual = None  # Contexto activo para resolución de columnas en pipelines
        self.salidas_generadas = []
        self.graficas_generadas = []
        self._perf_inicio_t = time.perf_counter()
        self._perf_tracemalloc_iniciado = False

    @staticmethod
    def _obtener_rss_mb():
        """Obtiene la memoria física máxima del proceso (Peak RSS) en MB."""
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
            # En Linux ru_maxrss viene en KB; en macOS viene en bytes
            return (rss / (1024.0 * 1024.0)) if os.uname().sysname == "Darwin" else (rss / 1024.0)
        return 0.0

    def visitPrograma(self, ctx: LenguajeMomoXDParser.ProgramaContext):
        resultado = None
        for sentencia in ctx.sentencia():
            resultado = self.visit(sentencia)
        return resultado

    def visitSentencia(self, ctx: LenguajeMomoXDParser.SentenciaContext):
        if ctx.asignacion():
            return self.visit(ctx.asignacion())
        elif ctx.asignacionIndexada():
            return self.visit(ctx.asignacionIndexada())
        elif ctx.instruccionImprimir():
            return self.visit(ctx.instruccionImprimir())
        elif ctx.instruccionGuardado():
            return self.visit(ctx.instruccionGuardado())
        elif ctx.instruccionVisualizacion():
            return self.visit(ctx.instruccionVisualizacion())
        elif ctx.instruccionSi():
            return self.visit(ctx.instruccionSi())
        elif ctx.instruccionMientras():
            return self.visit(ctx.instruccionMientras())
        elif ctx.instruccionPara():
            return self.visit(ctx.instruccionPara())
        elif ctx.definicionFuncion():
            return self.visit(ctx.definicionFuncion())
        elif ctx.instruccionRetorno():
            return self.visit(ctx.instruccionRetorno())
        elif ctx.llamadaFuncion():
            return self.visit(ctx.llamadaFuncion())
        elif ctx.expresionAritmetica():
            return self.visit(ctx.expresionAritmetica())
        return None

    # -------------------------------------------------------------------------
    # Asignaciones y Pipelines
    # -------------------------------------------------------------------------

    def visitAsignacion(self, ctx: LenguajeMomoXDParser.AsignacionContext):
        nombre_var = ctx.ID().getText()
        valor = self.visit(ctx.expresionPipeline())
        self.ts.asignar_existente_o_local(nombre_var, valor)
        return valor

    def visitAsignacionIndexada(self, ctx: LenguajeMomoXDParser.AsignacionIndexadaContext):
        nombre_var = ctx.ID().getText()
        coleccion = self.ts.obtener(nombre_var, linea=ctx.start.line, columna=ctx.start.column)
        indice = self.visit(ctx.expresionAritmetica(0))
        valor = self.visit(ctx.expresionAritmetica(1))

        if isinstance(coleccion, (ListaMomera, list)):
            try:
                coleccion[int(indice)] = valor
            except Exception as e:
                raise ErrorSemantico(str(e), linea=ctx.start.line, columna=ctx.start.column)
        elif isinstance(coleccion, (MapaMomero, dict)):
            coleccion[indice] = valor
        else:
            raise ErrorSemantico(f"La variable '{nombre_var}' no admite asignación por índice.", linea=ctx.start.line, columna=ctx.start.column)
        return valor

    def visitExpresionPipeline(self, ctx: LenguajeMomoXDParser.ExpresionPipelineContext):
        resultado = self.visit(ctx.expresionBase())

        for op in ctx.operacionPipeline():
            anterior_tabla = self.tabla_actual
            self.tabla_actual = resultado
            try:
                resultado = self.visit(op)
            finally:
                self.tabla_actual = anterior_tabla

        return resultado

    def visitExpresionBase(self, ctx: LenguajeMomoXDParser.ExpresionBaseContext):
        if ctx.instruccionCarga():
            return self.visit(ctx.instruccionCarga())
        elif ctx.expresionAritmetica():
            return self.visit(ctx.expresionAritmetica())
        return None

    # -------------------------------------------------------------------------
    # Carga, Guardado e Impresión
    # -------------------------------------------------------------------------

    def visitInstruccionCarga(self, ctx: LenguajeMomoXDParser.InstruccionCargaContext):
        ruta_archivo = ctx.CADENA(0).getText().strip('"\'')
        separador = ","
        if ctx.SEPARADOR():
            separador = ctx.CADENA(1).getText().strip('"\'')

        linea = ctx.start.line
        col = ctx.start.column

        if not os.path.exists(ruta_archivo):
            raise ErrorSemantico(
                mensaje=f"No se encuentra el archivo CSV '{ruta_archivo}'. Revisa la ruta especificada.",
                linea=linea,
                columna=col,
                tipo_error="ARCHIVO_NO_ENCONTRADO"
            )

        tabla = TablaMomo.pasa_el_pack(ruta_archivo, separador=separador)
        return tabla

    def visitInstruccionGuardado(self, ctx: LenguajeMomoXDParser.InstruccionGuardadoContext):
        nombre_var = ctx.ID().getText()
        ruta_salida = ctx.CADENA().getText().strip('"\'')
        linea = ctx.start.line
        col = ctx.start.column

        objeto = self.ts.obtener(nombre_var, linea=linea, columna=col)
        if not isinstance(objeto, TablaMomo):
            raise ErrorSemantico(
                mensaje=f"Solo se pueden guardar tablas de datos en CSV. La variable '{nombre_var}' es de tipo '{self.ts.inferir_tipo(objeto)}'.",
                linea=linea,
                columna=col,
                tipo_error="TIPO_INCOMPATIBLE"
            )

        objeto.subir_al_grupo(ruta_salida)
        self.salidas_generadas.append(ruta_salida)
        print(f"[CSV Exportado :v] Tabla '{nombre_var}' guardada en '{ruta_salida}' ({objeto.num_filas} filas).")
        return ruta_salida

    def visitInstruccionImprimir(self, ctx: LenguajeMomoXDParser.InstruccionImprimirContext):
        if ctx.expresionAritmetica():
            val = self.visit(ctx.expresionAritmetica())
        elif ctx.CADENA():
            val = ctx.CADENA().getText().strip('"\'')
        elif ctx.ID():
            nombre = ctx.ID().getText()
            val = self.ts.obtener(nombre, linea=ctx.start.line, columna=ctx.start.column)
        else:
            val = ""

        if isinstance(val, TablaMomo):
            print(val.ver_primeras_filas(5))
        elif isinstance(val, VectorMomo):
            print(val.datos)
        else:
            print(val)
        return val

    # -------------------------------------------------------------------------
    # Operaciones del Pipeline (|:v>)
    # -------------------------------------------------------------------------

    def visitOperacionPipeline(self, ctx: LenguajeMomoXDParser.OperacionPipelineContext):
        return self.visitChildren(ctx)

    def visitOperacionSeleccionar(self, ctx: LenguajeMomoXDParser.OperacionSeleccionarContext):
        if not isinstance(self.tabla_actual, TablaMomo):
            raise ErrorSemantico(
                mensaje="La operación 'escojo_a' solo puede aplicarse sobre una tabla de datos.",
                linea=ctx.start.line,
                columna=ctx.start.column,
                tipo_error="OPERACION_INVALIDA"
            )

        columnas_pedidas = self.visit(ctx.listaIDs())
        for col in columnas_pedidas:
            if col not in self.tabla_actual.columnas:
                raise ErrorSemantico(
                    mensaje=f"La columna '{col}' no existe en el dataset. Columnas disponibles: {self.tabla_actual.columnas}",
                    linea=ctx.start.line,
                    columna=ctx.start.column,
                    tipo_error="COLUMNA_INEXISTENTE"
                )

        return self.tabla_actual.escojo_a(columnas_pedidas)

    def visitOperacionFiltrar(self, ctx: LenguajeMomoXDParser.OperacionFiltrarContext):
        if not isinstance(self.tabla_actual, TablaMomo):
            raise ErrorSemantico(
                mensaje="La operación de filtrado 'but_te_enteras_que' requiere una tabla de datos.",
                linea=ctx.start.line,
                columna=ctx.start.column,
                tipo_error="OPERACION_INVALIDA"
            )

        mascara = self.visit(ctx.expresionBooleana())
        return self.tabla_actual.but_te_enteras_que(mascara)

    def visitOperacionCrearColumna(self, ctx: LenguajeMomoXDParser.OperacionCrearColumnaContext):
        if not isinstance(self.tabla_actual, TablaMomo):
            raise ErrorSemantico(
                mensaje="La creación de columnas 'el_futuro_es_hoy_oiste_viejo' requiere una tabla de datos.",
                linea=ctx.start.line,
                columna=ctx.start.column,
                tipo_error="OPERACION_INVALIDA"
            )

        nombre_col = ctx.ID().getText()
        valores_calculados = self.visit(ctx.expresionAritmetica())

        nueva_tabla = TablaMomo(dict(self.tabla_actual._columnas))
        nueva_tabla.el_futuro_es_hoy_oiste_viejo(nombre_col, valores_calculados)
        return nueva_tabla

    def visitOperacionOrdenar(self, ctx: LenguajeMomoXDParser.OperacionOrdenarContext):
        if not isinstance(self.tabla_actual, TablaMomo):
            raise ErrorSemantico(
                mensaje="La operación 'ordenar_a_los_papus' requiere una tabla de datos.",
                linea=ctx.start.line,
                columna=ctx.start.column,
                tipo_error="OPERACION_INVALIDA"
            )

        columna = ctx.ID().getText()
        if columna not in self.tabla_actual.columnas:
            raise ErrorSemantico(
                mensaje=f"No se puede ordenar por la columna '{columna}' porque no existe. Columnas: {self.tabla_actual.columnas}",
                linea=ctx.start.line,
                columna=ctx.start.column,
                tipo_error="COLUMNA_INEXISTENTE"
            )

        ascendente = True
        if ctx.DE_ARRIBA_A_ABAJO() or ctx.DESCENDENTE():
            ascendente = False

        return self.tabla_actual.ordenar_a_los_papus(columna, ascendente=ascendente)

    def visitOperacionAgrupar(self, ctx: LenguajeMomoXDParser.OperacionAgruparContext):
        if not isinstance(self.tabla_actual, TablaMomo):
            raise ErrorSemantico(
                mensaje="La agrupación 'juntar_a_la_grasa_por' requiere una tabla de datos.",
                linea=ctx.start.line,
                columna=ctx.start.column,
                tipo_error="OPERACION_INVALIDA"
            )

        columnas_agrupar = self.visit(ctx.listaIDs())
        for col in columnas_agrupar:
            if col not in self.tabla_actual.columnas:
                raise ErrorSemantico(
                    mensaje=f"No se puede agrupar por '{col}' porque no existe en la tabla. Columnas: {self.tabla_actual.columnas}",
                    linea=ctx.start.line,
                    columna=ctx.start.column,
                    tipo_error="COLUMNA_INEXISTENTE"
                )

        agrupamiento = self.tabla_actual.juntar_a_la_grasa_por(columnas_agrupar)
        if ctx.listaAgregaciones():
            lista_aggs = self.visit(ctx.listaAgregaciones())
            return agrupamiento.sacar_cuentas(lista_aggs)
        return agrupamiento

    def visitOperacionResumir(self, ctx: LenguajeMomoXDParser.OperacionResumirContext):
        if not isinstance(self.tabla_actual, AgrupamientoMomo):
            raise ErrorSemantico(
                mensaje="La operación 'sacar_cuentas' o 'calcular' debe aplicarse después de agrupar con 'juntar_a_la_grasa_por'.",
                linea=ctx.start.line,
                columna=ctx.start.column,
                tipo_error="OPERACION_INVALIDA"
            )

        lista_aggs = self.visit(ctx.listaAgregaciones())
        return self.tabla_actual.sacar_cuentas(lista_aggs)

    def visitListaAgregaciones(self, ctx: LenguajeMomoXDParser.ListaAgregacionesContext):
        agregaciones = []
        for agg_ctx in ctx.agregacion():
            nombre_salida, func_nombre, col_origen = self.visit(agg_ctx)
            agregaciones.append((nombre_salida, func_nombre, col_origen))
        return agregaciones

    def visitAgregacion(self, ctx: LenguajeMomoXDParser.AgregacionContext):
        if ctx.COMO():
            func_nombre = ctx.funcionAgg(0).getText()
            col_origen = None
            if len(ctx.funcionAgg()) > 1:
                col_origen = ctx.funcionAgg(1).getText()
            elif len(ctx.ID()) > 1:
                col_origen = ctx.ID(0).getText()
                nombre_salida = ctx.ID(1).getText()
                return (nombre_salida, func_nombre, col_origen)
            
            # Si solo hay 1 ID, es el nombre_salida tras COMO
            nombre_salida = ctx.ID(0).getText() if ctx.ID() else f"{func_nombre}_res"
            return (nombre_salida, func_nombre, col_origen)
        else:
            nombre_salida = ctx.ID(0).getText() if ctx.ID() else "resultado"
            func_nombre = ctx.funcionAgg(0).getText()
            col_origen = None
            if len(ctx.ID()) > 1:
                col_origen = ctx.ID(1).getText()
            elif len(ctx.funcionAgg()) > 1:
                col_origen = ctx.funcionAgg(1).getText()
            return (nombre_salida, func_nombre, col_origen)

    # -------------------------------------------------------------------------
    # Visualizaciones
    # -------------------------------------------------------------------------

    def visitInstruccionVisualizacion(self, ctx: LenguajeMomoXDParser.InstruccionVisualizacionContext):
        nombre_tabla = ctx.ID().getText()
        tipo_graf = ctx.tipoGrafico().getText()
        tabla = self.ts.obtener(nombre_tabla, linea=ctx.start.line, columna=ctx.start.column)

        if not isinstance(tabla, TablaMomo):
            raise ErrorSemantico(
                f"La visualización '{tipo_graf}' requiere una TablaMomo, pero '{nombre_tabla}' es {type(tabla).__name__}.",
                linea=ctx.start.line,
                columna=ctx.start.column
            )

        # Extraer parámetros opcionales
        titulo = f"Grafico MomoLang XD - {nombre_tabla}"
        eje_x = ""
        eje_y = ""
        guardar = None

        for i in range(ctx.getChildCount()):
            hijo = ctx.getChild(i)
            t = hijo.getText().lower().strip()
            if t == "titulo" and i + 1 < ctx.getChildCount():
                titulo = ctx.getChild(i + 1).getText().strip('"\'')
            elif t in ("eje_x", "ejex") and i + 1 < ctx.getChildCount():
                eje_x = ctx.getChild(i + 1).getText().strip('"\'')
            elif t in ("eje_y", "ejey") and i + 1 < ctx.getChildCount():
                eje_y = ctx.getChild(i + 1).getText().strip('"\'')
            elif t == "guardar" and i + 1 < ctx.getChildCount():
                guardar = ctx.getChild(i + 1).getText().strip('"\'')

        if not guardar:
            tipo_limpio = tipo_graf.replace("graficar_momos_en_", "")
            guardar = f"salidas/{nombre_tabla}_{tipo_limpio}.png"
        elif guardar.endswith(".svg"):
            guardar = guardar[:-4] + ".png"
        elif not guardar.endswith(".png"):
            guardar = guardar + ".png"

        # Clasificar columnas en numéricas y categóricas/texto
        columnas = tabla.columnas
        columnas_numericas = []
        columnas_texto = []
        for c in columnas:
            muestra = [v for v in (tabla[c].datos if hasattr(tabla[c], 'datos') else tabla[c]) if v is not None]
            es_num = False
            if muestra:
                es_num = all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in muestra[:10])
            if es_num:
                columnas_numericas.append(c)
            else:
                columnas_texto.append(c)

        # Detectar columnas X e Y adecuadas
        col_x = None
        col_y = None

        if eje_x:
            for c in columnas:
                if c.lower() == eje_x.lower():
                    col_x = c
                    break
            if not col_x:
                for c in columnas:
                    if c.lower() in eje_x.lower():
                        col_x = c
                        break

        if eje_y:
            for c in columnas:
                if c.lower() == eje_y.lower():
                    col_y = c
                    break
            if not col_y:
                for c in columnas:
                    if c.lower() in eje_y.lower():
                        col_y = c
                        break

        # Fallbacks de columnas según tipo de gráfico
        if tipo_graf in ("graficar_momos_en_barras", "graficar_momos_en_lineas"):
            if not col_x:
                col_x = columnas_texto[0] if columnas_texto else columnas[0]
            if not col_y:
                cols_num_disp = [c for c in columnas_numericas if c != col_x]
                if cols_num_disp:
                    col_y = cols_num_disp[0]
                elif columnas_numericas:
                    col_y = columnas_numericas[0]
                else:
                    col_y = columnas[1] if len(columnas) > 1 else columnas[0]
            if tipo_graf == "graficar_momos_en_barras":
                archivo = graficar_barras(tabla, col_x, col_y, titulo=titulo, eje_x=eje_x or col_x, eje_y=eje_y or col_y, ruta_salida=guardar)
            else:
                archivo = graficar_lineas(tabla, col_x, col_y, titulo=titulo, eje_x=eje_x or col_x, eje_y=eje_y or col_y, ruta_salida=guardar)

        elif tipo_graf == "graficar_momos_en_dispersion":
            if not col_x:
                col_x = columnas_numericas[0] if columnas_numericas else columnas[0]
            if not col_y:
                col_y = columnas_numericas[1] if len(columnas_numericas) > 1 else (columnas_numericas[0] if columnas_numericas else columnas[-1])
            archivo = graficar_dispersion(tabla, col_x, col_y, titulo=titulo, eje_x=eje_x or col_x, eje_y=eje_y or col_y, ruta_salida=guardar)

        elif tipo_graf == "graficar_momos_en_histograma":
            if not col_x:
                col_x = col_y or (columnas_numericas[0] if columnas_numericas else columnas[-1])
            archivo = graficar_histograma(tabla, col_x, bins=6, titulo=titulo, eje_x=eje_x or col_x, eje_y=eje_y or "Frecuencia", ruta_salida=guardar)

        elif tipo_graf == "graficar_momos_en_cajas":
            if not col_x:
                col_x = col_y or (columnas_numericas[0] if columnas_numericas else columnas[-1])
            archivo = graficar_cajas(tabla, col_x, None, titulo=titulo, eje_x=eje_x or col_x, eje_y=eje_y or "Valor", ruta_salida=guardar)
        else:
            raise ErrorSemantico(f"Tipo de visualización no soportado: '{tipo_graf}'", linea=ctx.start.line, columna=ctx.start.column)

        print(f"[Visualización PNG :v] '{tipo_graf}' generado exitosamente en '{archivo}'.")
        self.graficas_generadas.append(archivo)
        return None

    # -------------------------------------------------------------------------
    # Condicionales (si_el_papu / si_pasa_esto)
    # -------------------------------------------------------------------------

    def visitInstruccionSi(self, ctx: LenguajeMomoXDParser.InstruccionSiContext):
        condicion = self.visit(ctx.expresionBooleana())
        if isinstance(condicion, VectorMomo):
            es_verdad = any(condicion.datos)
        else:
            es_verdad = bool(condicion)

        if es_verdad:
            return self.visit(ctx.bloque(0))
        elif len(ctx.bloque()) > 1:
            return self.visit(ctx.bloque(1))
        return None

    # -------------------------------------------------------------------------
    # Ciclos (mientras_el_papu & para_cada_papu)
    # -------------------------------------------------------------------------

    def visitInstruccionMientras(self, ctx: LenguajeMomoXDParser.InstruccionMientrasContext):
        limite_seguridad = 1000000
        iteraciones = 0
        resultado = None

        while True:
            condicion = self.visit(ctx.expresionBooleana())
            if isinstance(condicion, VectorMomo):
                es_verdad = any(condicion.datos)
            else:
                es_verdad = bool(condicion)

            if not es_verdad:
                break

            resultado = self.visit(ctx.bloque())
            iteraciones += 1
            if iteraciones > limite_seguridad:
                raise ErrorSemantico(
                    f"Bucle 'mientras_el_papu' excedió el límite de seguridad de {limite_seguridad} iteraciones.",
                    linea=ctx.start.line,
                    columna=ctx.start.column,
                    tipo_error="BUCLE_INFINITO"
                )

        return resultado

    def visitInstruccionPara(self, ctx: LenguajeMomoXDParser.InstruccionParaContext):
        nombre_var = ctx.ID().getText()
        inicio = self.visit(ctx.expresionAritmetica(0))
        fin = self.visit(ctx.expresionAritmetica(1))

        if not isinstance(inicio, int) or not isinstance(fin, int):
            try:
                inicio = int(inicio)
                fin = int(fin)
            except Exception:
                raise ErrorSemantico(
                    f"Los límites de 'para_cada_papu' deben ser enteros. Se recibió desde={inicio}, hasta={fin}.",
                    linea=ctx.start.line,
                    columna=ctx.start.column,
                    tipo_error="TIPO_INCOMPATIBLE"
                )

        paso = 1 if inicio <= fin else -1
        resultado = None
        for val in range(inicio, fin + paso, paso):
            self.ts.asignar_existente_o_local(nombre_var, val)
            resultado = self.visit(ctx.bloque())

        return resultado

    # -------------------------------------------------------------------------
    # Funciones de Usuario y Retornos
    # -------------------------------------------------------------------------

    def visitDefinicionFuncion(self, ctx: LenguajeMomoXDParser.DefinicionFuncionContext):
        nombre_func = ctx.ID().getText()
        parametros = []
        if ctx.listaParametros():
            parametros = [p.getText() for p in ctx.listaParametros().parametro()]

        cuerpo_bloque = ctx.bloque()
        self.ts.definir_funcion(nombre_func, parametros, cuerpo_bloque)
        return None

    def visitInstruccionRetorno(self, ctx: LenguajeMomoXDParser.InstruccionRetornoContext):
        valor = None
        if ctx.expresionAritmetica():
            valor = self.visit(ctx.expresionAritmetica())
        raise RetornoMomoException(valor)

    def visitBloque(self, ctx: LenguajeMomoXDParser.BloqueContext):
        resultado = None
        for s in ctx.sentencia():
            resultado = self.visit(s)
        return resultado

    # -------------------------------------------------------------------------
    # Expresiones Booleanas y Lógicas
    # -------------------------------------------------------------------------

    def visitExpresionBooleana(self, ctx: LenguajeMomoXDParser.ExpresionBooleanaContext):
        return self.visit(ctx.expresionLogicaOr())

    def visitExpresionLogicaOr(self, ctx: LenguajeMomoXDParser.ExpresionLogicaOrContext):
        resultado = self.visit(ctx.expresionLogicaAnd(0))
        for i in range(1, len(ctx.expresionLogicaAnd())):
            siguiente = self.visit(ctx.expresionLogicaAnd(i))
            if isinstance(resultado, VectorMomo) or isinstance(siguiente, VectorMomo):
                d1 = resultado.datos if isinstance(resultado, VectorMomo) else [bool(resultado)]
                d2 = siguiente.datos if isinstance(siguiente, VectorMomo) else [bool(siguiente)]
                max_len = max(len(d1), len(d2))
                d1_ext = d1 * max_len if len(d1) == 1 else d1
                d2_ext = d2 * max_len if len(d2) == 1 else d2
                resultado = VectorMomo([a or b for a, b in zip(d1_ext, d2_ext)])
            else:
                resultado = bool(resultado) or bool(siguiente)
        return resultado

    def visitExpresionLogicaAnd(self, ctx: LenguajeMomoXDParser.ExpresionLogicaAndContext):
        resultado = self.visit(ctx.expresionLogicaNot(0))
        for i in range(1, len(ctx.expresionLogicaNot())):
            siguiente = self.visit(ctx.expresionLogicaNot(i))
            if isinstance(resultado, VectorMomo) or isinstance(siguiente, VectorMomo):
                d1 = resultado.datos if isinstance(resultado, VectorMomo) else [bool(resultado)]
                d2 = siguiente.datos if isinstance(siguiente, VectorMomo) else [bool(siguiente)]
                max_len = max(len(d1), len(d2))
                d1_ext = d1 * max_len if len(d1) == 1 else d1
                d2_ext = d2 * max_len if len(d2) == 1 else d2
                resultado = VectorMomo([a and b for a, b in zip(d1_ext, d2_ext)])
            else:
                resultado = bool(resultado) and bool(siguiente)
        return resultado

    def visitExpresionLogicaNot(self, ctx: LenguajeMomoXDParser.ExpresionLogicaNotContext):
        val = self.visit(ctx.expresionRelacional())
        if ctx.NO_ES_CIERTO() or ctx.NOT_OP():
            if isinstance(val, VectorMomo):
                return VectorMomo([not x for x in val.datos])
            return not bool(val)
        return val

    def visitExpresionRelacional(self, ctx: LenguajeMomoXDParser.ExpresionRelacionalContext):
        if ctx.PAREN_IZQ():
            return self.visit(ctx.expresionBooleana())
        if ctx.opRelacional():
            izq = self.visit(ctx.expresionAritmetica(0))
            der = self.visit(ctx.expresionAritmetica(1))
            op = ctx.opRelacional().getText()
            if op == ">":
                return izq > der
            elif op == ">=":
                return izq >= der
            elif op == "<":
                return izq < der
            elif op == "<=":
                return izq <= der
            elif op == "==":
                return izq == der
            elif op == "!=":
                return izq != der
            raise ErrorSemantico(f"Operador relacional desconocido: '{op}'", linea=ctx.start.line, columna=ctx.start.column)
        return self.visit(ctx.expresionAritmetica(0))

    # -------------------------------------------------------------------------
    # Expresiones Aritméticas, Términos y Factores
    # -------------------------------------------------------------------------

    def visitExpresionAritmetica(self, ctx: LenguajeMomoXDParser.ExpresionAritmeticaContext):
        resultado = self.visit(ctx.termino(0))
        num_terminos = len(ctx.termino())

        for i in range(1, num_terminos):
            hijo_op = ctx.getChild(2 * i - 1).getText()
            siguiente = self.visit(ctx.termino(i))
            if hijo_op == "+":
                if isinstance(resultado, str) or isinstance(siguiente, str):
                    resultado = str(resultado) + str(siguiente)
                else:
                    resultado = resultado + siguiente
            elif hijo_op == "-":
                resultado = resultado - siguiente
        return resultado

    def visitTermino(self, ctx: LenguajeMomoXDParser.TerminoContext):
        resultado = self.visit(ctx.factor(0))
        num_factores = len(ctx.factor())

        for i in range(1, num_factores):
            hijo_op = ctx.getChild(2 * i - 1).getText()
            siguiente = self.visit(ctx.factor(i))
            if hijo_op == "*":
                resultado = resultado * siguiente
            elif hijo_op == "/":
                resultado = resultado / siguiente
            elif hijo_op == "%":
                resultado = resultado % siguiente
            elif hijo_op == "^":
                resultado = resultado ** siguiente
        return resultado

    def visitFactor(self, ctx: LenguajeMomoXDParser.FactorContext):
        if ctx.PAREN_IZQ():
            return self.visit(ctx.expresionAritmetica())
        elif ctx.llamadaFuncion():
            return self.visit(ctx.llamadaFuncion())
        elif ctx.accesoIndexado():
            return self.visit(ctx.accesoIndexado())
        elif ctx.literalLista():
            return self.visit(ctx.literalLista())
        elif ctx.literalMapa():
            return self.visit(ctx.literalMapa())
        elif ctx.NUMERO():
            texto = ctx.NUMERO().getText()
            return float(texto) if "." in texto else int(texto)
        elif ctx.CADENA():
            return ctx.CADENA().getText().strip('"\'')
        elif ctx.ID():
            nombre_id = ctx.ID().getText()
            if self.tabla_actual is not None and isinstance(self.tabla_actual, TablaMomo):
                if nombre_id in self.tabla_actual.columnas:
                    return self.tabla_actual[nombre_id].vector
            if self.ts.existe(nombre_id):
                return self.ts.obtener(nombre_id, linea=ctx.start.line, columna=ctx.start.column)
            func_u = self.ts.obtener_funcion(nombre_id)
            if func_u is not None:
                return func_u
            return nombre_id
        elif ctx.funcionAgg():
            nombre_id = ctx.funcionAgg().getText()
            if self.tabla_actual is not None and isinstance(self.tabla_actual, TablaMomo):
                if nombre_id in self.tabla_actual.columnas:
                    return self.tabla_actual[nombre_id].vector
            return self.ts.obtener(nombre_id, linea=ctx.start.line, columna=ctx.start.column)
        return None

    def visitAccesoIndexado(self, ctx: LenguajeMomoXDParser.AccesoIndexadoContext):
        nombre_var = ctx.ID().getText()
        coleccion = self.ts.obtener(nombre_var, linea=ctx.start.line, columna=ctx.start.column)
        indice = self.visit(ctx.expresionAritmetica())

        if isinstance(coleccion, (ListaMomera, list, VectorMomo, SerieMomo)):
            try:
                return coleccion[int(indice)]
            except Exception as e:
                raise ErrorSemantico(str(e), linea=ctx.start.line, columna=ctx.start.column)
        elif isinstance(coleccion, MatrizMomera):
            try:
                return coleccion[int(indice)]
            except Exception as e:
                raise ErrorSemantico(str(e), linea=ctx.start.line, columna=ctx.start.column)
        elif isinstance(coleccion, (MapaMomero, dict)):
            try:
                return coleccion[indice]
            except Exception as e:
                raise ErrorSemantico(str(e), linea=ctx.start.line, columna=ctx.start.column)
        elif isinstance(coleccion, TablaMomo):
            if str(indice) in coleccion.columnas:
                return coleccion[str(indice)]
            raise ErrorSemantico(f"Columna '{indice}' no existe en la tabla.", linea=ctx.start.line, columna=ctx.start.column)
        elif isinstance(coleccion, str):
            try:
                return coleccion[int(indice)]
            except IndexError:
                raise ErrorSemantico(f"Índice {indice} fuera de rango en la cadena.", linea=ctx.start.line, columna=ctx.start.column)
        raise ErrorSemantico(f"El objeto '{nombre_var}' de tipo '{type(coleccion).__name__}' no es indexable.", linea=ctx.start.line, columna=ctx.start.column)

    def visitLiteralLista(self, ctx: LenguajeMomoXDParser.LiteralListaContext):
        elementos = [self.visit(exp) for exp in ctx.expresionAritmetica()]
        return ListaMomera(elementos)

    def visitLiteralMapa(self, ctx: LenguajeMomoXDParser.LiteralMapaContext):
        mapa = MapaMomero()
        for p in ctx.parClaveValor():
            clave, val = self.visit(p)
            mapa[clave] = val
        return mapa

    def visitParClaveValor(self, ctx: LenguajeMomoXDParser.ParClaveValorContext):
        if ctx.CADENA():
            clave = ctx.CADENA().getText().strip('"\'')
        else:
            clave = ctx.ID().getText()
        valor = self.visit(ctx.expresionAritmetica())
        return clave, valor

    def _normalizar_datos_para_ml(self, datos):
        """Convierte estructuras nativas del DSL a listas estándar para ML."""
        if isinstance(datos, VectorMomo):
            return list(datos.datos)
        elif isinstance(datos, ListaMomera):
            return [self._normalizar_datos_para_ml(x) for x in datos]
        elif isinstance(datos, MatrizMomera):
            return datos.a_lista()
        elif isinstance(datos, (list, tuple)):
            return [self._normalizar_datos_para_ml(x) if isinstance(x, (list, tuple, ListaMomera, VectorMomo, MatrizMomera)) else x for x in datos]
        return datos

    def _invocar_callable(self, func_ref, args, linea=None, columna=None):
        """Invoca una función de usuario (SimboloFuncion), función nativa o callable de Python."""
        if isinstance(func_ref, SimboloFuncion):
            if len(args) != len(func_ref.parametros):
                raise ErrorSemantico(
                    f"La función '{func_ref.nombre}' espera {len(func_ref.parametros)} argumento(s) pero recibió {len(args)}.",
                    linea=linea,
                    columna=columna,
                    tipo_error="ARIDAD_INCORRECTA"
                )
            ts_anterior = self.ts
            self.ts = func_ref.ambito_definicion.crear_hijo()
            for param, arg in zip(func_ref.parametros, args):
                self.ts.definir(param, arg)
            try:
                self.visit(func_ref.cuerpo_ctx)
                return None
            except RetornoMomoException as ret:
                return ret.valor
            finally:
                self.ts = ts_anterior
        elif callable(func_ref):
            return func_ref(*args)
        elif isinstance(func_ref, str):
            func_u = self.ts.obtener_funcion(func_ref)
            if func_u is not None:
                return self._invocar_callable(func_u, args, linea=linea, columna=columna)
            nombre_b = func_ref.lower().strip()
            if nombre_b in ("duplicar", "doble"):
                return args[0] * 2
            elif nombre_b in ("cuadrado",):
                return args[0] ** 2
            elif nombre_b in ("es_par",):
                return (args[0] % 2) == 0
            elif nombre_b in ("es_impar",):
                return (args[0] % 2) != 0
            elif nombre_b in ("es_positivo",):
                return args[0] > 0
            elif nombre_b in ("sumar", "sumar_papus"):
                return args[0] + args[1]
            elif nombre_b in ("multiplicar", "multiplicacion"):
                return args[0] * args[1]
            else:
                raise ErrorSemantico(f"No se pudo resolver la función '{func_ref}' para ejecución.", linea=linea, columna=columna)
        else:
            raise ErrorSemantico(f"El objeto '{type(func_ref).__name__}' no es una función ejecutable.", linea=linea, columna=columna)

    def visitLlamadaFuncion(self, ctx: LenguajeMomoXDParser.LlamadaFuncionContext):
        func_nombre = ctx.funcionNombre().getText()
        argumentos = self.visit(ctx.listaArgumentos()) if ctx.listaArgumentos() else []

        # 1. Función definida por el usuario
        func_usuario = self.ts.obtener_funcion(func_nombre, linea=ctx.start.line, columna=ctx.start.column)
        if func_usuario is not None:
            if len(argumentos) != len(func_usuario.parametros):
                raise ErrorSemantico(
                    f"La función '{func_nombre}' espera {len(func_usuario.parametros)} argumento(s) pero recibió {len(argumentos)}.",
                    linea=ctx.start.line,
                    columna=ctx.start.column,
                    tipo_error="ARIDAD_INCORRECTA"
                )

            ts_anterior = self.ts
            self.ts = func_usuario.ambito_definicion.crear_hijo()
            for param, arg in zip(func_usuario.parametros, argumentos):
                self.ts.definir(param, arg)

            try:
                self.visit(func_usuario.cuerpo_ctx)
                return None
            except RetornoMomoException as ret:
                return ret.valor
            finally:
                self.ts = ts_anterior

        # 2. Funciones integradas (built-ins)
        func_nombre_lower = func_nombre.lower().strip()

        if func_nombre_lower in ("sumar_papus", "suma", "sumar"):
            if len(argumentos) == 1:
                return argumentos[0].suma() if isinstance(argumentos[0], VectorMomo) else argumentos[0]
            elif len(argumentos) == 2:
                return sumar_papus(argumentos[0], argumentos[1])
            raise ErrorSemantico(f"La función '{func_nombre}' recibe 1 o 2 argumentos, no {len(argumentos)}.", linea=ctx.start.line, columna=ctx.start.column)

        elif func_nombre_lower in ("multiplicacion", "multiplicar"):
            if len(argumentos) == 2:
                return multiplicacion(argumentos[0], argumentos[1])
            raise ErrorSemantico(f"La función 'multiplicacion' recibe 2 argumentos, no {len(argumentos)}.", linea=ctx.start.line, columna=ctx.start.column)

        elif func_nombre_lower in ("resta", "restar"):
            if len(argumentos) == 2:
                return resta(argumentos[0], argumentos[1])
            raise ErrorSemantico(f"La función 'resta' recibe 2 argumentos, no {len(argumentos)}.", linea=ctx.start.line, columna=ctx.start.column)

        elif func_nombre_lower in ("division", "dividir"):
            if len(argumentos) == 2:
                return division(argumentos[0], argumentos[1])
            raise ErrorSemantico(f"La función 'division' recibe 2 argumentos, no {len(argumentos)}.", linea=ctx.start.line, columna=ctx.start.column)

        elif func_nombre_lower in ("promedio", "media"):
            if len(argumentos) == 1 and isinstance(argumentos[0], VectorMomo):
                return argumentos[0].promedio()
            raise ErrorSemantico(f"'promedio' requiere 1 columna o vector de datos.", linea=ctx.start.line, columna=ctx.start.column)

        elif func_nombre_lower in ("el_mas_pro", "maximo"):
            if len(argumentos) == 1 and isinstance(argumentos[0], VectorMomo):
                return argumentos[0].el_mas_pro()
            raise ErrorSemantico(f"'el_mas_pro' requiere 1 columna o vector de datos.", linea=ctx.start.line, columna=ctx.start.column)

        elif func_nombre_lower in ("el_mas_manco", "minimo"):
            if len(argumentos) == 1 and isinstance(argumentos[0], VectorMomo):
                return argumentos[0].el_mas_manco()
            raise ErrorSemantico(f"'el_mas_manco' requiere 1 columna o vector de datos.", linea=ctx.start.line, columna=ctx.start.column)

        elif func_nombre_lower in ("desviacion_pro", "desviacion"):
            if len(argumentos) == 1 and isinstance(argumentos[0], VectorMomo):
                return argumentos[0].desviacion_pro()
            raise ErrorSemantico(f"'desviacion_pro' requiere 1 columna o vector de datos.", linea=ctx.start.line, columna=ctx.start.column)

        elif func_nombre_lower in ("contar_papus", "conteo"):
            if len(argumentos) == 1 and isinstance(argumentos[0], VectorMomo):
                return argumentos[0].contar_papus()
            elif len(argumentos) == 0:
                return 0
            raise ErrorSemantico(f"'contar_papus' recibe 0 o 1 argumento.", linea=ctx.start.line, columna=ctx.start.column)

        elif func_nombre_lower in ("momo_ramdon",):
            for i, arg in enumerate(argumentos, 1):
                if not isinstance(arg, (int, float)) or isinstance(arg, bool):
                    raise ErrorSemantico(
                        f"El argumento #{i} de 'Momo_Ramdon' debe ser numérico, no '{type(arg).__name__}'.",
                        linea=ctx.start.line,
                        columna=ctx.start.column
                    )
            if len(argumentos) == 0:
                return momo_random()
            elif len(argumentos) == 1:
                return momo_random(argumentos[0])
            elif len(argumentos) == 2:
                return momo_random(argumentos[0], argumentos[1])
            raise ErrorSemantico(
                f"La función 'Momo_Ramdon' recibe entre 0 y 2 argumentos, no {len(argumentos)}.",
                linea=ctx.start.line,
                columna=ctx.start.column
            )

        # ---------------------------------------------------------------------
        # Estructuras de datos momeras
        # ---------------------------------------------------------------------
        elif func_nombre_lower in ("crear_pila", "pila_nueva"):
            return PilaMomera(argumentos[0] if argumentos else None)

        elif func_nombre_lower in ("apilar_papu", "apilar"):
            if len(argumentos) == 2 and isinstance(argumentos[0], PilaMomera):
                return argumentos[0].apilar(argumentos[1])
            raise ErrorSemantico("'apilar_papu' requiere 2 argumentos (PilaMomera, elemento).", linea=ctx.start.line, columna=ctx.start.column)

        elif func_nombre_lower in ("desapilar_papu", "desapilar"):
            if len(argumentos) == 1 and isinstance(argumentos[0], PilaMomera):
                try:
                    return argumentos[0].desapilar()
                except IndexError as e:
                    raise ErrorSemantico(str(e), linea=ctx.start.line, columna=ctx.start.column)
            raise ErrorSemantico("'desapilar_papu' requiere 1 argumento (PilaMomera).", linea=ctx.start.line, columna=ctx.start.column)

        elif func_nombre_lower in ("tope_papu", "tope"):
            if len(argumentos) == 1 and isinstance(argumentos[0], PilaMomera):
                try:
                    return argumentos[0].tope()
                except IndexError as e:
                    raise ErrorSemantico(str(e), linea=ctx.start.line, columna=ctx.start.column)
            raise ErrorSemantico("'tope_papu' requiere 1 argumento (PilaMomera).", linea=ctx.start.line, columna=ctx.start.column)

        elif func_nombre_lower in ("pila_vacia",):
            if len(argumentos) == 1 and isinstance(argumentos[0], PilaMomera):
                return argumentos[0].esta_vacia()
            raise ErrorSemantico("'pila_vacia' requiere 1 argumento (PilaMomera).", linea=ctx.start.line, columna=ctx.start.column)

        elif func_nombre_lower in ("crear_cola", "cola_nueva"):
            return ColaMomera(argumentos[0] if argumentos else None)

        elif func_nombre_lower in ("encolar_papu", "encolar"):
            if len(argumentos) == 2 and isinstance(argumentos[0], ColaMomera):
                return argumentos[0].encolar(argumentos[1])
            raise ErrorSemantico("'encolar_papu' requiere 2 argumentos (ColaMomera, elemento).", linea=ctx.start.line, columna=ctx.start.column)

        elif func_nombre_lower in ("desencolar_papu", "desencolar"):
            if len(argumentos) == 1 and isinstance(argumentos[0], ColaMomera):
                try:
                    return argumentos[0].desencolar()
                except IndexError as e:
                    raise ErrorSemantico(str(e), linea=ctx.start.line, columna=ctx.start.column)
            raise ErrorSemantico("'desencolar_papu' requiere 1 argumento (ColaMomera).", linea=ctx.start.line, columna=ctx.start.column)

        elif func_nombre_lower in ("frente_papu", "frente"):
            if len(argumentos) == 1 and isinstance(argumentos[0], ColaMomera):
                try:
                    return argumentos[0].frente()
                except IndexError as e:
                    raise ErrorSemantico(str(e), linea=ctx.start.line, columna=ctx.start.column)
            raise ErrorSemantico("'frente_papu' requiere 1 argumento (ColaMomera).", linea=ctx.start.line, columna=ctx.start.column)

        elif func_nombre_lower in ("cola_vacia",):
            if len(argumentos) == 1 and isinstance(argumentos[0], ColaMomera):
                return argumentos[0].esta_vacia()
            raise ErrorSemantico("'cola_vacia' requiere 1 argumento (ColaMomera).", linea=ctx.start.line, columna=ctx.start.column)

        elif func_nombre_lower in ("crear_lista", "lista_nueva"):
            return ListaMomera(argumentos[0] if argumentos else None)

        elif func_nombre_lower in ("agregar_papu", "agregar"):
            if len(argumentos) == 2 and isinstance(argumentos[0], (ListaMomera, list)):
                return argumentos[0].agregar(argumentos[1]) if isinstance(argumentos[0], ListaMomera) else argumentos[0].append(argumentos[1])
            raise ErrorSemantico("'agregar_papu' requiere 2 argumentos (ListaMomera, elemento).", linea=ctx.start.line, columna=ctx.start.column)

        elif func_nombre_lower in ("obtener_papu",):
            if len(argumentos) == 2 and isinstance(argumentos[0], (ListaMomera, list)):
                try:
                    return argumentos[0][int(argumentos[1])]
                except IndexError as e:
                    raise ErrorSemantico(str(e), linea=ctx.start.line, columna=ctx.start.column)
            raise ErrorSemantico("'obtener_papu' requiere 2 argumentos (ListaMomera, indice).", linea=ctx.start.line, columna=ctx.start.column)

        elif func_nombre_lower in ("longitud_papu", "tamano_papu", "longitud", "tamano"):
            if len(argumentos) == 1:
                obj = argumentos[0]
                if hasattr(obj, '__len__'):
                    return len(obj)
                elif hasattr(obj, 'tamano'):
                    return obj.tamano()
            raise ErrorSemantico("'longitud_papu' requiere 1 colección.", linea=ctx.start.line, columna=ctx.start.column)

        elif func_nombre_lower in ("crear_mapa", "mapa_nuevo"):
            return MapaMomero()

        elif func_nombre_lower in ("obtener_clave",):
            if len(argumentos) >= 2 and isinstance(argumentos[0], (MapaMomero, dict)):
                defecto = argumentos[2] if len(argumentos) > 2 else None
                try:
                    return argumentos[0].obtener(argumentos[1], defecto) if isinstance(argumentos[0], MapaMomero) else argumentos[0].get(argumentos[1], defecto)
                except KeyError as e:
                    raise ErrorSemantico(str(e), linea=ctx.start.line, columna=ctx.start.column)
            raise ErrorSemantico("'obtener_clave' requiere (MapaMomero, clave).", linea=ctx.start.line, columna=ctx.start.column)

        elif func_nombre_lower in ("columnas_papu", "columnas_tabla", "columnas"):
            if len(argumentos) == 1 and isinstance(argumentos[0], TablaMomo):
                return ListaMomera(argumentos[0].columnas)
            raise ErrorSemantico("'columnas_papu' requiere 1 TablaMomo.", linea=ctx.start.line, columna=ctx.start.column)

        elif func_nombre_lower in ("datos_matriz", "matriz_a_lista"):
            if len(argumentos) == 1 and isinstance(argumentos[0], MatrizMomera):
                return ListaMomera(argumentos[0].datos)
            raise ErrorSemantico("'datos_matriz' requiere 1 MatrizMomera.", linea=ctx.start.line, columna=ctx.start.column)

        # --- Paradigma Funcional ---
        elif func_nombre_lower in ("mapear_momo", "mapear"):
            if len(argumentos) == 2:
                col = argumentos[0]
                func = argumentos[1]
                elems = col.datos if isinstance(col, (ListaMomera, VectorMomo, SerieMomo)) else list(col)
                res = [self._invocar_callable(func, [item], linea=ctx.start.line, columna=ctx.start.column) for item in elems]
                return ListaMomera(res)
            raise ErrorSemantico("'mapear_momo' requiere 2 argumentos: (coleccion, funcion).", linea=ctx.start.line, columna=ctx.start.column)

        elif func_nombre_lower in ("filtrar_momo", "filtrar"):
            if len(argumentos) == 2:
                col = argumentos[0]
                func = argumentos[1]
                elems = col.datos if isinstance(col, (ListaMomera, VectorMomo, SerieMomo)) else list(col)
                res = [item for item in elems if bool(self._invocar_callable(func, [item], linea=ctx.start.line, columna=ctx.start.column))]
                return ListaMomera(res)
            raise ErrorSemantico("'filtrar_momo' requiere 2 argumentos: (coleccion, funcion_condicion).", linea=ctx.start.line, columna=ctx.start.column)

        elif func_nombre_lower in ("reducir_momo", "reducir"):
            if len(argumentos) == 3:
                col = argumentos[0]
                func = argumentos[1]
                acum = argumentos[2]
                elems = col.datos if isinstance(col, (ListaMomera, VectorMomo, SerieMomo)) else list(col)
                for item in elems:
                    acum = self._invocar_callable(func, [acum, item], linea=ctx.start.line, columna=ctx.start.column)
                return acum
            raise ErrorSemantico("'reducir_momo' requiere 3 argumentos: (coleccion, funcion_acumuladora, valor_inicial).", linea=ctx.start.line, columna=ctx.start.column)

        # --- Soporte de Datos No-CSV ---
        elif func_nombre_lower in ("cargar_momo_json", "cargar_json"):
            if len(argumentos) == 1:
                return TablaMomo.desde_json(str(argumentos[0]))
            raise ErrorSemantico("'cargar_momo_json' requiere 1 argumento: (ruta_archivo).", linea=ctx.start.line, columna=ctx.start.column)

        elif func_nombre_lower in ("cargar_momo_txt", "cargar_txt"):
            if len(argumentos) >= 1:
                sep = str(argumentos[1]) if len(argumentos) > 1 else None
                return TablaMomo.desde_txt(str(argumentos[0]), separador=sep)
            raise ErrorSemantico("'cargar_momo_txt' requiere (ruta_archivo, [separador]).", linea=ctx.start.line, columna=ctx.start.column)

        elif func_nombre_lower in ("cargar_momo_xlsx", "cargar_xlsx", "cargar_excel"):
            if len(argumentos) >= 1:
                hoja = str(argumentos[1]) if len(argumentos) > 1 else None
                try:
                    return TablaMomo.desde_xlsx(str(argumentos[0]), hoja=hoja)
                except FileNotFoundError as e:
                    raise ErrorSemantico(str(e), linea=ctx.start.line, columna=ctx.start.column, tipo_error="ARCHIVO_NO_ENCONTRADO")
            raise ErrorSemantico("'cargar_momo_xlsx' requiere (ruta_archivo, [hoja]).", linea=ctx.start.line, columna=ctx.start.column)

        elif func_nombre_lower in ("crear_tabla_momo", "tabla_nueva"):
            if len(argumentos) == 1 and isinstance(argumentos[0], (dict, MapaMomero)):
                return TablaMomo.crear_en_memoria(argumentos[0], [])
            elif len(argumentos) >= 2:
                cols = self._normalizar_datos_para_ml(argumentos[0])
                filas = self._normalizar_datos_para_ml(argumentos[1])
                return TablaMomo.crear_en_memoria(cols, filas)
            raise ErrorSemantico("'crear_tabla_momo' requiere (columnas, filas) o un mapa.", linea=ctx.start.line, columna=ctx.start.column)

        elif func_nombre_lower in ("describir_tabla", "resumen_eda", "describir_momo"):
            if len(argumentos) == 1 and isinstance(argumentos[0], TablaMomo):
                return argumentos[0].describir()
            raise ErrorSemantico("'describir_tabla' requiere 1 TablaMomo.", linea=ctx.start.line, columna=ctx.start.column)

        elif func_nombre_lower in ("ver_filas", "mostrar_tabla"):
            if len(argumentos) >= 1 and isinstance(argumentos[0], TablaMomo):
                n = int(argumentos[1]) if len(argumentos) > 1 else 10
                return argumentos[0].ver_primeras_filas(n)
            raise ErrorSemantico("'ver_filas' requiere (tabla, [num_filas]).", linea=ctx.start.line, columna=ctx.start.column)

        elif func_nombre_lower in ("tratar_nulos", "limpiar_nulos"):
            if len(argumentos) >= 1 and isinstance(argumentos[0], TablaMomo):
                col = str(argumentos[1]) if len(argumentos) > 1 and argumentos[1] not in (None, "") else None
                val_relleno = argumentos[2] if len(argumentos) > 2 else 0
                eliminar = bool(argumentos[3]) if len(argumentos) > 3 else False
                return argumentos[0].tratar_datos_faltantes(columna=col, valor_relleno=val_relleno, eliminar=eliminar)
            raise ErrorSemantico("'tratar_nulos' requiere (tabla, [columna, valor_relleno, eliminar]).", linea=ctx.start.line, columna=ctx.start.column)

        elif func_nombre_lower in ("exportar_momo_json", "guardar_json"):
            if len(argumentos) == 2 and isinstance(argumentos[0], TablaMomo):
                argumentos[0].subir_al_grupo(str(argumentos[1]))
                return True
            raise ErrorSemantico("'exportar_momo_json' requiere (tabla, ruta_archivo).", linea=ctx.start.line, columna=ctx.start.column)

        elif func_nombre_lower in ("sigmoide", "funcion_sigmoide"):
            if len(argumentos) == 1:
                val = argumentos[0]
                if isinstance(val, (ListaMomera, VectorMomo, SerieMomo)):
                    return ListaMomera([_sigmoide_fn(float(x)) for x in val])
                return _sigmoide_fn(float(val))
            raise ErrorSemantico("'sigmoide' requiere 1 argumento numérico o colección.", linea=ctx.start.line, columna=ctx.start.column)

        elif func_nombre_lower in ("exp_momo", "exponencial"):
            if len(argumentos) == 1:
                return math.exp(float(argumentos[0]))
            raise ErrorSemantico("'exp_momo' requiere 1 argumento numérico.", linea=ctx.start.line, columna=ctx.start.column)

        elif func_nombre_lower in ("es_numero",):
            if len(argumentos) == 1:
                v = argumentos[0]
                return 1 if (isinstance(v, (int, float)) and not isinstance(v, bool)) else 0
            raise ErrorSemantico("'es_numero' requiere 1 argumento.", linea=ctx.start.line, columna=ctx.start.column)

        elif func_nombre_lower in ("es_entero",):
            if len(argumentos) == 1:
                v = argumentos[0]
                if isinstance(v, bool) or not isinstance(v, (int, float)):
                    return 0
                return 1 if (isinstance(v, int) or float(v).is_integer()) else 0
            raise ErrorSemantico("'es_entero' requiere 1 argumento.", linea=ctx.start.line, columna=ctx.start.column)

        # --- Álgebra Matricial ---
        elif func_nombre_lower in ("crear_matriz_momera", "crear_matriz", "matriz_momera"):
            if len(argumentos) == 1:
                datos = self._normalizar_datos_para_ml(argumentos[0])
                return MatrizMomera(datos)
            elif len(argumentos) == 2:
                return MatrizMomera(filas=argumentos[0], columnas=argumentos[1])
            raise ErrorSemantico("'crear_matriz_momera' requiere una lista bidimensional o (filas, columnas).", linea=ctx.start.line, columna=ctx.start.column)

        elif func_nombre_lower in ("matriz_ceros",):
            if len(argumentos) == 2:
                return MatrizMomera.ceros(int(argumentos[0]), int(argumentos[1]))
            raise ErrorSemantico("'matriz_ceros' requiere (filas, columnas).", linea=ctx.start.line, columna=ctx.start.column)

        elif func_nombre_lower in ("matriz_unos",):
            if len(argumentos) == 2:
                return MatrizMomera.unos(int(argumentos[0]), int(argumentos[1]))
            raise ErrorSemantico("'matriz_unos' requiere (filas, columnas).", linea=ctx.start.line, columna=ctx.start.column)

        elif func_nombre_lower in ("matriz_identidad",):
            if len(argumentos) == 1:
                return MatrizMomera.identidad(int(argumentos[0]))
            raise ErrorSemantico("'matriz_identidad' requiere (dimension_n).", linea=ctx.start.line, columna=ctx.start.column)

        elif func_nombre_lower in ("matriz_aleatoria",):
            if len(argumentos) == 2:
                return MatrizMomera.aleatoria(int(argumentos[0]), int(argumentos[1]))
            elif len(argumentos) == 4:
                return MatrizMomera.aleatoria(int(argumentos[0]), int(argumentos[1]), float(argumentos[2]), float(argumentos[3]))
            raise ErrorSemantico("'matriz_aleatoria' requiere (filas, columnas, [min, max]).", linea=ctx.start.line, columna=ctx.start.column)

        elif func_nombre_lower in ("multiplicar_matrices_pro", "multiplicar_matrices", "producto_matricial"):
            if len(argumentos) == 2:
                m1 = argumentos[0] if isinstance(argumentos[0], MatrizMomera) else MatrizMomera(self._normalizar_datos_para_ml(argumentos[0]))
                m2 = argumentos[1] if isinstance(argumentos[1], MatrizMomera) else MatrizMomera(self._normalizar_datos_para_ml(argumentos[1]))
                return m1.producto_punto(m2)
            raise ErrorSemantico("'multiplicar_matrices_pro' requiere (matriz_a, matriz_b).", linea=ctx.start.line, columna=ctx.start.column)

        elif func_nombre_lower in ("transponer_matriz", "transpuesta"):
            if len(argumentos) == 1:
                m = argumentos[0] if isinstance(argumentos[0], MatrizMomera) else MatrizMomera(self._normalizar_datos_para_ml(argumentos[0]))
                return m.transponer()
            raise ErrorSemantico("'transponer_matriz' requiere 1 matriz.", linea=ctx.start.line, columna=ctx.start.column)

        elif func_nombre_lower in ("determinante_matriz", "determinante"):
            if len(argumentos) == 1:
                m = argumentos[0] if isinstance(argumentos[0], MatrizMomera) else MatrizMomera(self._normalizar_datos_para_ml(argumentos[0]))
                return m.determinante()
            raise ErrorSemantico("'determinante_matriz' requiere 1 matriz cuadrada.", linea=ctx.start.line, columna=ctx.start.column)

        elif func_nombre_lower in ("inversa_matriz", "inversa"):
            if len(argumentos) == 1:
                m = argumentos[0] if isinstance(argumentos[0], MatrizMomera) else MatrizMomera(self._normalizar_datos_para_ml(argumentos[0]))
                return m.inversa()
            raise ErrorSemantico("'inversa_matriz' requiere 1 matriz cuadrada.", linea=ctx.start.line, columna=ctx.start.column)

        elif func_nombre_lower in ("gauss_jordan_matriz", "gauss_jordan", "escalonar_matriz"):
            if len(argumentos) == 1:
                m = argumentos[0] if isinstance(argumentos[0], MatrizMomera) else MatrizMomera(self._normalizar_datos_para_ml(argumentos[0]))
                return m.gauss_jordan()
            raise ErrorSemantico("'gauss_jordan_matriz' requiere 1 matriz.", linea=ctx.start.line, columna=ctx.start.column)

        elif func_nombre_lower in ("resolver_sistema_lineal", "resolver_sistema", "resolver_gauss_jordan"):
            if len(argumentos) == 2:
                m = argumentos[0] if isinstance(argumentos[0], MatrizMomera) else MatrizMomera(self._normalizar_datos_para_ml(argumentos[0]))
                b = self._normalizar_datos_para_ml(argumentos[1])
                return ListaMomera(m.resolver_sistema(b))
            raise ErrorSemantico("'resolver_sistema_lineal' requiere (matriz_A, vector_b).", linea=ctx.start.line, columna=ctx.start.column)

        # --- Machine Learning: Regresión Lineal ---
        elif func_nombre_lower in ("entrenar_regresion_momera", "regresion_lineal", "entrenar_regresion_gradiente"):
            if len(argumentos) >= 2:
                X = self._normalizar_datos_para_ml(argumentos[0])
                y = self._normalizar_datos_para_ml(argumentos[1])
                modelo = RegresionLinealMomera()
                if len(argumentos) >= 4:
                    modelo.entrenar(X, y, epocas=int(argumentos[2]), tasa_aprendizaje=float(argumentos[3]))
                elif func_nombre_lower == "entrenar_regresion_gradiente":
                    ep = int(argumentos[2]) if len(argumentos) > 2 else 500
                    modelo.entrenar(X, y, epocas=ep, tasa_aprendizaje=0.02)
                else:
                    modelo.entrenar(X, y)
                return modelo
            raise ErrorSemantico("'entrenar_regresion_momera' requiere (X, y, [epocas, tasa]).", linea=ctx.start.line, columna=ctx.start.column)

        elif func_nombre_lower in ("obtener_costo_regresion", "costo_regresion"):
            if len(argumentos) == 1 and isinstance(argumentos[0], RegresionLinealMomera):
                return ListaMomera(argumentos[0].historial_costo)
            raise ErrorSemantico("'obtener_costo_regresion' requiere (modelo_regresion).", linea=ctx.start.line, columna=ctx.start.column)

        elif func_nombre_lower in ("graficar_perdida", "graficar_curva_perdida", "graficar_costo"):
            if len(argumentos) >= 1:
                ruta = str(argumentos[1]) if len(argumentos) > 1 else "salidas/curva_perdida.png"
                archivo = graficar_curva_perdida(argumentos[0], ruta_salida=ruta)
                self.graficas_generadas.append(archivo)
                return archivo
            raise ErrorSemantico("'graficar_perdida' requiere (modelo_o_historial, [ruta_salida]).", linea=ctx.start.line, columna=ctx.start.column)

        elif func_nombre_lower in ("obtener_costo_neurona", "costo_neurona"):
            if len(argumentos) == 1 and isinstance(argumentos[0], PerceptronMomero):
                return ListaMomera(argumentos[0].historial_costo)
            raise ErrorSemantico("'obtener_costo_neurona' requiere (neurona).", linea=ctx.start.line, columna=ctx.start.column)

        elif func_nombre_lower in ("predecir_regresion_momera", "predecir_regresion"):
            if len(argumentos) == 2 and isinstance(argumentos[0], RegresionLinealMomera):
                x_val = self._normalizar_datos_para_ml(argumentos[1])
                return argumentos[0].predecir(x_val)
            raise ErrorSemantico("'predecir_regresion_momera' requiere (modelo, x).", linea=ctx.start.line, columna=ctx.start.column)

        elif func_nombre_lower in ("coeficientes_regresion",):
            if len(argumentos) == 1 and isinstance(argumentos[0], RegresionLinealMomera):
                return MapaMomero(argumentos[0].coeficientes())
            raise ErrorSemantico("'coeficientes_regresion' requiere (modelo).", linea=ctx.start.line, columna=ctx.start.column)

        # --- Machine Learning: Perceptrón Simple ---
        elif func_nombre_lower in ("crear_neurona_momera", "crear_neurona"):
            if len(argumentos) == 1:
                return PerceptronMomero(int(argumentos[0]))
            elif len(argumentos) >= 2:
                return PerceptronMomero(int(argumentos[0]), str(argumentos[1]))
            raise ErrorSemantico("'crear_neurona_momera' requiere (num_entradas, [activacion]).", linea=ctx.start.line, columna=ctx.start.column)

        elif func_nombre_lower in ("entrenar_neurona_momera", "entrenar_neurona"):
            if len(argumentos) >= 3 and isinstance(argumentos[0], PerceptronMomero):
                X = self._normalizar_datos_para_ml(argumentos[1])
                y = self._normalizar_datos_para_ml(argumentos[2])
                epocas = int(argumentos[3]) if len(argumentos) > 3 else 100
                tasa = float(argumentos[4]) if len(argumentos) > 4 else 0.1
                argumentos[0].entrenar(X, y, epocas=epocas, tasa_aprendizaje=tasa)
                return argumentos[0]
            raise ErrorSemantico("'entrenar_neurona_momera' requiere (neurona, X, y, [epocas, tasa]).", linea=ctx.start.line, columna=ctx.start.column)

        elif func_nombre_lower in ("predecir_neurona",):
            if len(argumentos) == 2 and isinstance(argumentos[0], PerceptronMomero):
                x_val = self._normalizar_datos_para_ml(argumentos[1])
                return argumentos[0].predecir(x_val)
            raise ErrorSemantico("'predecir_neurona' requiere (neurona, entrada).", linea=ctx.start.line, columna=ctx.start.column)

        # --- Machine Learning: Red Neuronal Multicapa (Cerebro Momero) ---
        elif func_nombre_lower in ("crear_cerebro_momero", "crear_red_momera", "crear_mlp"):
            if len(argumentos) == 1:
                capas = self._normalizar_datos_para_ml(argumentos[0])
                return CerebroMomero(capas)
            raise ErrorSemantico("'crear_cerebro_momero' requiere una lista de dimensiones por capa (ej. [2, 4, 1]).", linea=ctx.start.line, columna=ctx.start.column)

        elif func_nombre_lower in ("entrenar_cerebro_momero", "entrenar_red_momera"):
            if len(argumentos) >= 3 and isinstance(argumentos[0], CerebroMomero):
                X = self._normalizar_datos_para_ml(argumentos[1])
                y = self._normalizar_datos_para_ml(argumentos[2])
                epocas = int(argumentos[3]) if len(argumentos) > 3 else 300
                tasa = float(argumentos[4]) if len(argumentos) > 4 else 0.1
                argumentos[0].entrenar(X, y, epocas=epocas, tasa_aprendizaje=tasa)
                return argumentos[0]
            raise ErrorSemantico("'entrenar_cerebro_momero' requiere (cerebro, X, y, [epocas, tasa]).", linea=ctx.start.line, columna=ctx.start.column)

        elif func_nombre_lower in ("predecir_con_la_grasa", "predecir_cerebro", "predecir_red"):
            if len(argumentos) == 2 and isinstance(argumentos[0], CerebroMomero):
                x_val = self._normalizar_datos_para_ml(argumentos[1])
                return argumentos[0].predecir(x_val)
            raise ErrorSemantico("'predecir_con_la_grasa' requiere (cerebro, entrada).", linea=ctx.start.line, columna=ctx.start.column)

        elif func_nombre_lower in ("obtener_perdida_cerebro", "perdida_cerebro"):
            if len(argumentos) == 1 and isinstance(argumentos[0], CerebroMomero):
                return ListaMomera(argumentos[0].obtener_historial_perdida())
            raise ErrorSemantico("'obtener_perdida_cerebro' requiere (cerebro).", linea=ctx.start.line, columna=ctx.start.column)

        # --- Machine Learning: Árbol de Decisión ---
        elif func_nombre_lower in ("crear_arbol_momero", "crear_arbol"):
            max_prof = int(argumentos[0]) if len(argumentos) > 0 else 4
            return ArbolDecisionMomero(max_profundidad=max_prof)

        elif func_nombre_lower in ("entrenar_arbol_momero", "entrenar_arbol"):
            if len(argumentos) >= 3 and isinstance(argumentos[0], ArbolDecisionMomero):
                X = self._normalizar_datos_para_ml(argumentos[1])
                y = self._normalizar_datos_para_ml(argumentos[2])
                argumentos[0].entrenar(X, y)
                return argumentos[0]
            raise ErrorSemantico("'entrenar_arbol_momero' requiere (arbol, X, y).", linea=ctx.start.line, columna=ctx.start.column)

        elif func_nombre_lower in ("predecir_arbol_momero", "predecir_arbol"):
            if len(argumentos) == 2 and isinstance(argumentos[0], ArbolDecisionMomero):
                x_val = self._normalizar_datos_para_ml(argumentos[1])
                return argumentos[0].predecir(x_val)
            raise ErrorSemantico("'predecir_arbol_momero' requiere (arbol, entrada).", linea=ctx.start.line, columna=ctx.start.column)

        elif func_nombre_lower in ("mostrar_arbol_momero", "mostrar_arbol"):
            if len(argumentos) >= 1 and isinstance(argumentos[0], ArbolDecisionMomero):
                nombres = self._normalizar_datos_para_ml(argumentos[1]) if len(argumentos) > 1 else None
                return argumentos[0].mostrar_arbol(nombres_columnas=nombres)
            raise ErrorSemantico("'mostrar_arbol_momero' requiere (arbol, [nombres_columnas]).", linea=ctx.start.line, columna=ctx.start.column)

        # --- Machine Learning: K-Means Clustering ---
        elif func_nombre_lower in ("agrupar_kmeans_momero", "kmeans_momero", "agrupar_kmeans"):
            if len(argumentos) >= 2:
                X = self._normalizar_datos_para_ml(argumentos[0])
                k = int(argumentos[1])
                max_iter = int(argumentos[2]) if len(argumentos) > 2 else 100
                modelo = KMeansMomero(k=k, max_iter=max_iter)
                modelo.ajustar(X)
                return modelo
            raise ErrorSemantico("'agrupar_kmeans_momero' requiere (datos, k, [max_iter]).", linea=ctx.start.line, columna=ctx.start.column)

        elif func_nombre_lower in ("obtener_centroides_momeros", "centroides_kmeans"):
            if len(argumentos) == 1 and isinstance(argumentos[0], KMeansMomero):
                return ListaMomera(argumentos[0].centroides)
            raise ErrorSemantico("'obtener_centroides_momeros' requiere (modelo_kmeans).", linea=ctx.start.line, columna=ctx.start.column)

        elif func_nombre_lower in ("obtener_etiquetas_clusters", "etiquetas_kmeans"):
            if len(argumentos) == 1 and isinstance(argumentos[0], KMeansMomero):
                return ListaMomera(argumentos[0].etiquetas)
            raise ErrorSemantico("'obtener_etiquetas_clusters' requiere (modelo_kmeans).", linea=ctx.start.line, columna=ctx.start.column)

        elif func_nombre_lower in ("predecir_cluster_momero", "predecir_cluster"):
            if len(argumentos) == 2 and isinstance(argumentos[0], KMeansMomero):
                x_val = self._normalizar_datos_para_ml(argumentos[1])
                return argumentos[0].predecir(x_val)
            raise ErrorSemantico("'predecir_cluster_momero' requiere (modelo_kmeans, entrada).", linea=ctx.start.line, columna=ctx.start.column)

        # --- Medición de Rendimiento (Tiempo y Memoria) ---
        elif func_nombre_lower in ("iniciar_rendimiento", "iniciar_benchmark", "medir_inicio"):
            if not tracemalloc.is_tracing():
                tracemalloc.start()
                self._perf_tracemalloc_iniciado = True
            elif self._perf_tracemalloc_iniciado:
                tracemalloc.reset_peak()
            self._perf_inicio_t = time.perf_counter()
            return True

        elif func_nombre_lower in ("medir_rendimiento", "ver_rendimiento", "rendimiento_momo", "obtener_rendimiento"):
            tiempo_ms = round((time.perf_counter() - self._perf_inicio_t) * 1000.0, 2)
            if tracemalloc.is_tracing():
                actual_b, pico_b = tracemalloc.get_traced_memory()
                heap_actual_kb = round(actual_b / 1024.0, 2)
                heap_pico_kb = round(pico_b / 1024.0, 2)
                if self._perf_tracemalloc_iniciado:
                    tracemalloc.stop()
                    self._perf_tracemalloc_iniciado = False
            else:
                heap_actual_kb = 0.0
                heap_pico_kb = 0.0

            rss_mb = round(self._obtener_rss_mb(), 2)
            metricas = MapaMomero({
                "tiempo_ms": tiempo_ms,
                "heap_actual_kb": heap_actual_kb,
                "heap_pico_kb": heap_pico_kb,
                "rss_mb": rss_mb,
            })

            if len(argumentos) >= 1 and argumentos[0] not in (None, ""):
                etiqueta = str(argumentos[0])
                print(
                    f"[Rendimiento - {etiqueta}] "
                    f"Tiempo: {tiempo_ms:.2f} ms | "
                    f"Heap pico: {heap_pico_kb:.2f} KB | "
                    f"RSS: {rss_mb:.2f} MB"
                )
            return metricas

        raise ErrorSemantico(f"Función desconocida o no definida: '{func_nombre}'", linea=ctx.start.line, columna=ctx.start.column)

    def visitListaArgumentos(self, ctx: LenguajeMomoXDParser.ListaArgumentosContext):
        return [self.visit(exp) for exp in ctx.expresionAritmetica()]

    def visitListaIDs(self, ctx: LenguajeMomoXDParser.ListaIDsContext):
        return [id_node.getText() for id_node in ctx.idOAgg()]
