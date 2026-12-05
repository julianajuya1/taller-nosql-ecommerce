"""
Sistema de Soporte a la Toma de Decisiones (DSS) - ML No Supervisado
Conectado a MongoDB Atlas (ecommerce_taller.ordenes) y articulado con
el pipeline entrenado en Taller_ML_no_supervisado.ipynb.
"""

# Librerías estándar y de ciencia de datos
import joblib  # Para cargar el diccionario con los modelos y escaladores serializados
import numpy as np  # Para operaciones numéricas y manejo de valores nulos (np.nan)
import pandas as pd  # Para manipulación tabular de los documentos extraídos de MongoDB
import plotly.express as px  # Para generar gráficos interactivos en la interfaz web
import streamlit as st  # Framework principal para construir la aplicación web del DSS
from pymongo import MongoClient  # Cliente oficial para conectarse a MongoDB Atlas
from pymongo.errors import PyMongoError  # Captura de excepciones específicas de red o base de datos

# ==============================================================================
# CONFIGURACIÓN DE PÁGINA Y CONSTANTES
# ==============================================================================
st.set_page_config(
    page_title="DSS Analítico | ML No Supervisado",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="collapsed",
)

MONGO_URI = "mongodb+srv://estudiante_taller:claseIA@cluster0.wrt7oj0.mongodb.net/"
DB_NAME = "ecommerce_taller"
COLLECTION_NAME = "ordenes"
MODEL_PATH = "modelo_no_supervisado.joblib"

MONTH_OPTIONS = {
    1: "Enero",
    2: "Febrero",
    3: "Marzo",
    4: "Abril",
    5: "Mayo",
    6: "Junio",
    7: "Julio",
    8: "Agosto",
    9: "Septiembre",
    10: "Octubre",
    11: "Noviembre",
    12: "Diciembre",
}

SEGMENT_PALETTE = ["#0284C7", "#10B981", "#4F46E5", "#F59E0B", "#EC4899"]

