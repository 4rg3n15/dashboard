import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="AndesRetail · Tablero comercial", page_icon="📊", layout="wide")


@st.cache_data
def cargar_datos():
    return pd.read_csv("clientes_segmentados.csv"), pd.read_csv("perfiles_clusters.csv")


clientes, perfiles = cargar_datos()
orden_segmentos = list(perfiles["Segmento"])

# ---------------- Panel lateral de filtros globales ----------------
st.sidebar.header("🎛️ Filtros globales")


def multiselect(etiqueta, columna, opciones=None):
    opciones = opciones or sorted(clientes[columna].unique())
    return st.sidebar.multiselect(etiqueta, opciones, default=opciones)


segmentos = multiselect("Segmento / Clúster", "Segmento", orden_segmentos)
paises = multiselect("País", "Pais")
categorias = multiselect("Categoría favorita", "Categoria_Favorita")
canales = multiselect("Canal principal", "Canal_Principal")

g_min, g_max = float(clientes["Gasto_Total_USD"].min()), float(clientes["Gasto_Total_USD"].max())
gasto = st.sidebar.slider("Gasto total (USD)", g_min, g_max, (g_min, g_max))
r_min, r_max = int(clientes["Recencia_Dias"].min()), int(clientes["Recencia_Dias"].max())
recencia = st.sidebar.slider("Recencia (días)", r_min, r_max, (r_min, r_max))

filtro = clientes[
    clientes["Segmento"].isin(segmentos)
    & clientes["Pais"].isin(paises)
    & clientes["Categoria_Favorita"].isin(categorias)
    & clientes["Canal_Principal"].isin(canales)
    & clientes["Gasto_Total_USD"].between(*gasto)
    & clientes["Recencia_Dias"].between(*recencia)
]

st.sidebar.download_button(
    "⬇️ Descargar base filtrada (CSV)",
    data=filtro.to_csv(index=False).encode("utf-8-sig"),
    file_name="clientes_filtrados.csv",
    mime="text/csv",
)

# ---------------- Contenido principal ----------------
st.title("📊 AndesRetail — Inteligencia comercial y segmentación de clientes")
st.caption("Segmentación RFM (Yeo-Johnson + K-Means, k = 4) para estrategias de retención y fidelización en Latinoamérica.")

if filtro.empty:
    st.warning("Ningún cliente cumple los filtros seleccionados. Amplía la selección en el panel lateral.")
    st.stop()

tab1, tab2 = st.tabs(["📈 Resumen ejecutivo y KPIs", "🗂️ Base filtrada"])

with tab1:
    k1, k2, k3, k4, k5 = st.columns(5)
    k1.metric("Clientes seleccionados", f"{len(filtro):,}",
              f"{len(filtro) / len(clientes):.1%} de la cartera", delta_color="off")
    k2.metric("Gasto promedio (USD)", f"${filtro['Gasto_Total_USD'].mean():,.2f}",
              f"{filtro['Gasto_Total_USD'].mean() - clientes['Gasto_Total_USD'].mean():+,.2f} vs. global")
    k3.metric("Recencia media (días)", f"{filtro['Recencia_Dias'].mean():.1f} días",
              f"{filtro['Recencia_Dias'].mean() - clientes['Recencia_Dias'].mean():+.1f} d vs. global",
              delta_color="inverse")
    k4.metric("Satisfacción promedio", f"{filtro['Puntaje_Satisfaccion'].mean():.2f} / 5",
              f"{filtro['Puntaje_Satisfaccion'].mean() - clientes['Puntaje_Satisfaccion'].mean():+.2f} vs. global")
    k5.metric("Ingresos acumulados", f"${filtro['Gasto_Total_USD'].sum():,.0f}",
              f"{filtro['Gasto_Total_USD'].sum() / clientes['Gasto_Total_USD'].sum():.1%} del total", delta_color="off")

    st.subheader("📋 Tabla comparativa por segmento y estrategia comercial")
    resumen = filtro.groupby("Segmento").agg(
        Clientes=("CustomerID", "count"),
        Ingresos=("Gasto_Total_USD", "sum"),
        Gasto_Prom=("Gasto_Total_USD", "mean"),
        Frecuencia=("Frecuencia_Compras", "mean"),
        Recencia=("Recencia_Dias", "mean"),
        Satisfaccion=("Puntaje_Satisfaccion", "mean"),
    )
    resumen["% Clientes"] = resumen["Clientes"] / resumen["Clientes"].sum() * 100
    resumen["% Ingresos"] = resumen["Ingresos"] / resumen["Ingresos"].sum() * 100
    resumen = resumen.join(perfiles.set_index("Segmento")[["Descripcion", "Oferta"]])
    resumen = resumen.reindex([s for s in orden_segmentos if s in resumen.index]).reset_index()

    st.dataframe(
        resumen[["Segmento", "Clientes", "% Clientes", "% Ingresos", "Gasto_Prom", "Frecuencia",
                 "Recencia", "Satisfaccion", "Descripcion", "Oferta"]],
        hide_index=True,
        column_config={
            "% Clientes": st.column_config.NumberColumn(format="%.1f%%"),
            "% Ingresos": st.column_config.NumberColumn(format="%.1f%%"),
            "Gasto_Prom": st.column_config.NumberColumn("Gasto prom. (USD)", format="dollar"),
            "Frecuencia": st.column_config.NumberColumn(format="%.1f"),
            "Recencia": st.column_config.NumberColumn("Recencia (días)", format="%.1f"),
            "Satisfaccion": st.column_config.NumberColumn("Satisfacción", format="%.2f"),
            "Descripcion": st.column_config.TextColumn("Descripción del perfil", width="large"),
            "Oferta": st.column_config.TextColumn("Oferta comercial", width="large"),
        },
    )

    st.subheader("🌎 Composición de la cartera")
    dimension = st.radio("Ver composición por", ["Pais", "Categoria_Favorita"], horizontal=True,
                         format_func=lambda c: "País" if c == "Pais" else "Categoría favorita")
    c1, c2 = st.columns([2, 1])
    fig_barras = px.histogram(filtro, x=dimension, color="Segmento", barmode="stack",
                              category_orders={"Segmento": orden_segmentos},
                              labels={dimension: "", "count": "Clientes"}, title="Clientes por segmento")
    c1.plotly_chart(fig_barras)
    fig_torta = px.pie(filtro, names="Segmento", values="Gasto_Total_USD", hole=0.45,
                       category_orders={"Segmento": orden_segmentos}, title="Participación en ingresos")
    c2.plotly_chart(fig_torta)

with tab2:
    st.dataframe(filtro, hide_index=True)
