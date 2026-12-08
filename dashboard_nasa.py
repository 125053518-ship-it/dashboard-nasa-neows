# Tablero de asteroides cercanos a la Tierra — NASA NeoWs
# Herramientas de Visualización · Unidad III
# Emiliano Rivas de la Vega · 125053518 · IDIA-223
#
# API: NASA Open APIs — NeoWs (Near Earth Object Web Service),
# endpoint Browse: https://api.nasa.gov/neo/rest/v1/neo/browse
# La llave se pide gratis y al momento en https://api.nasa.gov/
#
# El token NUNCA va en este archivo ni se sube a GitHub.
# En tu equipo vive en .streamlit/secrets.toml:
#     mi_token = "tu-llave"
# En Streamlit Cloud se pega en la configuración de la app,
# sección Secrets, con esa misma línea. El código no cambia.
#
# Cómo correrlo en local:
#     pip install -r requirements.txt
#     streamlit run dashboard_nasa.py

import numpy as np
import pandas as pd
import requests
import streamlit as st
import matplotlib.pyplot as plt

# Paleta del curso
GRIS = "#B9C3D1"
AZUL = "#1C4C9A"
CUALI = ["#E69F00", "#56B4E9", "#009E73", "#0072B2"]

plt.rcParams.update({
    "axes.grid": True,
    "grid.color": GRIS,
    "grid.alpha": 0.5,
    "axes.axisbelow": True,
})

BASE_URL = "https://api.nasa.gov/neo/rest/v1/neo/browse"
NUM_PAGINAS = 15
TAMANO_PAGINA = 20

st.set_page_config(page_title="Asteroides cercanos — NASA NeoWs",
                   layout="wide")


# ─── Token ─────────────────────────────────────────────────────────────
try:
    TOKEN = st.secrets["mi_token"]
except Exception:
    st.error("Falta el token de la NASA para cargar el tablero.")
    st.markdown(
        "Pide tu llave gratis y al momento en https://api.nasa.gov/ "
        "y ponla en `.streamlit/secrets.toml` como "
        '`mi_token = "tu-llave"`. En Streamlit Cloud se pega en la '
        "configuración de la app, sección Secrets, con esa misma línea.")
    st.stop()

if not isinstance(TOKEN, str) or not TOKEN.strip() \
        or TOKEN.strip() == "AQUI_VA_TU_TOKEN":
    st.error("El token está vacío o sigue con el valor de ejemplo.")
    st.markdown("Pon tu llave real de https://api.nasa.gov/ en "
                "`.streamlit/secrets.toml` como `mi_token = \"tu-llave\"`.")
    st.stop()
TOKEN = TOKEN.strip()


# ─── Datos: solo API en vivo, con caché ────────────────────────────────
def limpiar_token_de_datos(obj, token):
    if isinstance(obj, dict):
        return {k: limpiar_token_de_datos(v, token)
                for k, v in obj.items() if k != "links"}
    if isinstance(obj, list):
        return [limpiar_token_de_datos(v, token) for v in obj]
    if isinstance(obj, str) and token and token in obj:
        return obj.replace(token, "***")
    return obj


@st.cache_data(ttl=3600, show_spinner=False)
def consultar_api(api_key):
    """Consulta las 15 páginas de Browse en la API de la NASA.

    Va con @st.cache_data para que mover un control no dispare
    una petición nueva y no se agote el límite de la llave.
    """
    paginas = []
    for pagina in range(NUM_PAGINAS):
        respuesta = requests.get(
            BASE_URL,
            params={"api_key": api_key, "page": pagina,
                    "size": TAMANO_PAGINA},
            timeout=30,
        )
        if respuesta.status_code == 401:
            raise PermissionError(
                "La llave no fue aceptada (error 401). "
                "Revisa que mi_token sea tu llave de https://api.nasa.gov/")
        if respuesta.status_code == 429:
            raise PermissionError(
                "Demasiadas peticiones a la API (error 429). "
                "Espera un momento y recarga la página.")
        respuesta.raise_for_status()
        paginas.append(limpiar_token_de_datos(respuesta.json(), api_key))
    return paginas


