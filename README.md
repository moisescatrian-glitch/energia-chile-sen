# Energía Chile: generación eléctrica del SEN

Proyecto Solemne II – Taller de Programación II (USS)
Autor: Moisés Catrián Arellano

**App en línea:** https://energia-chile-sen.streamlit.app

Aplicación web en Streamlit que consulta la API REST pública de **datos.gob.cl** (conjunto
"Generación Bruta Mensual SEN" de la Comisión Nacional de Energía), analiza los datos con
pandas y los presenta con gráficos de matplotlib y filtros interactivos.

## Archivos

| Archivo | Qué hace |
|---|---|
| `datos_api.py` | Consulta la API con `requests` (GET paginado), maneja el JSON y limpia los datos con pandas. Guarda una copia de respaldo. |
| `analisis.py` | Funciones de análisis: series mensuales, participación anual, estacionalidad, ranking de centrales, indicadores. |
| `app.py` | Interfaz web en Streamlit: filtros, indicadores, 5 pestañas con gráficos y tablas, descarga CSV. |
| `requirements.txt` | Librerías necesarias. |
| `cache/generacion_bruta_sen.json` | Copia de respaldo que se crea en la primera descarga (se usa solo si la API no responde). |

## Cómo ejecutar la aplicación en tu computador

1. Instala Python 3.10 o superior.
2. Abre una terminal en esta carpeta e instala las librerías:
   ```
   pip install -r requirements.txt
   ```
3. Inicia la aplicación:
   ```
   streamlit run app.py
   ```
4. Se abre el navegador en `http://localhost:8501`. La primera carga tarda unos segundos
   porque descarga ~91.000 registros desde la API.

Para probar solo la conexión a la API: `python datos_api.py`

## Fuente de datos

- Portal: https://datos.gob.cl/dataset/generacion-bruta
- Endpoint: `https://datos.gob.cl/api/3/action/datastore_search?resource_id=389a1943-9c3d-4957-982a-58e3fb0c1bdb`
