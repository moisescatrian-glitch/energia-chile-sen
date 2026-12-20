"""
app.py
------
Aplicación web en Streamlit: "Energía Chile: generación eléctrica del SEN".

Ejecutar en la terminal (dentro de la carpeta del proyecto):
    streamlit run app.py

Autor: Moisés Catrián Arellano - Taller de Programación II (USS)
"""

import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import pandas as pd
import streamlit as st

import analisis as an
from datos_api import NOMBRES_MESES, URL_DATASET, obtener_datos

# --------------------------------------------------------------------------
# Configuración general de la página
# --------------------------------------------------------------------------
st.set_page_config(page_title="Energía Chile | Generación SEN", page_icon="⚡", layout="wide")

plt.rcParams.update({
    "figure.dpi": 110,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "grid.alpha": 0.25,
    "font.size": 10,
})


def formato_miles(x, _pos=None):
    """Formato chileno para los ejes: 12.345"""
    return f"{x:,.0f}".replace(",", ".")


def numero(x, decimales=0):
    """Formato chileno para textos: 12.345,6"""
    texto = f"{x:,.{decimales}f}"
    return texto.replace(",", "X").replace(".", ",").replace("X", ".")


# --------------------------------------------------------------------------
# Carga de datos (se guarda en caché 6 horas para no consultar la API en cada clic)
# --------------------------------------------------------------------------
@st.cache_data(ttl=6 * 3600, show_spinner="Consultando la API de datos.gob.cl...")
def cargar():
    df, origen, mensaje = obtener_datos()
    return an.agregar_familia(df), origen, mensaje


try:
    datos, origen, mensaje = cargar()
except RuntimeError as error:
    st.error(f"No fue posible obtener los datos. Detalle: {error}")
    st.stop()

# --------------------------------------------------------------------------
# Barra lateral: filtros (interactividad)
# --------------------------------------------------------------------------
st.sidebar.title("⚙️ Filtros")
st.sidebar.caption("Todos los gráficos se actualizan con lo que elijas aquí.")

anio_min, anio_max = int(datos["anio"].min()), int(datos["anio"].max())
completos = an.anios_completos(datos)
solo_completos = st.sidebar.checkbox(
    "Usar solo años completos", value=True,
    help="El último año publicado puede traer pocos meses. Al marcar esta opción "
         "se excluye para que las comparaciones anuales sean justas.")
tope = max(completos) if (solo_completos and completos) else anio_max
rango = st.sidebar.slider("Rango de años", anio_min, tope, (anio_min, tope))

agrupacion = st.sidebar.radio(
    "Ver los datos por", ["Familia", "Tecnología", "Clasificación (ERNC / Convencional)"],
    help="Familia junta tecnologías parecidas (por ejemplo, todas las hidráulicas).")
columna = {"Familia": "familia", "Tecnología": "tecnologia",
           "Clasificación (ERNC / Convencional)": "clasificacion"}[agrupacion]

todas_tecnologias = sorted(datos["tecnologia"].unique())
tecnologias = st.sidebar.multiselect("Tecnologías", todas_tecnologias, default=todas_tecnologias)
subsistemas = st.sidebar.multiselect(
    "Subsistema", sorted(datos["subsistema"].unique()), default=sorted(datos["subsistema"].unique()),
    help="SIC: zona centro-sur. SING: Norte Grande. Desde 2017 están interconectados en el SEN.")

df = an.filtrar(datos, anios=rango, tecnologias=tecnologias, subsistemas=subsistemas)

st.sidebar.divider()
if origen == "api":
    st.sidebar.success(mensaje)
else:
    st.sidebar.warning(mensaje)
st.sidebar.caption(f"Fuente: Comisión Nacional de Energía, vía [datos.gob.cl]({URL_DATASET}).")

# --------------------------------------------------------------------------
# Encabezado e indicadores
# --------------------------------------------------------------------------
st.title("⚡ Energía Chile: generación eléctrica del SEN")
st.markdown(
    "Exploración de la **generación bruta mensual** de las centrales del Sistema Eléctrico "
    "Nacional, por tecnología, obtenida en vivo desde la API pública de **datos.gob.cl**. "
    "Usa los filtros de la izquierda y navega por las pestañas.")

if df.empty:
    st.warning("Con estos filtros no hay datos. Prueba agregando tecnologías o subsistemas.")
    st.stop()

kpi = an.indicadores(df)
c1, c2, c3, c4 = st.columns(4)
c1.metric("Generación total", f"{numero(kpi['total_gwh'] / 1000, 1)} TWh",
          help="1 TWh = 1.000 GWh = 1.000.000 MWh")