def construir_tabla(paginas):
    """Aplana el JSON: cada renglón es un acercamiento de un asteroide."""
    filas = []
    asteroides = 0
    for pagina in paginas:
        for neo in pagina.get("near_earth_objects", []):
            asteroides += 1
            diam = neo.get("estimated_diameter", {}).get("kilometers", {})
            for ac in neo.get("close_approach_data", []):
                vel = ac.get("relative_velocity", {})
                dist = ac.get("miss_distance", {})
                filas.append({
                    "id_neo": neo.get("id"),
                    "nombre": neo.get("name"),
                    "magnitud_h": neo.get("absolute_magnitude_h"),
                    "diametro_min_km": diam.get("estimated_diameter_min"),
                    "diametro_max_km": diam.get("estimated_diameter_max"),
                    "es_peligroso": neo.get("is_potentially_hazardous_asteroid"),
                    "fecha_acercamiento": ac.get("close_approach_date"),
                    "velocidad_km_s": vel.get("kilometers_per_second"),
                    "distancia_km": dist.get("kilometers"),
                    "distancia_lunar": dist.get("lunar"),
                })
    df = pd.DataFrame(filas)
    numericas = ["magnitud_h", "diametro_min_km", "diametro_max_km",
                 "velocidad_km_s", "distancia_km", "distancia_lunar"]
    for col in numericas:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df["fecha_acercamiento"] = pd.to_datetime(df["fecha_acercamiento"],
                                              errors="coerce")
    df["diametro_medio_km"] = (df["diametro_min_km"]
                               + df["diametro_max_km"]) / 2
    df["anio"] = df["fecha_acercamiento"].dt.year
    df["decada"] = (df["anio"] // 10 * 10).astype("Int64")
    df["categoria_tamano"] = pd.cut(
        df["diametro_medio_km"],
        bins=[0, 0.5, 1, 3, 100],
        labels=["< 0.5 km", "0.5–1 km", "1–3 km", "> 3 km"],
    )
    df = df.dropna(subset=["fecha_acercamiento", "diametro_medio_km",
                           "velocidad_km_s", "distancia_km", "magnitud_h"])
    return df, asteroides


with st.spinner("Consultando la API de la NASA..."):
    try:
        paginas = consultar_api(TOKEN)
    except PermissionError as e:
        st.error(f"No se pudo consultar la API de la NASA. {e}")
        st.stop()
    except Exception as e:
        st.error(f"No se pudo consultar la API de la NASA ({e}). "
                 "Revisa tu conexión y recarga la página.")
        st.stop()

df, n_asteroides = construir_tabla(paginas)
if df.empty:
    st.error("La API respondió, pero no trae acercamientos utilizables.")
    st.stop()


# ─── Filtros ───────────────────────────────────────────────────────────
with st.sidebar:
    st.header("Filtros")
    opcion_peligro = st.radio(
        "Peligrosidad",
        ["Todos", "Solo potencialmente peligrosos",
         "Solo no peligrosos"])
    categorias = st.multiselect(
        "Tamaño",
        ["< 0.5 km", "0.5–1 km", "1–3 km", "> 3 km"],
        default=["< 0.5 km", "0.5–1 km", "1–3 km", "> 3 km"])
    anio_min, anio_max = int(df["anio"].min()), int(df["anio"].max())
    anios = st.slider("Rango de años del acercamiento",
                      anio_min, anio_max, (anio_min, anio_max))
    st.caption("Fuente: NASA NeoWs · Browse · api.nasa.gov")

filtrado = df[(df["anio"] >= anios[0]) & (df["anio"] <= anios[1])]
if opcion_peligro == "Solo potencialmente peligrosos":
    filtrado = filtrado[filtrado["es_peligroso"] == True]  # noqa: E712
elif opcion_peligro == "Solo no peligrosos":
    filtrado = filtrado[filtrado["es_peligroso"] == False]  # noqa: E712
if categorias:
    filtrado = filtrado[filtrado["categoria_tamano"].astype(str).isin(categorias)]

if filtrado.empty:
    st.warning("Ningún acercamiento cumple esos filtros. "
               "Amplía el rango de años o quita un filtro.")
    st.stop()


# ─── Encabezado e indicadores ──────────────────────────────────────────
st.title("Asteroides cercanos a la Tierra — NASA NeoWs")
st.caption(f"{n_asteroides} asteroides en la muestra · "
           f"{len(df):,} acercamientos en total · "
           "Datos en vivo de la API NeoWs (Browse, 15 páginas)")

c1, c2, c3, c4 = st.columns(4)
c1.metric("Acercamientos", f"{len(filtrado):,}")
c2.metric("Asteroides distintos", f"{filtrado['id_neo'].nunique():,}")
c3.metric("Potencialmente peligrosos",
          f"{filtrado['es_peligroso'].mean() * 100:.1f} %")
c4.metric("Velocidad media", f"{filtrado['velocidad_km_s'].mean():.1f} km/s")

st.divider()


# ─── Gráficas ──────────────────────────────────────────────────────────
# Los títulos dicen el hallazgo con los números del filtro actual,
# no el nombre de la columna. Se recalculan al mover un control.
izq, der = st.columns(2)

with izq:
    # Distribución
    pct_medio = ((filtrado["diametro_medio_km"] >= 0.5)
                 & (filtrado["diametro_medio_km"] < 3)).mean() * 100
    mediana_diam = filtrado["diametro_medio_km"].median()
    st.subheader(f"La mayoría mide entre 0.5 y 3 km "
                 f"({pct_medio:.0f}%), mediana {mediana_diam:.2f} km")
    fig, ax = plt.subplots(figsize=(6, 3.4))
    bins = np.logspace(np.log10(0.1), np.log10(70), 25)
    ax.hist(filtrado["diametro_medio_km"], bins=bins,
            color=AZUL, edgecolor="white")
    ax.set_xscale("log")
    ax.set_xlabel("Diámetro medio estimado (km, escala log)")
    ax.set_ylabel("Número de acercamientos")
    st.pyplot(fig)

with der:
    # Comparación
    resumen = (filtrado.groupby("categoria_tamano", observed=True)
               ["velocidad_km_s"].mean()
               .reindex(["< 0.5 km", "0.5–1 km", "1–3 km", "> 3 km"]))
    vel_max = resumen.max()
    vel_min = resumen.min()
    st.subheader(f"Los más grandes van más rápido: "
                 f"{vel_max:.1f} km/s frente a {vel_min:.1f} km/s")
    fig, ax = plt.subplots(figsize=(6, 3.4))
    colores = [AZUL if v == vel_max else GRIS for v in resumen.values]
    ax.bar(resumen.index.astype(str), resumen.values, color=colores)
    ax.set_xlabel("Categoría de tamaño")
    ax.set_ylabel("Velocidad relativa media (km/s)")
    for i, v in enumerate(resumen.values):
        if pd.notna(v):
            ax.text(i, v + 0.3, f"{v:.1f}", ha="center")
    st.pyplot(fig)

abajo_izq, abajo_der = st.columns(2)
with abajo_izq:
    # Relación
    r_log = np.corrcoef(
        filtrado["magnitud_h"],
        np.log10(filtrado["diametro_medio_km"]))[0, 1]
    st.subheader(f"A menor magnitud H, mayor diámetro "
                 f"(r = {r_log:.2f} en escala log)")
    fig, ax = plt.subplots(figsize=(6, 3.4))
    for valor, color, etiqueta in [
            (True, CUALI[0], "Potencialmente peligroso"),
            (False, CUALI[1], "No peligroso")]:
        sub = filtrado[filtrado["es_peligroso"] == valor]
        ax.scatter(sub["magnitud_h"], sub["diametro_medio_km"],
                   c=color, s=18, alpha=0.6, label=etiqueta)
    ax.set_yscale("log")
    ax.set_xlabel("Magnitud absoluta H (menor = más brillante)")
    ax.set_ylabel("Diámetro medio (km, escala log)")
    ax.legend(title="¿Potencialmente peligroso?")
    st.pyplot(fig)

with abajo_der:
    # Evolución
    por_decada = filtrado[filtrado["decada"] < 2200].groupby("decada").size()
    decada_max = int(por_decada.idxmax())
    n_max = int(por_decada.max())
    st.subheader(f"Los acercamientos se reparten parejo por década; "
                 f"el máximo es {decada_max} con {n_max}")
    fig, ax = plt.subplots(figsize=(6, 3.4))
    colores_dec = [AZUL if d == decada_max else GRIS
                   for d in por_decada.index]
    ax.bar(por_decada.index.astype(str), por_decada.values,
           color=colores_dec)
    ax.set_xlabel("Década del acercamiento")
    ax.set_ylabel("Número de acercamientos")
    ax.set_xticks(range(0, len(por_decada), 2))
    ax.set_xticklabels(por_decada.index.astype(str)[::2])
    ax.tick_params(axis="x", rotation=45)
    st.pyplot(fig)


# ─── Los más grandes y los más cercanos ────────────────────────────────
st.divider()
st.subheader("Los que más importan en el filtro actual")
col_a, col_b = st.columns(2)
with col_a:
    st.caption("Los 10 asteroides más grandes")
    grandes = (filtrado.sort_values("diametro_medio_km", ascending=False)
               .drop_duplicates("id_neo")
               [["nombre", "diametro_medio_km", "es_peligroso",
                 "velocidad_km_s"]].head(10))
    grandes.columns = ["Nombre", "Diámetro medio (km)",
                       "Peligroso", "Velocidad (km/s)"]
    st.dataframe(grandes, width="stretch")
with col_b:
    st.caption("Los 10 acercamientos más cercanos")
    cercanos = (filtrado.sort_values("distancia_km")
                [["nombre", "fecha_acercamiento", "distancia_km",
                  "distancia_lunar", "es_peligroso"]].head(10))
    cercanos.columns = ["Nombre", "Fecha", "Distancia (km)",
                        "Distancia (lunas)", "Peligroso"]
    st.dataframe(cercanos, width="stretch")


# ─── Datos ─────────────────────────────────────────────────────────────
with st.expander("Ver y descargar los datos filtrados"):
    st.dataframe(filtrado)
    st.download_button(
        "Descargar CSV filtrado",
        filtrado.to_csv(index=False).encode("utf-8"),
        file_name="neows_filtrado.csv",
        mime="text/csv",
    )
