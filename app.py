import altair as alt
import joblib
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title='Predictor de Órdenes | Comercio Electrónico',
    page_icon='🛒',
    layout='wide',
    initial_sidebar_state='collapsed',
)

# ============================================================================
# ESTILOS CSS (Teoría del color 60-30-10, jerarquía visual y responsividad)
# ============================================================================
st.markdown(
    """
    <style>
        .block-container {
            padding-top: 2rem;
            padding-bottom: 2.5rem;
            max-width: 1200px;
        }
        .hero-header {
            background: linear-gradient(135deg, #312E81 0%, #4F46E5 60%, #6366F1 100%);
            color: #FFFFFF;
            padding: 1.6rem 2rem;
            border-radius: 16px;
            margin-bottom: 1.5rem;
            box-shadow: 0 10px 25px -5px rgba(79, 70, 229, 0.25);
        }
        .hero-badge {
            display: inline-block;
            background: rgba(255, 255, 255, 0.16);
            border: 1px solid rgba(255, 255, 255, 0.28);
            color: #EEF2FF;
            font-size: 0.78rem;
            font-weight: 600;
            letter-spacing: 0.04em;
            text-transform: uppercase;
            padding: 0.25rem 0.7rem;
            border-radius: 999px;
            margin-bottom: 0.65rem;
        }
        .hero-title {
            font-size: clamp(1.4rem, 2.5vw, 1.85rem);
            font-weight: 700;
            margin: 0 0 0.35rem 0;
            line-height: 1.2;
            color: #FFFFFF;
        }
        .hero-subtitle {
            font-size: 0.98rem;
            margin: 0;
            color: #E0E7FF;
            line-height: 1.45;
        }
        .section-label {
            font-size: 0.8rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.06em;
            color: #6366F1;
            margin-top: 0.4rem;
            margin-bottom: 0.5rem;
        }
        .result-card {
            padding: 1.4rem 1.6rem;
            border-radius: 14px;
            border-left: 6px solid;
            margin-bottom: 1.1rem;
        }
        .result-title {
            font-size: 0.82rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.06em;
            margin-bottom: 0.25rem;
            opacity: 0.85;
        }
        .result-value {
            font-size: clamp(1.35rem, 2.2vw, 1.85rem);
            font-weight: 800;
            line-height: 1.2;
            margin-bottom: 0.35rem;
            word-break: break-word;
        }
        .result-desc {
            font-size: 0.92rem;
            margin: 0;
            opacity: 0.92;
        }
        @media (max-width: 768px) {
            .hero-header { padding: 1.2rem 1.25rem; }
        }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_resource
def load_model_artifact(path: str = 'modelo_taller.joblib'):
    return joblib.load(path)


artifact = load_model_artifact()
model = artifact['model']
scaler = artifact['scaler']
encoder_columns = list(artifact['encoder_columns'])
target_column = artifact['target_column']
feature_columns = [c for c in encoder_columns if c != target_column]

MODEL_DISPLAY_NAMES = {
    'LogisticRegression': 'Regresión Logística',
    'RandomForestClassifier': 'Bosque Aleatorio',
    'GradientBoostingClassifier': 'Gradient Boosting',
}
model_label = MODEL_DISPLAY_NAMES.get(type(model).__name__, type(model).__name__)

# ============================================================================
# MAPEOS DE DOMINIO EN ESPAÑOL (UX amigable sobre columnas One-Hot)
# ============================================================================
MONTH_OPTIONS = {
    1: 'Enero (1)',
    2: 'Febrero (2)',
    3: 'Marzo (3)',
    4: 'Abril (4)',
    5: 'Mayo (5)',
    6: 'Junio (6)',
    7: 'Julio (7)',
    8: 'Agosto (8)',
    9: 'Septiembre (9)',
    10: 'Octubre (10)',
    11: 'Noviembre (11)',
    12: 'Diciembre (12)',
}

CHANNEL_OPTIONS = {
    'Tienda en línea (Web)': 'canal_venta_Web',
    'Tienda física (Sucursal)': 'canal_venta_Store',
    'Otro canal (Aplicación / Base)': None,
}

PAYMENT_OPTIONS = {
    'Tarjeta (Estándar)': 'metodo_pago_Tarjeta',
    'Tarjeta de Crédito (TC)': 'metodo_pago_TC',
    'Tarjeta de Crédito (Registro web)': 'metodo_pago_tarjeta_credito',
    'PSE (Estándar)': 'metodo_pago_PSE',
    'PSE (Registro alternativo)': 'metodo_pago_pse',
    'Otro método (Efectivo / Base)': None,
}

STATUS_THEME = {
    'Entregada': {
        'icon': '✅',
        'color': '#10B981',
        'bg': 'rgba(16, 185, 129, 0.12)',
        'desc': 'Alta probabilidad de entrega exitosa sin incidencias.',
    },
    'Devuelta': {
        'icon': '↩️',
        'color': '#F59E0B',
        'bg': 'rgba(245, 158, 11, 0.13)',
        'desc': 'Riesgo moderado de devolución; conviene revisar tiempos o reseña.',
    },
    'Cancelada': {
        'icon': '⚠️',
        'color': '#EF4444',
        'bg': 'rgba(239, 68, 68, 0.12)',
        'desc': 'Alerta de posible cancelación antes de completar el despacho.',
    },
}

PRESETS = {
    'Entrega rápida en línea': {
        'tiempo_entrega_dias': 3,
        'total_orden': 180.0,
        'mes_orden': 6,
        'cantidad_items': 2,
        'tiene_resena': True,
        'canal': 'Tienda en línea (Web)',
        'pago': 'Tarjeta (Estándar)',
    },
    'Demora alta sin reseña': {
        'tiempo_entrega_dias': 18,
        'total_orden': 950.0,
        'mes_orden': 11,
        'cantidad_items': 6,
        'tiene_resena': False,
        'canal': 'Tienda en línea (Web)',
        'pago': 'PSE (Estándar)',
    },
    'Compra en tienda física': {
        'tiempo_entrega_dias': 1,
        'total_orden': 320.0,
        'mes_orden': 3,
        'cantidad_items': 3,
        'tiene_resena': True,
        'canal': 'Tienda física (Sucursal)',
        'pago': 'Tarjeta de Crédito (TC)',
    },
}


def apply_preset(preset_values: dict):
    for key, value in preset_values.items():
        st.session_state[f'input_{key}'] = value


if 'input_tiempo_entrega_dias' not in st.session_state:
    apply_preset(PRESETS['Entrega rápida en línea'])

# ============================================================================
# ENCABEZADO HERO
# ============================================================================
st.markdown(
    f"""
    <div class="hero-header">
        <div class="hero-badge">Modelo: {model_label} • {len(model.classes_)} clases</div>
        <h1 class="hero-title">🛒 Predictor Inteligente de Estado de Órdenes</h1>
        <p class="hero-subtitle">
            Simula las características logísticas y comerciales de una orden en <strong>ecommerce_taller</strong>
            para estimar su estado final y la distribución de probabilidades.
        </p>
    </div>
    """,
    unsafe_allow_html=True,
)

# Barra de escenarios rápidos
st.caption('Escenarios rápidos de prueba:')
preset_cols = st.columns(len(PRESETS))
for idx, (preset_name, preset_vals) in enumerate(PRESETS.items()):
    with preset_cols[idx]:
        if st.button(f'✨ {preset_name}', width='stretch'):
            apply_preset(preset_vals)

st.write('')

# ============================================================================
# DISEÑO RESPONSIVO DE 2 COLUMNAS (Configuración vs. Diagnóstico)
# ============================================================================
col_form, col_result = st.columns([1.05, 1.15], gap='large')

with col_form:
    with st.container(border=True):
        st.subheader('Parámetros de la Orden')

        st.markdown('<div class="section-label">1. Logística y Monto</div>', unsafe_allow_html=True)
        tiempo_entrega = st.slider(
            'Tiempo estimado de entrega (días)',
            min_value=0,
            max_value=30,
            step=1,
            key='input_tiempo_entrega_dias',
            help='Días transcurridos entre la orden y la entrega.',
        )

        c_monto, c_items = st.columns(2)
        with c_monto:
            # Sin min_value/max_value nativos para evitar mensajes en inglés del navegador
            total_orden = st.number_input(
                'Total de la orden (USD)',
                step=25.0,
                format='%.2f',
                key='input_total_orden',
                help='Monto válido entre $0.00 y $50,000.00 USD.',
            )
        with c_items:
            cantidad_items = st.number_input(
                'Cantidad de artículos',
                step=1,
                key='input_cantidad_items',
                help='Número de artículos válido entre 1 y 100.',
            )

        validation_errors = []
        if total_orden < 0 or total_orden > 50000:
            validation_errors.append('El total de la orden debe estar entre $0.00 y $50,000.00 USD.')
        if cantidad_items < 1 or cantidad_items > 100:
            validation_errors.append('La cantidad de artículos debe estar entre 1 y 100.')

        for err_msg in validation_errors:
            st.error(err_msg)

        st.divider()
        st.markdown('<div class="section-label">2. Canal, Pago y Contexto</div>', unsafe_allow_html=True)

        c_canal, c_pago = st.columns(2)
        with c_canal:
            canal_sel = st.selectbox(
                'Canal de venta',
                options=list(CHANNEL_OPTIONS.keys()),
                key='input_canal',
            )
        with c_pago:
            pago_sel = st.selectbox(
                'Método de pago',
                options=list(PAYMENT_OPTIONS.keys()),
                key='input_pago',
            )

        c_mes, c_resena = st.columns([1.2, 1])
        with c_mes:
            mes_orden = st.selectbox(
                'Mes de la orden',
                options=list(MONTH_OPTIONS.keys()),
                format_func=lambda m: MONTH_OPTIONS[m],
                key='input_mes_orden',
            )
        with c_resena:
            st.write('')
            st.write('')
            tiene_resena = st.toggle(
                '¿Tiene reseña?',
                key='input_tiene_resena',
            )

# Construir vector exacto esperado por el modelo
input_data = {col: 0.0 for col in feature_columns}
input_data['tiempo_entrega_dias'] = float(tiempo_entrega)
input_data['total_orden'] = float(total_orden)
input_data['mes_orden'] = float(mes_orden)
input_data['cantidad_items'] = float(cantidad_items)
input_data['tiene_resena'] = 1.0 if tiene_resena else 0.0

canal_col = CHANNEL_OPTIONS[canal_sel]
if canal_col and canal_col in input_data:
    input_data[canal_col] = 1.0

pago_col = PAYMENT_OPTIONS[pago_sel]
if pago_col and pago_col in input_data:
    input_data[pago_col] = 1.0

# Ejecutar predicción reactiva
with col_result:
    with st.container(border=True):
        st.subheader('Resultado de la Predicción')
        if validation_errors:
            st.warning('Corrige los valores ingresados en el panel izquierdo para calcular la predicción.')
        else:
            try:
                df_raw = pd.DataFrame([input_data])[feature_columns]
                df_scaled = df_raw.copy()
                num_cols = list(scaler.feature_names_in_)
                df_scaled[num_cols] = scaler.transform(df_scaled[num_cols])

                pred = model.predict(df_scaled)[0]
                theme = STATUS_THEME.get(
                    pred,
                    {
                        'icon': '📌',
                        'color': '#4F46E5',
                        'bg': 'rgba(79, 70, 229, 0.12)',
                        'desc': 'Estado estimado por el modelo.',
                    },
                )

                probs = model.predict_proba(df_scaled)[0]
                df_probs = (
                    pd.DataFrame({'Estado': model.classes_, 'Probabilidad': probs})
                    .sort_values('Probabilidad', ascending=False)
                    .reset_index(drop=True)
                )
                top_prob = float(df_probs.iloc[0]['Probabilidad'])
                second_prob = float(df_probs.iloc[1]['Probabilidad']) if len(df_probs) > 1 else 0.0
                margin = top_prob - second_prob

                # Tarjeta principal de diagnóstico
                st.markdown(
                    f"""
                    <div class="result-card" style="background:{theme['bg']}; border-left-color:{theme['color']};">
                        <div class="result-title" style="color:{theme['color']};">Estado predicho</div>
                        <div class="result-value" style="color:{theme['color']};">{theme['icon']} {pred} · {top_prob:.1%}</div>
                        <p class="result-desc">{theme['desc']}</p>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                # Métricas por clase
                kpi_cols = st.columns(len(df_probs))
                for idx, row in df_probs.iterrows():
                    est = row['Estado']
                    prob = float(row['Probabilidad'])
                    icon = STATUS_THEME.get(est, {}).get('icon', '•')
                    with kpi_cols[idx]:
                        st.metric(label=f'{icon} {est}', value=f'{prob:.1%}')

                if margin < 0.10:
                    st.caption(
                        f'ℹ️ Margen estrecho (+{margin:.1%} frente a la segunda clase): las probabilidades están muy disputadas.'
                    )
                else:
                    st.caption(
                        f'ℹ️ Margen de decisión de +{margin:.1%} frente a la segunda clase.'
                    )

                # Gráfico Altair con colores semánticos y etiquetas directas
                color_scale = alt.Scale(
                    domain=['Entregada', 'Devuelta', 'Cancelada'],
                    range=['#10B981', '#F59E0B', '#EF4444'],
                )
                base = alt.Chart(df_probs).encode(
                    y=alt.Y('Estado:N', sort='-x', title=None, axis=alt.Axis(labelFontSize=13, labelFontWeight='bold')),
                    x=alt.X('Probabilidad:Q', scale=alt.Scale(domain=[0, 1]), axis=alt.Axis(format='%', title='Probabilidad')),
                )
                bars = base.mark_bar(cornerRadiusEnd=6, height=28).encode(
                    color=alt.Color('Estado:N', scale=color_scale, legend=None),
                    tooltip=[
                        alt.Tooltip('Estado:N', title='Estado'),
                        alt.Tooltip('Probabilidad:Q', title='Probabilidad', format='.2%'),
                    ],
                )
                labels = base.mark_text(align='left', dx=6, fontWeight='bold', fontSize=12).encode(
                    text=alt.Text('Probabilidad:Q', format='.1%'),
                )
                chart = (
                    (bars + labels)
                    .properties(height=165)
                    .configure_view(strokeWidth=0)
                    .configure_axis(gridColor='rgba(148, 163, 184, 0.2)')
                )
                st.altair_chart(chart, width='stretch')

                with st.expander('Ver detalle numérico y vector de entrada'):
                    st.dataframe(
                        df_probs,
                        width='stretch',
                        hide_index=True,
                        column_config={
                            'Estado': st.column_config.TextColumn('Estado'),
                            'Probabilidad': st.column_config.ProgressColumn(
                                'Probabilidad',
                                format='%.2f',
                                min_value=0.0,
                                max_value=1.0,
                            ),
                        },
                    )
                    st.caption('Vector de características enviado al modelo:')
                    st.dataframe(df_raw, width='stretch', hide_index=True)

            except Exception as e:
                st.error(f'Error al predecir: {e}')