# ==============================================================================
# TIPOGRAFÍA Y ESTILO EDITORIAL (Sin recuadros pesados, jerarquía por escala)
# ==============================================================================
st.markdown(
    """
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@500;700&family=Space+Grotesk:wght@600;700&display=swap');

        html, body, [class*="css"] {
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
        }
        .block-container {
            padding-top: 2rem;
            padding-bottom: 3rem;
            max-width: 1280px;
        }
        /* Encabezado editorial abierto */
        .editorial-eyebrow {
            display: inline-flex;
            align-items: center;
            gap: 0.5rem;
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.74rem;
            font-weight: 600;
            letter-spacing: 0.08em;
            text-transform: uppercase;
            color: #0284C7;
            margin-bottom: 0.45rem;
        }
        .live-dot {
            width: 8px;
            height: 8px;
            border-radius: 50%;
            background: #10B981;
            display: inline-block;
            box-shadow: 0 0 0 3px rgba(16, 185, 129, 0.2);
        }
        .editorial-title {
            font-family: 'Space Grotesk', sans-serif;
            font-size: clamp(1.75rem, 3.1vw, 2.55rem);
            font-weight: 700;
            letter-spacing: -0.03em;
            line-height: 1.12;
            margin: 0 0 0.45rem 0;
        }
        .editorial-lead {
            font-size: 1rem;
            opacity: 0.78;
            max-width: 68ch;
            margin: 0;
            line-height: 1.5;
        }
        .hairline {
            height: 1px;
            background: linear-gradient(90deg, rgba(148, 163, 184, 0.35), rgba(148, 163, 184, 0.05));
            margin: 1.35rem 0 1.5rem 0;
        }

        /* Tira tipográfica de KPIs (sin cajas cerradas) */
        .kpi-strip {
            display: grid;
            grid-template-columns: repeat(4, minmax(0, 1fr));
            gap: 1.5rem;
            margin-bottom: 1.75rem;
        }
        .kpi-item {
            border-left: 3px solid var(--kpi-accent, #0284C7);
            padding-left: 1rem;
        }
        .kpi-label {
            font-size: 0.76rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.06em;
            opacity: 0.68;
            margin-bottom: 0.2rem;
        }
        .kpi-num {
            font-family: 'Space Grotesk', 'JetBrains Mono', sans-serif;
            font-size: clamp(1.45rem, 2.2vw, 2rem);
            font-weight: 700;
            letter-spacing: -0.02em;
            line-height: 1.15;
        }
        .kpi-sub {
            font-size: 0.8rem;
            opacity: 0.7;
            margin-top: 0.15rem;
        }

        /* Títulos de sección limpios */
        .section-kicker {
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.72rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.08em;
            color: #0284C7;
            margin-bottom: 0.2rem;
        }
        .section-heading {
            font-family: 'Space Grotesk', sans-serif;
            font-size: 1.35rem;
            font-weight: 700;
            letter-spacing: -0.02em;
            margin: 0 0 0.25rem 0;
        }
        .section-note {
            font-size: 0.9rem;
            opacity: 0.72;
            margin-bottom: 1rem;
        }

        /* Lista de ranking de segmentos (aireada, sin bordes) */
        .seg-row {
            padding: 0.75rem 0;
            border-bottom: 1px solid rgba(148, 163, 184, 0.2);
        }
        .seg-row:last-child {
            border-bottom: none;
        }
        .seg-name {
            font-weight: 600;
            font-size: 0.92rem;
            margin-bottom: 0.25rem;
            display: flex;
            justify-content: space-between;
            gap: 0.5rem;
        }
        .seg-meta {
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.78rem;
            opacity: 0.72;
            margin-bottom: 0.4rem;
        }
        .seg-bar-bg {
            height: 6px;
            border-radius: 999px;
            background: rgba(148, 163, 184, 0.2);
            overflow: hidden;
        }
        .seg-bar-fill {
            height: 100%;
            border-radius: 999px;
        }

        /* Callouts editoriales con acento lateral */
        .callout-line {
            border-left: 3px solid var(--c-color, #0284C7);
            padding: 0.65rem 1rem;
            background: var(--c-bg, rgba(2, 132, 199, 0.07));
            border-radius: 0 10px 10px 0;
            margin-bottom: 0.85rem;
        }
        .callout-title {
            font-size: 0.78rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            color: var(--c-color, #0284C7);
            margin-bottom: 0.25rem;
        }
        .callout-body {
            font-size: 0.94rem;
            line-height: 1.5;
            margin: 0;
        }

        /* Panel focal único para el Simulador (contraste figura-fondo) */
        .focal-panel {
            background: linear-gradient(155deg, rgba(15, 23, 42, 0.96), rgba(30, 27, 75, 0.95));
            color: #F8FAFC;
            padding: 1.75rem;
            border-radius: 16px;
            box-shadow: 0 18px 36px -14px rgba(15, 23, 42, 0.35);
        }
        .focal-eyebrow {
            font-family: 'JetBrains Mono', monospace;
            font-size: 0.72rem;
            text-transform: uppercase;
            letter-spacing: 0.08em;
            color: #7DD3FC;
            margin-bottom: 0.35rem;
        }
        .focal-title {
            font-family: 'Space Grotesk', sans-serif;
            font-size: 1.4rem;
            font-weight: 700;
            color: #FFFFFF;
            margin: 0 0 1rem 0;
            line-height: 1.25;
        }
        .focal-badge {
            display: inline-block;
            padding: 0.35rem 0.8rem;
            border-radius: 999px;
            font-size: 0.85rem;
            font-weight: 700;
            margin-bottom: 1rem;
        }
        .focal-protocol {
            font-size: 0.92rem;
            color: #CBD5E1;
            line-height: 1.55;
            border-top: 1px solid rgba(255, 255, 255, 0.14);
            padding-top: 1rem;
            margin: 0;
        }

        @media (max-width: 900px) {
            .kpi-strip {
                grid-template-columns: repeat(2, minmax(0, 1fr));
                gap: 1.1rem;
            }
        }
        @media (max-width: 520px) {
            .kpi-strip {
                grid-template-columns: 1fr;
            }
        }
    </style>
    """,
    unsafe_allow_html=True,
)


# ==============================================================================
# CARGA DE MODELO Y DATOS
# ==============================================================================
@st.cache_resource
def cargar_artefactos(path: str = MODEL_PATH) -> dict | None:
    """
    Carga el pipeline entrenado desde disco usando @st.cache_resource.
    Se usa cache_resource porque los modelos de scikit-learn y escaladores
    son objetos pesados no serializables como tablas; así se mantienen en memoria
    entre recargas de la app sin volver a leer el archivo .joblib.
    """
    try:
        return joblib.load(path)
    except FileNotFoundError:
        return None


