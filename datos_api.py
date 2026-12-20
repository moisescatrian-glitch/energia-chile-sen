"""
datos_api.py
------------
Módulo de obtención y limpieza de datos.

Consulta la API REST pública de datos.gob.cl (plataforma CKAN) y descarga el
conjunto "Generación Bruta Mensual SEN" de la Comisión Nacional de Energía (CNE).

Flujo:
    1. consultar_api()     -> una petición GET a la API (una "página" de registros)
    2. descargar_todo()    -> recorre todas las páginas hasta traer el total
    3. limpiar_datos()     -> convierte los textos a números y fechas con pandas
    4. obtener_datos()     -> función principal que usa la app; si la API no
                              responde, usa la última copia guardada (respaldo)

Autor: Moisés Catrián Arellano - Taller de Programación II (USS)
"""

import json
import os
from datetime import datetime

import pandas as pd
import requests

# --------------------------------------------------------------------------
# Configuración de la fuente de datos
# --------------------------------------------------------------------------
URL_API = "https://datos.gob.cl/api/3/action/datastore_search"
RESOURCE_ID = "389a1943-9c3d-4957-982a-58e3fb0c1bdb"   # Generación Bruta Mensual SEN (CNE)
URL_DATASET = "https://datos.gob.cl/dataset/generacion-bruta"
REGISTROS_POR_PAGINA = 32000                            # máximo que permite la API por consulta
TIEMPO_ESPERA = 60                                       # segundos antes de abandonar una consulta
RUTA_RESPALDO = os.path.join(os.path.dirname(__file__), "cache", "generacion_bruta_sen.json")

NOMBRES_MESES = ["Ene", "Feb", "Mar", "Abr", "May", "Jun",
                 "Jul", "Ago", "Sep", "Oct", "Nov", "Dic"]


def consultar_api(offset=0, limite=REGISTROS_POR_PAGINA):
    """Hace UNA consulta GET a la API y devuelve el diccionario 'result'.

    Parámetros
    ----------
    offset : int  -> desde qué registro empezar (paginación)
    limite : int  -> cuántos registros traer en esta consulta

    Lanza una excepción si la API responde con error.
    """
    parametros = {"resource_id": RESOURCE_ID, "limit": limite, "offset": offset}
    respuesta = requests.get(URL_API, params=parametros, timeout=TIEMPO_ESPERA)
    respuesta.raise_for_status()                 # error si el código HTTP no es 200
    contenido = respuesta.json()                 # texto JSON -> diccionario de Python
    if not contenido.get("success"):
        raise RuntimeError("La API respondió success = false")
    return contenido["result"]


def descargar_todo():
    """Descarga todos los registros recorriendo la API página por página."""
    registros = []
    offset = 0
    while True:
        resultado = consultar_api(offset)
        pagina = resultado["records"]
        registros.extend(pagina)
        offset += REGISTROS_POR_PAGINA
        # Se detiene cuando ya trajo el total o cuando la página viene incompleta
        if len(pagina) < REGISTROS_POR_PAGINA or len(registros) >= resultado.get("total", 0):
            break
    return registros


def guardar_respaldo(registros):
    """Guarda una copia local en JSON para poder trabajar sin conexión."""
    os.makedirs(os.path.dirname(RUTA_RESPALDO), exist_ok=True)
    with open(RUTA_RESPALDO, "w", encoding="utf-8") as archivo:
        json.dump(registros, archivo, ensure_ascii=False)


def leer_respaldo():
    """Lee la copia local guardada en la última descarga exitosa."""
    with open(RUTA_RESPALDO, encoding="utf-8") as archivo:
        return json.load(archivo)


def a_numero(serie):
    """Convierte textos con coma decimal ('119288,0') a número (119288.0)."""
    texto = serie.astype(str).str.replace(".", "", regex=False).str.replace(",", ".", regex=False)
    return pd.to_numeric(texto, errors="coerce")


def limpiar_datos(registros):
    """Transforma la lista de registros JSON en un DataFrame limpio y tipado."""
    df = pd.DataFrame(registros)
    df = df.drop(columns=["_id"], errors="ignore")

    df["anio"] = pd.to_numeric(df["anio"], errors="coerce").astype("Int64")
    df["mes"] = pd.to_numeric(df["mes"], errors="coerce").astype("Int64")
    df["generacion_mwh"] = a_numero(df["generacion_mwh"])

    # Se descartan filas sin año, mes o generación válida
    df = df.dropna(subset=["anio", "mes", "generacion_mwh"])
    df["anio"] = df["anio"].astype(int)
    df["mes"] = df["mes"].astype(int)

    # Columnas nuevas útiles para el análisis
    df["fecha"] = pd.to_datetime(dict(year=df["anio"], month=df["mes"], day=1))
    df["generacion_gwh"] = df["generacion_mwh"] / 1000          # 1 GWh = 1.000 MWh
    df["nombre_mes"] = df["mes"].apply(lambda m: NOMBRES_MESES[m - 1])
    for columna in ["tecnologia", "subsistema", "clasificacion", "codigo_central"]:
        df[columna] = df[columna].fillna("Sin información").astype(str).str.strip()

    return df.sort_values(["fecha", "tecnologia"]).reset_index(drop=True)


def obtener_datos():
    """Función principal: intenta la API y, si falla, usa el respaldo local.

    Devuelve (DataFrame, origen, mensaje) donde origen es 'api' o 'respaldo'.
    """
    try:
        registros = descargar_todo()
        guardar_respaldo(registros)
        origen = "api"
        mensaje = f"Datos descargados desde la API el {datetime.now():%d-%m-%Y %H:%M}"
    except (requests.RequestException, RuntimeError, ValueError, KeyError) as error:
        if not os.path.exists(RUTA_RESPALDO):
            raise RuntimeError(f"No se pudo conectar a la API y no hay respaldo local: {error}")
        registros = leer_respaldo()
        origen = "respaldo"
        mensaje = f"Sin conexión a la API ({type(error).__name__}); se usa la copia local guardada."
    return limpiar_datos(registros), origen, mensaje


if __name__ == "__main__":
    # Prueba rápida desde la terminal:  python datos_api.py
    datos, origen, mensaje = obtener_datos()
    print(mensaje)
    print(datos.shape)
    print(datos.head())
