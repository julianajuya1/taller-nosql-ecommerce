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
    page_title="DSS Comercio Electrónico | ML No Supervisado",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# Cadena de conexión y nombres de recursos en MongoDB Atlas
MONGO_URI = "mongodb+srv://estudiante_taller:claseIA@cluster0.wrt7oj0.mongodb.net/"
DB_NAME = "ecommerce_taller"
COLLECTION_NAME = "ordenes"
MODEL_PATH = "modelo_no_supervisado.joblib"

MONTH_OPTIONS = {
    1: "Enero (1)",
    2: "Febrero (2)",
    3: "Marzo (3)",
    4: "Abril (4)",
    5: "Mayo (5)",
    6: "Junio (6)",
    7: "Julio (7)",
    8: "Agosto (8)",
    9: "Septiembre (9)",
    10: "Octubre (10)",
    11: "Noviembre (11)",
    12: "Diciembre (12)",
}

SEGMENT_PALETTE = ["#0284C7", "#4F46E5", "#10B981", "#F59E0B", "#8B5CF6"]

# ==============================================================================
# ESTILOS CSS (Teoría del color 60-30-10, jerarquía visual y responsividad)
# ==============================================================================
st.markdown(
    """
    <style>
        .block-container {
            padding-top: 1.8rem;
            padding-bottom: 2.5rem;
            max-width: 1260px;
        }
        .hero-dss {
            background: linear-gradient(135deg, #0F172A 0%, #1E1B4B 50%, #0284C7 100%);
            color: #FFFFFF;
            padding: 1.65rem 2rem;
            border-radius: 16px;
            margin-bottom: 1.25rem;
            box-shadow: 0 12px 28px -8px rgba(2, 132, 199, 0.3);
        }
        .hero-badge {
            display: inline-block;
            background: rgba(255, 255, 255, 0.14);
            border: 1px solid rgba(255, 255, 255, 0.26);
            color: #E0F2FE;
            font-size: 0.76rem;
            font-weight: 600;
            letter-spacing: 0.05em;
            text-transform: uppercase;
            padding: 0.25rem 0.75rem;
            border-radius: 999px;
            margin-bottom: 0.6rem;
        }
        .hero-title {
            font-size: clamp(1.35rem, 2.5vw, 1.85rem);
            font-weight: 700;
            margin: 0 0 0.35rem 0;
            line-height: 1.2;
            color: #FFFFFF;
        }
        .hero-subtitle {
            font-size: 0.96rem;
            margin: 0;
            color: #BAE6FD;
            line-height: 1.45;
        }
        .status-card {
            padding: 1.2rem 1.35rem;
            border-radius: 12px;
            border-left: 6px solid;
            margin-bottom: 0.9rem;
        }
        .status-label {
            font-size: 0.76rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.06em;
            margin-bottom: 0.2rem;
            opacity: 0.85;
        }
        .status-value {
            font-size: clamp(1.1rem, 1.8vw, 1.35rem);
            font-weight: 800;
            line-height: 1.25;
            margin: 0;
        }
        @media (max-width: 768px) {
            .hero-dss { padding: 1.25rem 1.2rem; }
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

    # 1. Extraer mes_orden desde fecha_orden (si falla el parseo, queda NaN)
    if "fecha_orden" in df.columns:
        df["mes_orden"] = pd.to_datetime(df["fecha_orden"], errors="coerce").dt.month
    else:
        df["mes_orden"] = np.nan

    # 2. Calcular cantidad_items desde la longitud de la lista 'items'
    if "items" in df.columns:
        df["cantidad_items"] = df["items"].apply(
            lambda x: len(x) if isinstance(x, (list, tuple)) else np.nan
        )
    else:
        df["cantidad_items"] = np.nan

    # 3. Crear bandera binaria tiene_resena (1 si hay texto válido, 0 si es nulo o vacío)
    if "resena" in df.columns:
        df["tiene_resena"] = df["resena"].apply(
            lambda x: 1 if (x is not None and pd.notna(x) and str(x).strip() != "") else 0
        )
    else:
        df["tiene_resena"] = 0

    # 4. Asegurar que las métricas numéricas clave sean float/int válidas
    for col in ["total_orden", "tiempo_entrega_dias"]:
        df[col] = pd.to_numeric(df[col], errors="coerce") if col in df.columns else np.nan

    # Eliminar columnas identificadoras o de estado (aprendizaje no supervisado)
    cols_a_eliminar = [c for c in ["_id", "id_cliente", "estado"] if c in df.columns]
    df_modelo = df.drop(columns=cols_a_eliminar)

    for col in columnas_modelo:
        if col not in df_modelo.columns:
            df_modelo[col] = np.nan

    X = df_modelo[columnas_modelo].copy()

    # Imputar valores nulos usando las medianas aprendidas en el entrenamiento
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
            etiquetas[cluster_id] = f"Clúster {cluster_id}: VIP / Alto Valor Eficiente"
        elif alto_valor and entrega_lenta:
            etiquetas[cluster_id] = f"Clúster {cluster_id}: Alto Valor con Riesgo Logístico"
        elif not alto_valor and entrega_lenta:
            etiquetas[cluster_id] = f"Clúster {cluster_id}: Logística Crítica / Demora Alta"
        elif alto_volumen:
            etiquetas[cluster_id] = f"Clúster {cluster_id}: Volumen Estándar / Multi-artículo"
        else:
            etiquetas[cluster_id] = f"Clúster {cluster_id}: Ticket Bajo / Compra Rápida"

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
# INTERFAZ PRINCIPAL Y EJECUCIÓN DEL PIPELINE EN VIVO
# ==============================================================================
st.markdown(
    """
    <div class="hero-dss">
        <div class="hero-badge">K-Means • Isolation Forest • PCA • MongoDB Atlas</div>
        <h1 class="hero-title">📊 Sistema de Soporte a la Toma de Decisiones (DSS)</h1>
        <p class="hero-subtitle">
            Segmentación comercial y detección de anomalías operativas en tiempo real sobre la colección
            <strong>ecommerce_taller.ordenes</strong>.
        </p>
    </div>
    """,
    unsafe_allow_html=True,
)

# 1. Cargar artefactos serializados
artefactos = cargar_artefactos()
if artefactos is None:
    st.error(
        f"No se encontró `{MODEL_PATH}`. Ejecuta primero el notebook `Taller_ML_no_supervisado.ipynb`."
    )
    st.stop()

# 2. Barra de estado y recarga manual desde MongoDB
bar_info, bar_btn = st.columns([4, 1])
with bar_btn:
    if st.button("🔄 Actualizar datos", width="stretch"):
        cargar_datos_mongodb.clear()

with st.spinner("Sincronizando órdenes desde MongoDB Atlas..."):
    try:
        df_raw = cargar_datos_mongodb()
    except PyMongoError as e:
        st.error(f"Error de conexión con MongoDB Atlas: {e}")
        st.stop()

if df_raw.empty:
    st.warning("La colección `ordenes` está vacía.")
    st.stop()

with bar_info:
    st.caption(f"🟢 Conectado a MongoDB Atlas (`{DB_NAME}.{COLLECTION_NAME}`) • Caché automático cada 5 min")

# 3. Extraer componentes del pipeline entrenado
scaler = artefactos["scaler"]
kmeans = artefactos["kmeans"]
iso_forest = artefactos["isolation_forest"]
pca = artefactos["pca"]
columnas_modelo = artefactos["columnas_modelo"]
medianas_entrenamiento = artefactos.get("medianas", None)

# 4. Preprocesar datos en vivo y aplicar transformaciones (solo .transform / .predict)
df_ref, X_limpio = preprocesar_ordenes(df_raw, columnas_modelo, medianas_entrenamiento)
X_scaled = scaler.transform(X_limpio)

# 5. Generar predicciones y coordenadas PCA
df_analisis = pd.concat([df_ref, X_limpio], axis=1)
df_analisis["Cluster"] = kmeans.predict(X_scaled)
df_analisis["Anomalia"] = np.where(iso_forest.predict(X_scaled) == -1, "Atípica", "Normal")
pca_coords = pca.transform(X_scaled)
df_analisis["PCA_1"] = pca_coords[:, 0]
df_analisis["PCA_2"] = pca_coords[:, 1]

# 6. Calcular tabla resumen de perfiles reales por clúster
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

# 7. KPIs ejecutivos en tarjetas con borde
n_anomalias = int((df_analisis["Anomalia"] == "Atípica").sum())
pct_anom_global = (n_anomalias / len(df_analisis)) * 100

k1, k2, k3, k4 = st.columns(4)
with k1:
    with st.container(border=True):
        st.metric("Órdenes Analizadas", f"{len(df_analisis):,}")
with k2:
    with st.container(border=True):
        st.metric("Ticket Promedio", f"${df_analisis['total_orden'].mean():,.2f}")
with k3:
    with st.container(border=True):
        st.metric("Entrega Promedio", f"{df_analisis['tiempo_entrega_dias'].mean():.1f} días")
with k4:
    with st.container(border=True):
        st.metric(
            "Órdenes Atípicas",
            f"{n_anomalias:,}",
            f"{pct_anom_global:.1f}% del total",
            delta_color="inverse",
        )

st.write("")

# ==============================================================================
# PESTAÑAS DEL DSS
# ==============================================================================
tab1, tab2, tab3, tab4 = st.tabs(
    [
        "🗺️ Segmentación y Perfiles",
        "🎯 Estrategia Prescriptiva",
        "🚨 Auditoría de Anomalías",
        "⚡ Simulador en Tiempo Real",
    ]
)

# --- PESTAÑA 1: MAPA PCA Y TABLA DE PERFILES ---
with tab1:
    with st.container(border=True):
        st.subheader("Mapa Bidimensional (PCA) de Segmentos y Anomalías")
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
                "PCA_1": "Componente Principal 1 (PCA 1)",
                "PCA_2": "Componente Principal 2 (PCA 2)",
                "Segmento": "Segmento de negocio",
                "Anomalia": "Estado",
            },
            height=480,
        )
        fig_pca.update_traces(marker=dict(size=8, opacity=0.82))
        fig_pca.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
            margin=dict(l=10, r=10, t=40, b=10),
        )
        st.plotly_chart(fig_pca, width="stretch")

    with st.container(border=True):
        st.subheader("Perfiles Promedio por Clúster")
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
                    "Tasa de Reseñas",
                    format="%.1f%%",
                    min_value=0.0,
                    max_value=100.0,
                ),
                "pct_anomalias": st.column_config.ProgressColumn(
                    "% Anomalías",
                    format="%.1f%%",
                    min_value=0.0,
                    max_value=100.0,
                ),
            },
        )

# --- PESTAÑA 2: MOTOR DE ESTRATEGIA PRESCRIPTIVA ---
with tab2:
    with st.container(border=True):
        st.subheader("Diagnóstico y Plan de Acción por Segmento")
        cluster_sel = st.selectbox(
            "Selecciona el segmento a diagnosticar:",
            options=list(etiquetas_negocio.keys()),
            format_func=lambda c: etiquetas_negocio[c],
        )
        perfil = resumen_clusters.loc[cluster_sel]
        global_avg = df_analisis[["total_orden", "tiempo_entrega_dias", "cantidad_items", "tiene_resena"]].mean()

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

        st.divider()
        st.markdown("#### Recomendaciones Accionables")
        rec1, rec2 = st.columns(2)
        with rec1:
            if perfil["total_orden"] >= global_avg["total_orden"]:
                st.success("**Estrategia Comercial (Alto Valor):** Programa de fidelización VIP, envío prioritario y acceso anticipado a lanzamientos.")
            else:
                st.info("**Estrategia Comercial (Crecimiento de Ticket):** Venta cruzada y paquetes promocionales por volumen.")
        with rec2:
            if perfil["tiempo_entrega_dias"] > global_avg["tiempo_entrega_dias"]:
                st.warning("**Plan de Choque Logístico:** Auditar transportadoras, optimizar última milla y activar alertas proactivas al cliente.")
            else:
                st.success("**Desempeño Logístico Óptimo:** Mantener acuerdos actuales de despacho y destacar rapidez en campañas.")

# --- PESTAÑA 3: AUDITORÍA DE ANOMALÍAS OPERATIVAS ---
with tab3:
    st.subheader("Alerta Temprana: Órdenes Atípicas (Isolation Forest)")
    df_anom = df_analisis[df_analisis["Anomalia"] == "Atípica"].copy()
    if df_anom.empty:
        st.info("No se detectaron órdenes atípicas en la muestra actual.")
    else:
        medias_glob = df_analisis[["total_orden", "tiempo_entrega_dias", "cantidad_items"]].mean()
        stds_glob = df_analisis[["total_orden", "tiempo_entrega_dias", "cantidad_items"]].std()
        df_anom["Motivo_Desviacion"] = df_anom.apply(
            lambda r: explicar_desviacion(r, medias_glob, stds_glob), axis=1
        )

        with st.container(border=True):
            f1, f2 = st.columns(2)
            min_m, max_m = float(df_anom["total_orden"].min()), float(df_anom["total_orden"].max())
            rango_monto = f1.slider(
                "Filtrar por monto (USD):",
                min_value=min_m,
                max_value=max_m if max_m > min_m else min_m + 1.0,
                value=(min_m, max_m if max_m > min_m else min_m + 1.0),
            )
            min_d, max_d = float(df_anom["tiempo_entrega_dias"].min()), float(df_anom["tiempo_entrega_dias"].max())
            rango_dias = f2.slider(
                "Filtrar por días de entrega:",
                min_value=min_d,
                max_value=max_d if max_d > min_d else min_d + 1.0,
                value=(min_d, max_d if max_d > min_d else min_d + 1.0),
            )

            df_anom_filt = df_anom[
                (df_anom["total_orden"].between(rango_monto[0], rango_monto[1]))
                & (df_anom["tiempo_entrega_dias"].between(rango_dias[0], rango_dias[1]))
            ]
            st.caption(f"Mostrando **{len(df_anom_filt)}** de **{len(df_anom)}** órdenes atípicas detectadas.")

            fig_anom = px.scatter(
                df_analisis,
                x="tiempo_entrega_dias",
                y="total_orden",
                color="Anomalia",
                color_discrete_map={"Normal": "#94A3B8", "Atípica": "#EF4444"},
                hover_data=["id_orden_ref", "cantidad_items", "Segmento"],
                labels={
                    "tiempo_entrega_dias": "Días de entrega",
                    "total_orden": "Monto de la orden (USD)",
                    "Anomalia": "Estado",
                },
                height=400,
            )
            fig_anom.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
                margin=dict(l=10, r=10, t=30, b=10),
            )
            st.plotly_chart(fig_anom, width="stretch")

        with st.container(border=True):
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

# --- PESTAÑA 4: CLASIFICADOR EN TIEMPO REAL ---
with tab4:
    st.subheader("Simulador y Clasificador de Nuevas Órdenes")
    col_sim_form, col_sim_res = st.columns([1.05, 1.15], gap="large")

    with col_sim_form:
        with st.container(border=True):
            st.markdown("#### Parámetros de la Orden")
            c_m, c_i = st.columns(2)
            with c_m:
                total_in = st.number_input(
                    "Total de la orden (USD)",
                    value=150.0,
                    step=25.0,
                    format="%.2f",
                    help="Ingresa un monto válido entre $0.00 y $50,000.00 USD.",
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
                    format_func=lambda m: MONTH_OPTIONS[m],
                )
            with c_res:
                st.write("")
                st.write("")
                resena_in = st.toggle("¿Tiene reseña?", value=True)

            sim_errors = []
            if total_in < 0 or total_in > 50000:
                sim_errors.append("El total de la orden debe estar entre $0.00 y $50,000.00 USD.")
            if items_in < 1 or items_in > 100:
                sim_errors.append("La cantidad de artículos debe estar entre 1 y 100.")
            for err in sim_errors:
                st.error(err)

    with col_sim_res:
        with st.container(border=True):
            st.markdown("#### Diagnóstico en Tiempo Real")
            if sim_errors:
                st.warning("Corrige los valores ingresados en el panel izquierdo para evaluar la orden.")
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

                st.markdown(
                    f"""
                    <div class="status-card" style="background:rgba(79, 70, 229, 0.11); border-left-color:#4F46E5;">
                        <div class="status-label" style="color:#4F46E5;">Segmento Asignado (K-Means)</div>
                        <p class="status-value" style="color:#4F46E5;">🎯 {segmento_txt}</p>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                if anom_pred == -1:
                    st.markdown(
                        """
                        <div class="status-card" style="background:rgba(239, 68, 68, 0.12); border-left-color:#EF4444;">
                            <div class="status-label" style="color:#EF4444;">Detección de Anomalía (Isolation Forest)</div>
                            <p class="status-value" style="color:#EF4444;">🚨 ATÍPICA (Requiere revisión)</p>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                    st.warning(
                        "**Protocolo Operativo:** Retener despacho automático, validar facturación o posible fraude y confirmar disponibilidad logística."
                    )
                else:
                    st.markdown(
                        """
                        <div class="status-card" style="background:rgba(16, 185, 129, 0.12); border-left-color:#10B981;">
                            <div class="status-label" style="color:#10B981;">Detección de Anomalía (Isolation Forest)</div>
                            <p class="status-value" style="color:#10B981;">✅ NORMAL (Flujo estándar)</p>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                    st.success(
                        "**Protocolo Operativo:** Procesar por el flujo estándar correspondiente al segmento asignado."
                    )