@st.cache_data(ttl=300)
def cargar_datos_mongodb() -> pd.DataFrame:
    """
    Extrae las órdenes actualizadas desde MongoDB Atlas usando @st.cache_data.
    Se usa cache_data con ttl=300 (5 minutos) para evitar consultar la base de datos
    en cada interacción del usuario (clics, filtros), refrescando automáticamente cada 5 min.
    """
    client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=8000)
    db = client[DB_NAME]
    coleccion = db[COLLECTION_NAME]
    registros = list(coleccion.find({}))
    client.close()
    if not registros:
        return pd.DataFrame()
    return pd.DataFrame(registros)


def preprocesar_ordenes(
    df_raw: pd.DataFrame, columnas_modelo: list[str], medianas: dict | None = None
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Aplica exactamente la misma limpieza e ingeniería de características del notebook,
    manejando posibles excepciones de esquema en MongoDB (campos faltantes o tipos mixtos).
    Retorna (df_referencia_con_id, X_limpio_listo_para_escalar).
    """
    df = df_raw.copy()
    df["id_orden_ref"] = df["_id"].astype(str) if "_id" in df.columns else df.index.astype(str)

    if "fecha_orden" in df.columns:
        df["mes_orden"] = pd.to_datetime(df["fecha_orden"], errors="coerce").dt.month
    else:
        df["mes_orden"] = np.nan

    if "items" in df.columns:
        df["cantidad_items"] = df["items"].apply(
            lambda x: len(x) if isinstance(x, (list, tuple)) else np.nan
        )
    else:
        df["cantidad_items"] = np.nan

    if "resena" in df.columns:
        df["tiene_resena"] = df["resena"].apply(
            lambda x: 1 if (x is not None and pd.notna(x) and str(x).strip() != "") else 0
        )
    else:
        df["tiene_resena"] = 0

    for col in ["total_orden", "tiempo_entrega_dias"]:
        df[col] = pd.to_numeric(df[col], errors="coerce") if col in df.columns else np.nan

    cols_a_eliminar = [c for c in ["_id", "id_cliente", "estado"] if c in df.columns]
    df_modelo = df.drop(columns=cols_a_eliminar)

    for col in columnas_modelo:
        if col not in df_modelo.columns:
            df_modelo[col] = np.nan

    X = df_modelo[columnas_modelo].copy()

    for col in columnas_modelo:
        mediana_val = medianas.get(col) if medianas else None
        if mediana_val is None or pd.isna(mediana_val):
            mediana_val = X[col].median()
        if pd.isna(mediana_val):
            mediana_val = 0.0
        X[col] = X[col].fillna(mediana_val)

    return df[["id_orden_ref"]].copy(), X


def asignar_etiquetas_negocio(resumen_clusters: pd.DataFrame) -> dict[int, str]:
    """
    Asigna automáticamente una etiqueta descriptiva de negocio a cada clúster
    comparando sus promedios contra la mediana global de los clústeres.
    Esto evita hardcodear IDs (0, 1, 2, 3), ya que KMeans puede permutar etiquetas.
    """
    etiquetas = {}
    med_total = resumen_clusters["total_orden"].median()
    med_entrega = resumen_clusters["tiempo_entrega_dias"].median()
    med_items = resumen_clusters["cantidad_items"].median()

    for cluster_id, row in resumen_clusters.iterrows():
        alto_valor = row["total_orden"] >= med_total
        entrega_lenta = row["tiempo_entrega_dias"] > med_entrega
        alto_volumen = row["cantidad_items"] >= med_items

        if alto_valor and not entrega_lenta:
            etiquetas[cluster_id] = f"Clúster {cluster_id} · VIP Eficiente"
        elif alto_valor and entrega_lenta:
            etiquetas[cluster_id] = f"Clúster {cluster_id} · Alto Valor en Riesgo"
        elif not alto_valor and entrega_lenta:
            etiquetas[cluster_id] = f"Clúster {cluster_id} · Demora Crítica"
        elif alto_volumen:
            etiquetas[cluster_id] = f"Clúster {cluster_id} · Multi-artículo"
        else:
            etiquetas[cluster_id] = f"Clúster {cluster_id} · Compra Rápida"

    return etiquetas


def explicar_desviacion(row: pd.Series, medias: pd.Series, stds: pd.Series) -> str:
    """
    Calcula el puntaje Z (desviaciones estándar respecto a la media) de cada orden
    anómala para generar una explicación legible en lenguaje natural.
    """
    motivos = []
    for col, nombre in [
        ("total_orden", "Monto"),
        ("tiempo_entrega_dias", "Días de entrega"),
        ("cantidad_items", "Cantidad de artículos"),
    ]:
        std_val = stds[col] if stds[col] > 0 else 1.0
        z = (row[col] - medias[col]) / std_val
        if z > 1.8:
            motivos.append(f"{nombre} muy superior al promedio ({row[col]:.1f} vs {medias[col]:.1f})")
        elif z < -1.8:
            motivos.append(f"{nombre} muy inferior al promedio ({row[col]:.1f} vs {medias[col]:.1f})")
    if not motivos:
        motivos.append("Combinación inusual de variables respecto al patrón general")
    return " | ".join(motivos)


# ==============================================================================
# ENCABEZADO EDITORIAL ABIERTO
# ==============================================================================
head_left, head_right = st.columns([4.2, 1], vertical_alignment="bottom")
with head_left:
    st.markdown(
        f"""
        <div class="editorial-eyebrow">
            <span class="live-dot"></span>
            En vivo · {DB_NAME}.{COLLECTION_NAME} · K-Means + Isolation Forest + PCA
        </div>
        <h1 class="editorial-title">Inteligencia Operativa & Segmentación</h1>
        <p class="editorial-lead">
            Exploración no supervisada de órdenes para descubrir perfiles de compra,
            detectar comportamientos atípicos y orientar decisiones logísticas.
        </p>
        """,
        unsafe_allow_html=True,
    )
with head_right:
    if st.button("🔄 Sincronizar", width="stretch", help="Recargar órdenes desde MongoDB Atlas"):
        cargar_datos_mongodb.clear()

st.markdown('<div class="hairline"></div>', unsafe_allow_html=True)

# 1. Cargar artefactos serializados
artefactos = cargar_artefactos()
if artefactos is None:
    st.error(
        f"No se encontró `{MODEL_PATH}`. Ejecuta primero el notebook `Taller_ML_no_supervisado.ipynb`."
    )
    st.stop()

# 2. Cargar datos en vivo desde MongoDB Atlas
with st.spinner("Consultando MongoDB Atlas..."):
    try:
        df_raw = cargar_datos_mongodb()
    except PyMongoError as e:
        st.error(f"Error de conexión con MongoDB Atlas: {e}")
        st.stop()

if df_raw.empty:
    st.warning("La colección `ordenes` está vacía.")
    st.stop()

# 3. Extraer componentes y ejecutar pipeline
scaler = artefactos["scaler"]
kmeans = artefactos["kmeans"]
iso_forest = artefactos["isolation_forest"]
pca = artefactos["pca"]
columnas_modelo = artefactos["columnas_modelo"]
medianas_entrenamiento = artefactos.get("medianas", None)

df_ref, X_limpio = preprocesar_ordenes(df_raw, columnas_modelo, medianas_entrenamiento)
X_scaled = scaler.transform(X_limpio)

df_analisis = pd.concat([df_ref, X_limpio], axis=1)
df_analisis["Cluster"] = kmeans.predict(X_scaled)
df_analisis["Anomalia"] = np.where(iso_forest.predict(X_scaled) == -1, "Atípica", "Normal")
pca_coords = pca.transform(X_scaled)
df_analisis["PCA_1"] = pca_coords[:, 0]
df_analisis["PCA_2"] = pca_coords[:, 1]

resumen_clusters = (
    df_analisis.groupby("Cluster")
    .agg(
        Ordenes=("Cluster", "count"),
        total_orden=("total_orden", "mean"),
        tiempo_entrega_dias=("tiempo_entrega_dias", "mean"),
        cantidad_items=("cantidad_items", "mean"),
        tasa_resenas=("tiene_resena", "mean"),
        pct_anomalias=("Anomalia", lambda s: (s == "Atípica").mean() * 100),
    )
    .round(2)
)
etiquetas_negocio = asignar_etiquetas_negocio(resumen_clusters)
df_analisis["Segmento"] = df_analisis["Cluster"].map(etiquetas_negocio)

# ==============================================================================
# TIRA TIPOGRÁFICA DE KPIs (Sin cajas cerradas)
# ==============================================================================
total_ord = len(df_analisis)
ticket_prom = df_analisis["total_orden"].mean()
entrega_prom = df_analisis["tiempo_entrega_dias"].mean()
n_anomalias = int((df_analisis["Anomalia"] == "Atípica").sum())
pct_anom_global = (n_anomalias / total_ord) * 100

st.markdown(
    f"""
    <div class="kpi-strip">
        <div class="kpi-item" style="--kpi-accent:#0284C7;">
            <div class="kpi-label">Órdenes Analizadas</div>
            <div class="kpi-num">{total_ord:,}</div>
            <div class="kpi-sub">Registros sincronizados</div>
        </div>
        <div class="kpi-item" style="--kpi-accent:#10B981;">
            <div class="kpi-label">Ticket Promedio</div>
            <div class="kpi-num">${ticket_prom:,.2f}</div>
            <div class="kpi-sub">Valor medio por orden</div>
        </div>
        <div class="kpi-item" style="--kpi-accent:#4F46E5;">
            <div class="kpi-label">Entrega Promedio</div>
            <div class="kpi-num">{entrega_prom:.1f} d</div>
            <div class="kpi-sub">Tiempo logístico medio</div>
        </div>
        <div class="kpi-item" style="--kpi-accent:#EF4444;">
            <div class="kpi-label">Órdenes Atípicas</div>
            <div class="kpi-num">{n_anomalias:,}</div>
            <div class="kpi-sub">{pct_anom_global:.1f}% de la muestra</div>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# ==============================================================================
# NAVEGACIÓN PRINCIPAL MODERNA (Segmented Control)
# ==============================================================================
VISTAS = [
    "🗺️ Panorama y Segmentos",
    "🎯 Estrategia Prescriptiva",
    "🚨 Auditoría de Anomalías",
    "⚡ Simulador en Vivo",
]
vista_activa = st.segmented_control(
    "Navegación del sistema",
    options=VISTAS,
    default=VISTAS[0],
    label_visibility="collapsed",
)
if vista_activa is None:
    vista_activa = VISTAS[0]

st.write("")

# ==============================================================================
# VISTA 1: PANORAMA ASIMÉTRICO (70% PCA / 30% Ranking de Segmentos)
# ==============================================================================
if vista_activa == VISTAS[0]:
    col_pca, col_rank = st.columns([2.2, 1], gap="large")

    with col_pca:
        st.markdown('<div class="section-kicker">01 · Proyección Espacial</div>', unsafe_allow_html=True)
        st.markdown('<h2 class="section-heading">Mapa Bidimensional de Clústeres (PCA)</h2>', unsafe_allow_html=True)
        st.markdown(
            '<p class="section-note">Cada punto representa una orden proyectada en 2 componentes principales; las cruces (×) marcan anomalías.</p>',
            unsafe_allow_html=True,
        )

        fig_pca = px.scatter(
            df_analisis,
            x="PCA_1",
            y="PCA_2",
            color="Segmento",
            color_discrete_sequence=SEGMENT_PALETTE,
            symbol="Anomalia",
            symbol_map={"Normal": "circle", "Atípica": "x"},
            hover_data={
                "id_orden_ref": True,
                "total_orden": ":.2f",
                "tiempo_entrega_dias": ":.1f",
                "cantidad_items": True,
                "mes_orden": True,
                "tiene_resena": True,
                "PCA_1": False,
                "PCA_2": False,
            },
            labels={
                "PCA_1": "Componente Principal 1",
                "PCA_2": "Componente Principal 2",
                "Segmento": "Segmento",
                "Anomalia": "Estado",
            },
            height=470,
        )
        fig_pca.update_traces(marker=dict(size=8, opacity=0.82))
        fig_pca.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
            margin=dict(l=0, r=10, t=35, b=10),
        )
        st.plotly_chart(fig_pca, width="stretch")

    with col_rank:
        st.markdown('<div class="section-kicker">02 · Distribución</div>', unsafe_allow_html=True)
        st.markdown('<h2 class="section-heading">Peso por Segmento</h2>', unsafe_allow_html=True)
        st.markdown('<p class="section-note">Participación sobre el total de órdenes analizadas.</p>', unsafe_allow_html=True)

        orden_segs = resumen_clusters.sort_values("Ordenes", ascending=False)
        for idx, (cid, row) in enumerate(orden_segs.iterrows()):
            pct = (row["Ordenes"] / total_ord) * 100
            color_bar = SEGMENT_PALETTE[idx % len(SEGMENT_PALETTE)]
            st.markdown(
                f"""
                <div class="seg-row">
                    <div class="seg-name">
                        <span>{etiquetas_negocio[cid]}</span>
                        <span>{pct:.1f}%</span>
                    </div>
                    <div class="seg-meta">
                        {int(row['Ordenes']):,} órd. · ${row['total_orden']:,.0f} · {row['tiempo_entrega_dias']:.1f}d
                    </div>
                    <div class="seg-bar-bg">
                        <div class="seg-bar-fill" style="width:{pct:.1f}%; background:{color_bar};"></div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.markdown('<div class="hairline"></div>', unsafe_allow_html=True)
    st.markdown('<div class="section-kicker">03 · Comparativa Numérica</div>', unsafe_allow_html=True)
    st.markdown('<h2 class="section-heading">Perfiles Promedio por Clúster</h2>', unsafe_allow_html=True)

    tabla_mostrar = resumen_clusters.copy()
    tabla_mostrar.insert(0, "Segmento de Negocio", [etiquetas_negocio[c] for c in tabla_mostrar.index])
    tabla_mostrar["tasa_resenas_pct"] = (tabla_mostrar["tasa_resenas"] * 100).round(1)
    tabla_mostrar = tabla_mostrar.drop(columns=["tasa_resenas"])

    st.dataframe(
        tabla_mostrar,
        width="stretch",
        hide_index=True,
        column_config={
            "Segmento de Negocio": st.column_config.TextColumn("Segmento de Negocio"),
            "Ordenes": st.column_config.NumberColumn("Órdenes", format="%d"),
            "total_orden": st.column_config.NumberColumn("Ticket Promedio", format="$%.2f"),
            "tiempo_entrega_dias": st.column_config.NumberColumn("Entrega Promedio", format="%.1f días"),
            "cantidad_items": st.column_config.NumberColumn("Artículos Prom.", format="%.1f"),
            "tasa_resenas_pct": st.column_config.ProgressColumn(
                "Tasa de Reseñas", format="%.1f%%", min_value=0.0, max_value=100.0
            ),
            "pct_anomalias": st.column_config.ProgressColumn(
                "% Anomalías", format="%.1f%%", min_value=0.0, max_value=100.0
            ),
        },
    )

# ==============================================================================
# VISTA 2: ESTRATEGIA PRESCRIPTIVA
# ==============================================================================
elif vista_activa == VISTAS[1]:
    st.markdown('<div class="section-kicker">Diagnóstico por Segmento</div>', unsafe_allow_html=True)
    st.markdown('<h2 class="section-heading">Motor de Estrategia Prescriptiva</h2>', unsafe_allow_html=True)
    st.markdown(
        '<p class="section-note">Selecciona un segmento para contrastar su desempeño frente al promedio global y revisar acciones sugeridas.</p>',
        unsafe_allow_html=True,
    )

    cluster_sel = st.pills(
        "Segmento",
        options=list(etiquetas_negocio.keys()),
        default=list(etiquetas_negocio.keys())[0],
        format_func=lambda c: etiquetas_negocio[c],
        label_visibility="collapsed",
    )
    if cluster_sel is None:
        cluster_sel = list(etiquetas_negocio.keys())[0]

    perfil = resumen_clusters.loc[cluster_sel]
    global_avg = df_analisis[["total_orden", "tiempo_entrega_dias", "cantidad_items", "tiene_resena"]].mean()

    st.write("")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Ticket Promedio", f"${perfil['total_orden']:,.2f}", f"{perfil['total_orden'] - global_avg['total_orden']:+.2f} vs global")
    c2.metric(
        "Tiempo de Entrega",
        f"{perfil['tiempo_entrega_dias']:.1f} días",
        f"{perfil['tiempo_entrega_dias'] - global_avg['tiempo_entrega_dias']:+.1f} d vs global",
        delta_color="inverse",
    )
    c3.metric("Artículos por Orden", f"{perfil['cantidad_items']:.1f}", f"{perfil['cantidad_items'] - global_avg['cantidad_items']:+.1f} vs global")
    c4.metric(
        "Tasa de Reseñas",
        f"{perfil['tasa_resenas'] * 100:.1f}%",
        f"{(perfil['tasa_resenas'] - global_avg['tiene_resena']) * 100:+.1f}% vs global",
    )

    st.markdown('<div class="hairline"></div>', unsafe_allow_html=True)
    rec1, rec2 = st.columns(2, gap="large")

    with rec1:
        if perfil["total_orden"] >= global_avg["total_orden"]:
            st.markdown(
                """
                <div class="callout-line" style="--c-color:#10B981; --c-bg:rgba(16, 185, 129, 0.08);">
                    <div class="callout-title">Estrategia Comercial · Alto Valor</div>
                    <p class="callout-body">Implementar programa de fidelización VIP, despacho prioritario y acceso anticipado a lanzamientos de catálogo.</p>
                </div>
                """,
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                """
                <div class="callout-line" style="--c-color:#0284C7; --c-bg:rgba(2, 132, 199, 0.08);">
                    <div class="callout-title">Estrategia Comercial · Expansión de Ticket</div>
                    <p class="callout-body">Activar recomendaciones de venta cruzada y paquetes promocionales por volumen para elevar el valor por orden.</p>
                </div>
                """,
                unsafe_allow_html=True,
            )

    with rec2:
        if perfil["tiempo_entrega_dias"] > global_avg["tiempo_entrega_dias"]:
            st.markdown(
                """
                <div class="callout-line" style="--c-color:#F59E0B; --c-bg:rgba(245, 158, 11, 0.09);">
                    <div class="callout-title">Plan de Choque Logístico</div>
                    <p class="callout-body">Auditar transportadoras asignadas, optimizar rutas de última milla y enviar notificaciones proactivas ante retrasos.</p>
                </div>
                """,
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                """
                <div class="callout-line" style="--c-color:#4F46E5; --c-bg:rgba(79, 70, 229, 0.08);">
                    <div class="callout-title">Desempeño Logístico Óptimo</div>
                    <p class="callout-body">Mantener los acuerdos actuales de despacho y destacar la velocidad de entrega como diferencial en campañas.</p>
                </div>
                """,
                unsafe_allow_html=True,
            )

# ==============================================================================
# VISTA 3: AUDITORÍA DE ANOMALÍAS OPERATIVAS (Con filtros en Popover limpio)
# ==============================================================================
elif vista_activa == VISTAS[2]:
    df_anom = df_analisis[df_analisis["Anomalia"] == "Atípica"].copy()
    if df_anom.empty:
        st.info("No se detectaron órdenes atípicas en la muestra actual.")
    else:
        medias_glob = df_analisis[["total_orden", "tiempo_entrega_dias", "cantidad_items"]].mean()
        stds_glob = df_analisis[["total_orden", "tiempo_entrega_dias", "cantidad_items"]].std()
        df_anom["Motivo_Desviacion"] = df_anom.apply(
            lambda r: explicar_desviacion(r, medias_glob, stds_glob), axis=1
        )

        min_m, max_m = float(df_anom["total_orden"].min()), float(df_anom["total_orden"].max())
        max_m_safe = max_m if max_m > min_m else min_m + 1.0
        min_d, max_d = float(df_anom["tiempo_entrega_dias"].min()), float(df_anom["tiempo_entrega_dias"].max())
        max_d_safe = max_d if max_d > min_d else min_d + 1.0

        top_a, top_b = st.columns([3.5, 1], vertical_alignment="bottom")
        with top_a:
            st.markdown('<div class="section-kicker">Detección Isolation Forest</div>', unsafe_allow_html=True)
            st.markdown('<h2 class="section-heading">Auditoría de Órdenes Atípicas</h2>', unsafe_allow_html=True)
        with top_b:
            with st.popover("🎛️ Filtrar rango", width="stretch"):
                rango_monto = st.slider(
                    "Monto de la orden (USD):",
                    min_value=min_m,
                    max_value=max_m_safe,
                    value=(min_m, max_m_safe),
                )
                rango_dias = st.slider(
                    "Días de entrega:",
                    min_value=min_d,
                    max_value=max_d_safe,
                    value=(min_d, max_d_safe),
                )

        df_anom_filt = df_anom[
            (df_anom["total_orden"].between(rango_monto[0], rango_monto[1]))
            & (df_anom["tiempo_entrega_dias"].between(rango_dias[0], rango_dias[1]))
        ]
        st.caption(
            f"Mostrando **{len(df_anom_filt)}** de **{len(df_anom)}** órdenes atípicas · "
            f"Rango: ${rango_monto[0]:,.0f}–${rango_monto[1]:,.0f} USD · {rango_dias[0]:.0f}–{rango_dias[1]:.0f} días."
        )

        fig_anom = px.scatter(
            df_analisis,
            x="tiempo_entrega_dias",
            y="total_orden",
            color="Anomalia",
            color_discrete_map={"Normal": "rgba(148, 163, 184, 0.55)", "Atípica": "#EF4444"},
            hover_data=["id_orden_ref", "cantidad_items", "Segmento"],
            labels={
                "tiempo_entrega_dias": "Días de entrega",
                "total_orden": "Monto de la orden (USD)",
                "Anomalia": "Estado",
            },
            height=380,
        )
        fig_anom.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
            margin=dict(l=0, r=10, t=25, b=10),
        )
        st.plotly_chart(fig_anom, width="stretch")

        st.markdown('<div class="hairline"></div>', unsafe_allow_html=True)
        st.dataframe(
            df_anom_filt[["id_orden_ref", "Segmento", "total_orden", "tiempo_entrega_dias", "cantidad_items", "mes_orden", "Motivo_Desviacion"]],
            width="stretch",
            hide_index=True,
            column_config={
                "id_orden_ref": st.column_config.TextColumn("ID Orden"),
                "Segmento": st.column_config.TextColumn("Segmento"),
                "total_orden": st.column_config.NumberColumn("Monto", format="$%.2f"),
                "tiempo_entrega_dias": st.column_config.NumberColumn("Entrega", format="%d días"),
                "cantidad_items": st.column_config.NumberColumn("Artículos", format="%d"),
                "mes_orden": st.column_config.NumberColumn("Mes", format="%d"),
                "Motivo_Desviacion": st.column_config.TextColumn("Motivo de Desviación"),
            },
        )

# ==============================================================================
# VISTA 4: SIMULADOR EN VIVO (Contraste figura-fondo: formulario abierto vs panel oscuro)
# ==============================================================================
else:
    st.markdown('<div class="section-kicker">Inferencia en Tiempo Real</div>', unsafe_allow_html=True)
    st.markdown('<h2 class="section-heading">Simulador de Nuevas Órdenes</h2>', unsafe_allow_html=True)
    st.markdown(
        '<p class="section-note">Ajusta los parámetros de entrada para asignar segmento y validar si la orden presenta un patrón anómalo.</p>',
        unsafe_allow_html=True,
    )

    col_sim_form, col_sim_res = st.columns([1.1, 1], gap="large")

    with col_sim_form:
        c_m, c_i = st.columns(2)
        with c_m:
            total_in = st.number_input(
                "Total de la orden (USD)",
                value=150.0,
                step=25.0,
                format="%.2f",
                help="Monto válido entre $0.00 y $50,000.00 USD.",
            )
        with c_i:
            items_in = st.number_input(
                "Cantidad de artículos",
                value=2,
                step=1,
                help="Número entero de artículos entre 1 y 100.",
            )

        entrega_in = st.slider("Tiempo estimado de entrega (días)", min_value=0, max_value=30, value=4, step=1)

        c_mes, c_res = st.columns([1.2, 1])
        with c_mes:
            mes_in = st.selectbox(
                "Mes de la orden",
                options=list(MONTH_OPTIONS.keys()),
                index=5,
                format_func=lambda m: f"{MONTH_OPTIONS[m]} ({m})",
            )
        with c_res:
            st.write("")
            st.write("")
            resena_in = st.toggle("¿El cliente dejó reseña?", value=True)

        sim_errors = []
        if total_in < 0 or total_in > 50000:
            sim_errors.append("El total de la orden debe estar entre $0.00 y $50,000.00 USD.")
        if items_in < 1 or items_in > 100:
            sim_errors.append("La cantidad de artículos debe estar entre 1 y 100.")
        for err in sim_errors:
            st.error(err)

    with col_sim_res:
        if sim_errors:
            st.warning("Corrige los valores ingresados para evaluar la orden.")
        else:
            datos_nuevo = pd.DataFrame([{
                "total_orden": float(total_in),
                "tiempo_entrega_dias": float(entrega_in),
                "cantidad_items": int(items_in),
                "mes_orden": int(mes_in),
                "tiene_resena": 1 if resena_in else 0,
            }])[columnas_modelo]

            datos_scaled = scaler.transform(datos_nuevo)
            cluster_pred = int(kmeans.predict(datos_scaled)[0])
            anom_pred = int(iso_forest.predict(datos_scaled)[0])
            segmento_txt = etiquetas_negocio.get(cluster_pred, f"Clúster {cluster_pred}")

            if anom_pred == -1:
                badge_bg = "rgba(239, 68, 68, 0.22)"
                badge_fg = "#FCA5A5"
                badge_txt = "🚨 Anomalía detectada (Atípica)"
                protocolo = (
                    "Protocolo operativo: retener despacho automático, validar facturación "
                    "o posible fraude y confirmar disponibilidad logística."
                )
            else:
                badge_bg = "rgba(16, 185, 129, 0.22)"
                badge_fg = "#6EE7B7"
                badge_txt = "✅ Comportamiento normal"
                protocolo = (
                    "Protocolo operativo: procesar por el flujo estándar correspondiente "
                    "al segmento asignado."
                )

            st.markdown(
                f"""
                <div class="focal-panel">
                    <div class="focal-eyebrow">Diagnóstico del Pipeline</div>
                    <h3 class="focal-title">{segmento_txt}</h3>
                    <span class="focal-badge" style="background:{badge_bg}; color:{badge_fg};">
                        {badge_txt}
                    </span>
                    <p class="focal-protocol">{protocolo}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )
