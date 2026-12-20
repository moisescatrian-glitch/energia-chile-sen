"""
analisis.py
-----------
Funciones de análisis con pandas sobre la generación eléctrica del SEN.
Cada función recibe el DataFrame limpio (ver datos_api.py) y devuelve una tabla
lista para graficar o mostrar en la aplicación.

Autor: Moisés Catrián Arellano - Taller de Programación II (USS)
"""

import pandas as pd

# Agrupación de las tecnologías en familias para simplificar los gráficos
FAMILIAS = {
    "Carbón": "Fósil",
    "Gas Natural": "Fósil",
    "Petróleo Diesel": "Fósil",
    "Térmica": "Fósil",
    "Cogeneración": "Fósil",
    "Hidráulica de Embalse": "Hidráulica",
    "Hidráulica de Pasada": "Hidráulica",
    "Mini Hidráulica de Pasada": "Hidráulica",
    "Solar Fotovoltaica": "Solar",
    "Concentración Solar de Potencia": "Solar",
    "Eólica": "Eólica",
    "Biomasa": "Biomasa y geotermia",
    "Geotermica": "Biomasa y geotermia",
}

# Colores fijos por tecnología: siempre el mismo color para la misma tecnología
COLORES = {
    "Carbón": "#4D4D4D",
    "Gas Natural": "#8C6D46",
    "Petróleo Diesel": "#B5651D",
    "Térmica": "#A0522D",
    "Cogeneración": "#C9A27E",
    "Hidráulica de Embalse": "#1F4E79",
    "Hidráulica de Pasada": "#2E75B6",
    "Mini Hidráulica de Pasada": "#9DC3E6",
    "Solar Fotovoltaica": "#F2B705",
    "Concentración Solar de Potencia": "#E07B00",
    "Eólica": "#3BA55C",
    "Biomasa": "#7A9A01",
    "Geotermica": "#B23A48",
    # Familias
    "Fósil": "#4D4D4D",
    "Hidráulica": "#2E75B6",
    "Solar": "#F2B705",
    "Biomasa y geotermia": "#7A9A01",
    # Clasificación
    "Convencional": "#7F7F7F",
    "ERNC": "#3BA55C",
}


def color(nombre):
    """Devuelve el color asignado; gris si la categoría no está en la tabla."""
    return COLORES.get(nombre, "#999999")


def agregar_familia(df):
    """Agrega la columna 'familia' (Fósil, Hidráulica, Solar, Eólica, ...)."""
    df = df.copy()
    df["familia"] = df["tecnologia"].map(FAMILIAS).fillna("Otra")
    return df


def meses_por_anio(df):
    """Cuántos meses distintos tiene cada año (para detectar años incompletos)."""
    return df.groupby("anio")["mes"].nunique()


def anios_completos(df):
    """Lista de años con los 12 meses informados."""
    meses = meses_por_anio(df)
    return sorted(meses[meses == 12].index.tolist())


def filtrar(df, anios=None, tecnologias=None, subsistemas=None, clasificaciones=None):
    """Aplica los filtros elegidos por el usuario en la barra lateral."""
    resultado = df
    if anios:
        resultado = resultado[resultado["anio"].between(anios[0], anios[1])]
    if tecnologias is not None:
        resultado = resultado[resultado["tecnologia"].isin(tecnologias)]
    if subsistemas is not None:
        resultado = resultado[resultado["subsistema"].isin(subsistemas)]
    if clasificaciones is not None:
        resultado = resultado[resultado["clasificacion"].isin(clasificaciones)]
    return resultado


def serie_mensual(df, por="tecnologia"):
    """Generación mensual (GWh) con una columna por categoría."""
    tabla = df.pivot_table(index="fecha", columns=por, values="generacion_gwh",
                           aggfunc="sum", fill_value=0)
    return tabla.sort_index()


def generacion_anual(df, por="tecnologia"):
    """Generación anual (GWh) con una columna por categoría."""
    return df.pivot_table(index="anio", columns=por, values="generacion_gwh",
                          aggfunc="sum", fill_value=0).sort_index()


def participacion_anual(df, por="tecnologia"):
    """Participación anual (%) de cada categoría en el total del año."""
    anual = generacion_anual(df, por)
    return anual.div(anual.sum(axis=1), axis=0) * 100


def total_anual(df):
    """Total anual (GWh) y variación porcentual respecto del año anterior."""
    total = df.groupby("anio")["generacion_gwh"].sum().to_frame("total_gwh")
    total["variacion_pct"] = total["total_gwh"].pct_change() * 100
    return total


def ranking_tecnologias(df):
    """Generación total del período por tecnología, de mayor a menor."""
    tabla = df.groupby("tecnologia")["generacion_gwh"].sum().sort_values(ascending=False)
    tabla = tabla.to_frame("generacion_gwh")
    tabla["participacion_pct"] = tabla["generacion_gwh"] / tabla["generacion_gwh"].sum() * 100
    return tabla


def perfil_estacional(df, por="tecnologia"):
    """Promedio de generación (GWh) por mes del año (1..12) para cada categoría.

    Primero suma por mes calendario real y luego promedia entre años, así cada
    mes pesa lo mismo aunque haya años con más centrales.
    """
    mensual = df.groupby(["anio", "mes", por])["generacion_gwh"].sum().reset_index()
    perfil = mensual.pivot_table(index="mes", columns=por, values="generacion_gwh",
                                 aggfunc="mean", fill_value=0)
    return perfil.sort_index()


def top_centrales(df, n=10):
    """Las n centrales que más energía generaron en el período filtrado."""
    tabla = (df.groupby(["codigo_central", "tecnologia"])["generacion_gwh"].sum()
             .sort_values(ascending=False).head(n).reset_index())
    tabla.index = range(1, len(tabla) + 1)
    return tabla


def centrales_activas(df):
    """Número de centrales distintas que generaron cada año, por tecnología."""
    activas = df[df["generacion_mwh"] > 0]
    return (activas.groupby(["anio", "tecnologia"])["codigo_central"].nunique()
            .unstack(fill_value=0))


def indicadores(df):
    """KPIs principales para las tarjetas de la portada de la app."""
    total = df["generacion_gwh"].sum()
    ernc = df.loc[df["clasificacion"] == "ERNC", "generacion_gwh"].sum()
    por_tec = df.groupby("tecnologia")["generacion_gwh"].sum()
    return {
        "total_gwh": total,
        "ernc_pct": (ernc / total * 100) if total else 0,
        "tecnologia_principal": por_tec.idxmax() if len(por_tec) else "-",
        "centrales": df.loc[df["generacion_mwh"] > 0, "codigo_central"].nunique(),
        "meses": df["fecha"].nunique(),
    }