c2.metric("Participación ERNC", f"{numero(kpi['ernc_pct'], 1)} %",
          help="Energías Renovables No Convencionales: solar, eólica, biomasa, geotermia y mini hidro.")
c3.metric("Tecnología principal", kpi["tecnologia_principal"])
c4.metric("Centrales con generación", numero(kpi["centrales"]))

tab1, tab2, tab3, tab4, tab5 = st.tabs(
    ["📈 Evolución", "🧩 Matriz energética", "🗓️ Estacionalidad", "🏭 Centrales", "📄 Datos"])

# --------------------------------------------------------------------------
# Pestaña 1: evolución en el tiempo
# --------------------------------------------------------------------------
with tab1:
    st.subheader("Generación mensual en el tiempo")
    mensual = an.serie_mensual(df, columna)
    orden = mensual.sum().sort_values(ascending=False).index
    mensual = mensual[orden]

    tipo = st.radio("Tipo de gráfico", ["Áreas apiladas", "Líneas"], horizontal=True)
    fig, ax = plt.subplots(figsize=(11, 4.6))
    if tipo == "Áreas apiladas":
        ax.stackplot(mensual.index, mensual.T.values, labels=mensual.columns,
                     colors=[an.color(c) for c in mensual.columns], alpha=0.9)
    else:
        for c in mensual.columns:
            ax.plot(mensual.index, mensual[c], label=c, color=an.color(c), linewidth=1.6)
    ax.set_ylabel("GWh por mes")
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(formato_miles))
    ax.legend(loc="upper left", bbox_to_anchor=(1.01, 1), frameon=False, fontsize=9)
    ax.set_title(f"Generación bruta mensual por {agrupacion.lower()} ({rango[0]}–{rango[1]})")
    st.pyplot(fig, width="stretch")
    plt.close(fig)

    st.subheader("Total anual y crecimiento")
    total = an.total_anual(df)
    col_a, col_b = st.columns([2, 1])
    with col_a:
        fig, ax = plt.subplots(figsize=(8, 3.8))
        barras = ax.bar(total.index.astype(str), total["total_gwh"], color="#1F4E79")
        ax.bar_label(barras, labels=[numero(v / 1000, 1) for v in total["total_gwh"]], fontsize=8, padding=2)
        ax.set_ylabel("GWh por año")
        ax.yaxis.set_major_formatter(mticker.FuncFormatter(formato_miles))
        ax.set_title("Generación total anual (etiquetas en TWh)")
        st.pyplot(fig, width="stretch")
        plt.close(fig)
    with col_b:
        tabla = total.copy()
        tabla["total_gwh"] = tabla["total_gwh"].map(lambda v: numero(v, 0))
        tabla["variacion_pct"] = tabla["variacion_pct"].map(lambda v: "-" if pd.isna(v) else f"{numero(v, 1)} %")
        tabla.columns = ["Total (GWh)", "Variación anual"]
        st.dataframe(tabla, width="stretch")

# --------------------------------------------------------------------------
# Pestaña 2: matriz energética (participación %)
# --------------------------------------------------------------------------
with tab2:
    st.subheader("¿Cómo ha cambiado la matriz?")
    part = an.participacion_anual(df, columna)
    part = part[part.mean().sort_values(ascending=False).index]

    fig, ax = plt.subplots(figsize=(11, 4.8))
    base = pd.Series(0.0, index=part.index)
    for c in part.columns:
        ax.bar(part.index.astype(str), part[c], bottom=base, label=c, color=an.color(c))
        base += part[c]
    ax.set_ylabel("% de la generación del año")
    ax.set_ylim(0, 100)
    ax.legend(loc="upper left", bbox_to_anchor=(1.01, 1), frameon=False, fontsize=9)
    ax.set_title(f"Participación anual por {agrupacion.lower()}")
    st.pyplot(fig, width="stretch")
    plt.close(fig)

    st.subheader("Comparar dos años")
    anios_disp = sorted(part.index)
    col_x, col_y = st.columns(2)
    a1 = col_x.selectbox("Año inicial", anios_disp, index=0)
    a2 = col_y.selectbox("Año final", anios_disp, index=len(anios_disp) - 1)
    comparacion = pd.DataFrame({f"{a1} (%)": part.loc[a1], f"{a2} (%)": part.loc[a2]})
    comparacion["Cambio (puntos %)"] = comparacion.iloc[:, 1] - comparacion.iloc[:, 0]
    comparacion = comparacion.sort_values("Cambio (puntos %)", ascending=False)
    st.dataframe(comparacion.style.format("{:.1f}").background_gradient(
        subset=["Cambio (puntos %)"], cmap="RdYlGn"), width="stretch")

    sube = comparacion.index[0]
    baja = comparacion.index[-1]
    st.info(f"Entre {a1} y {a2}, **{sube}** es la que más gana participación "
            f"({numero(comparacion.loc[sube, 'Cambio (puntos %)'], 1)} puntos) y "
            f"**{baja}** la que más pierde ({numero(comparacion.loc[baja, 'Cambio (puntos %)'], 1)} puntos).")

