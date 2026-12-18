from pathlib import Path
from urllib.request import urlopen
import json

import streamlit as st
import streamlit.components.v1 as components
import geopandas as gpd
import folium
import plotly.express as px
from streamlit_folium import st_folium

st.set_page_config(page_title="Islas de México", layout="wide")
COL = {"Pacífico": "#1f6f8b", "Golfo de California": "#c8553d",
       "Golfo de México": "#5f8a2e", "Caribe": "#b98300"}


BASE = Path(__file__).parent
RUTA = BASE / "docs" / "data" / "islas.geojson"

# Código que elegiste al registrarte en goatcounter.com (la parte antes de .goatcounter.com)
GC = "islas-de-mexico.goatcounter.com"
RUTA_VISITAS = "/app-islas"


@st.cache_data
def cargar():
    return gpd.read_file(RUTA)


@st.cache_data(ttl=300)
def visitas():
    # Cuenta pública de GoatCounter; requiere activar "Allow adding visitor counts on your website"
    try:
        url = f"https://{GC}.goatcounter.com/counter/{RUTA_VISITAS}.json"
        with urlopen(url, timeout=5) as r:
            return json.load(r).get("count")
    except Exception:
        return None


# Registra la visita una sola vez por sesión (Streamlit vuelve a ejecutar el script en cada clic)
if GC != "TU-CODIGO" and "contada" not in st.session_state:
    codigo = f"""
    <script>window.goatcounter = {{path: '{RUTA_VISITAS}', allow_frame: true}}</script>
    <script data-goatcounter="https://{GC}.goatcounter.com/count" async src="//gc.zgo.at/count.js"></script>
    """
    if hasattr(st, "iframe"):
        st.iframe(codigo, height=1)
    else:
        components.html(codigo, height=0)
    st.session_state["contada"] = True

islas = cargar()
st.title("Islas de México y su biodiversidad")
st.caption("Datos de muestra: sustituir por las capas oficiales de INEGI, CONANP y CONABIO.")

regiones = sorted(islas["region"].dropna().unique())
sel = st.sidebar.multiselect("Región", regiones, default=regiones)
texto = st.sidebar.text_input("Buscar isla o estado")

df = islas[islas["region"].isin(sel)]
if texto:
    mascara = df["nombre"].str.contains(texto, case=False, na=False) | \
              df["estado"].str.contains(texto, case=False, na=False)
    df = df[mascara]

if GC != "TU-CODIGO":
    n = visitas()
    st.sidebar.divider()
    st.sidebar.caption("Visitas a esta app: " + (str(n) if n else "sin dato todavía"))
    st.sidebar.caption("El conteo no usa cookies y registra el país de origen, no datos personales.")

c1, c2 = st.columns(2)
c1.metric("Islas", len(df))
c2.metric("Superficie total (km²)", f"{df['area_km2'].sum():,.0f}")

izq, der = st.columns([3, 2])
with izq:
    m = folium.Map(location=[23.5, -104], zoom_start=5, tiles="OpenStreetMap")
    folium.TileLayer(
        tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
        attr="Esri, Maxar, Earthstar Geographics", name="Esri imágenes satelitales",
        overlay=False, control=True).add_to(m)
    folium.TileLayer(
        tiles="https://{s}.tile.opentopomap.org/{z}/{x}/{y}.png",
        attr="© OpenTopoMap (CC-BY-SA), © colaboradores de OpenStreetMap", name="OpenTopoMap (relieve)",
        overlay=False, control=True).add_to(m)
    for _, r in df.iterrows():
        p = r.geometry
        a = r["area_km2"]
        radio = 6 if a != a else min(20, 4 + (a ** 0.5) * 0.55)
        folium.CircleMarker([p.y, p.x], radius=radio, color="#12343b", weight=1, fill=True,
                            fill_color=COL.get(r["region"], "#555"), fill_opacity=0.8,
                            tooltip=r["nombre"]).add_to(m)
    folium.LayerControl(collapsed=False).add_to(m)
    st_folium(m, height=520, use_container_width=True, returned_objects=[])
with der:
    datos = df.dropna(subset=["area_km2"]).sort_values("area_km2", ascending=False).head(15)
    fig = px.bar(datos, x="area_km2", y="nombre", orientation="h",
                 color="region", color_discrete_map=COL, labels={"area_km2": "km²"})
    fig.update_layout(height=520, yaxis_title="", legend_title_text="", yaxis=dict(autorange="reversed"))
    st.plotly_chart(fig, width="stretch")

if len(df):
    st.divider()
    nombre = st.selectbox("Ficha de isla", df["nombre"].tolist())
    f = df[df["nombre"] == nombre].iloc[0]
    st.subheader(f["nombre"])
    st.caption(f"{f['estado']} · {f['region']}")
    st.write("Protección: " + str(f["proteccion"]))
    st.write("Especies destacadas: " + str(f["especies"]))
    st.write(f["nota"])

st.dataframe(df.drop(columns="geometry"), width="stretch")