# --------------------------------------------------------------------------
# Pestaña 3: estacionalidad (meses del año)
# --------------------------------------------------------------------------
with tab3:
    st.subheader("¿En qué meses genera más cada fuente?")
    perfil = an.perfil_estacional(df, columna)
    perfil = perfil[perfil.sum().sort_values(ascending=False).index]
    elegidas = st.multiselect("Series a mostrar", list(perfil.columns), default=list(perfil.columns)[:5])
    if elegidas:
        fig, ax = plt.subplots(figsize=(11, 4.4))
        for c in elegidas:
            ax.plot(range(1, 13), perfil[c], marker="o", label=c, color=an.color(c), linewidth=2)
        ax.set_xticks(range(1, 13), NOMBRES_MESES)
        ax.set_ylabel("GWh promedio del mes")
        ax.yaxis.set_major_formatter(mticker.FuncFormatter(formato_miles))
        ax.legend(loc="upper left", bbox_to_anchor=(1.01, 1), frameon=False, fontsize=9)
        ax.set_title("Perfil estacional promedio")
        st.pyplot(fig, width="stretch")
        plt.close(fig)
        st.caption("La hidráulica sube en primavera por el deshielo, la solar es máxima en verano y "
                   "las centrales fósiles compensan en otoño-invierno.")
    else:
        st.warning("Elige al menos una serie.")

# --------------------------------------------------------------------------
# Pestaña 4: ranking de centrales
# --------------------------------------------------------------------------
with tab4:
    st.subheader("Centrales que más generaron en el período")
    n = st.slider("Cantidad de centrales", 5, 30, 10)
    top = an.top_centrales(df, n)
    fig, ax = plt.subplots(figsize=(10, 0.35 * n + 1.2))
    ax.barh(top["codigo_central"][::-1], top["generacion_gwh"][::-1],
            color=[an.color(t) for t in top["tecnologia"][::-1]])
    ax.xaxis.set_major_formatter(mticker.FuncFormatter(formato_miles))
    ax.set_xlabel("GWh en el período")
    ax.set_title(f"Top {n} centrales ({rango[0]}–{rango[1]}), color según tecnología")
    tecnologias_top = list(dict.fromkeys(top["tecnologia"]))
    ax.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=an.color(t)) for t in tecnologias_top],
              labels=tecnologias_top, loc="lower right", frameon=False, fontsize=9)
    st.pyplot(fig, width="stretch")
    plt.close(fig)

    st.subheader("Buscar una central")
    texto = st.text_input("Escribe parte del nombre (ej.: Ralco, Pehuenche, Cerro Dominador)")
    if texto:
        encontradas = df[df["codigo_central"].str.contains(texto, case=False, na=False)]
        if encontradas.empty:
            st.warning("No se encontró ninguna central con ese nombre.")
        else:
            resumen = encontradas.groupby(["codigo_central", "tecnologia", "anio"])["generacion_gwh"].sum()
            st.dataframe(resumen.unstack("anio").round(1), width="stretch")

    st.subheader("Número de centrales que generaron cada año")
    activas = an.centrales_activas(df)
    st.dataframe(activas, width="stretch")

# --------------------------------------------------------------------------
# Pestaña 5: datos y descarga
# --------------------------------------------------------------------------
with tab5:
    st.subheader("Registros filtrados")
    st.caption(f"{numero(len(df))} registros. Cada fila es la generación de una central en un mes.")
    columnas = ["anio", "mes", "tecnologia", "clasificacion", "subsistema", "codigo_central", "generacion_mwh"]
    st.dataframe(df[columnas], width="stretch", height=380)
    st.download_button("⬇️ Descargar CSV", df[columnas].to_csv(index=False).encode("utf-8-sig"),
                       file_name="generacion_sen_filtrada.csv", mime="text/csv")
    with st.expander("Ver la tabla de participación anual"):
        st.dataframe(an.participacion_anual(df, columna).round(1), width="stretch")
