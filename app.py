"""
Dashboard Interactivo - Tiempo en Cola TISUR
=============================================
Análisis de tiempos de espera y estacionamiento para vehículos
en la zona de operación TISUR.

Autor: Generado automáticamente
Fecha: Abril 2026
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from datetime import datetime, timedelta
import re

# Configuración de la página
st.set_page_config(
    page_title="Dashboard Tiempo en Cola - TISUR",
    page_icon="🚗",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Estilos CSS personalizados
st.markdown("""
<style>
    .metric-card {
        background-color: #f8f9fa;
        border-radius: 10px;
        padding: 20px;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    }
    .main-header {
        font-size: 2.5rem;
        color: #1f77b4;
        font-weight: bold;
    }
    .sub-header {
        font-size: 1.5rem;
        color: #2c3e50;
    }
</style>
""", unsafe_allow_html=True)


@st.cache_data
def cargar_datos():
    """
    Carga y preprocesa los datos del archivo Excel.
    Convierte las columnas de duración a minutos para facilitar análisis.
    """
    try:
        df = pd.read_excel('MN_ASTURA_TIEMPO_EN_COLA_TISUR.xlsx')

        # Renombrar columnas para facilitar el manejo
        df.columns = ['Numero', 'Vehiculo', 'Geocerca', 'Hora_Entrada', 'Hora_Salida', 'Duracion_En', 'Duracion_Estacionamiento']

        # Identificar registros de resumen (los que tienen Geocerca = '-----')
        df['Es_Resumen'] = df['Geocerca'] == '-----'

        # Convertir fechas
        df['Hora_Entrada'] = pd.to_datetime(df['Hora_Entrada'], errors='coerce')
        df['Hora_Salida'] = pd.to_datetime(df['Hora_Salida'], errors='coerce')

        # Convertir duraciones de formato HH:MM:SS a minutos
        def duracion_a_minutos(valor):
            """Convierte formato HH:MM:SS a minutos totales."""
            if pd.isna(valor) or valor == '-----':
                return None
            try:
                partes = str(valor).split(':')
                if len(partes) == 3:
                    horas = int(partes[0])
                    minutos = int(partes[1])
                    segundos = int(partes[2])
                    return horas * 60 + minutos + segundos / 60
                return None
            except:
                return None

        df['Duracion_Min_En'] = df['Duracion_En'].apply(duracion_a_minutos)
        df['Duracion_Min_Est'] = df['Duracion_Estacionamiento'].apply(duracion_a_minutos)

        # Extraer fecha para agrupaciones
        df['Fecha'] = df['Hora_Entrada'].dt.date

        # Extraer hora para análisis temporal
        df['Hora'] = df['Hora_Entrada'].dt.hour

        # Día de la semana
        df['Dia_Semana'] = df['Hora_Entrada'].dt.day_name()

        # Crear columna de categoría de geocerca limpia
        df['Geocerca_Limpia'] = df['Geocerca'].apply(
            lambda x: 'Fuera de Geocerca' if x in ['-----', 'Out of geofences'] else x
        )

        return df
    except FileNotFoundError:
        st.error("No se encontró el archivo de datos. Verifique la ruta del archivo.")
        return pd.DataFrame()
    except Exception as e:
        st.error(f"Error al cargar los datos: {str(e)}")
        return pd.DataFrame()


def formatear_tiempo(minutos):
    """Convierte minutos a formato HH:MM:SS legible."""
    if pd.isna(minutos) or minutos is None:
        return "N/A"
    horas = int(minutos // 60)
    mins = int(minutos % 60)
    segs = int((minutos % 1) * 60)
    return f"{horas:02d}:{mins:02d}:{segs:02d}"


def main():
    """Función principal del dashboard."""

    # Cargar datos
    df = cargar_datos()

    if df.empty:
        st.error("No se pudieron cargar los datos. Por favor, verifique el archivo.")
        return

    # Título principal
    st.markdown('<h1 class="main-header">Dashboard Tiempo en Cola - TISUR</h1>', unsafe_allow_html=True)
    st.markdown('Análisis de tiempos de espera y estacionamiento de vehículos en zona de operación.')

    # Separar datos detallados de resúmenes
    df_detalle = df[~df['Es_Resumen']].copy()
    df_resumen = df[df['Es_Resumen']].copy()

    # === BARRA LATERAL - FILTROS ===
    st.sidebar.header("Filtros")

    # Filtro de fechas
    fecha_min = df_detalle['Hora_Entrada'].min().date() if not df_detalle.empty else datetime.now().date()
    fecha_max = df_detalle['Hora_Entrada'].max().date() if not df_detalle.empty else datetime.now().date()

    fecha_inicio, fecha_fin = st.sidebar.date_input(
        "Rango de Fechas",
        value=(fecha_min, fecha_max),
        min_value=fecha_min,
        max_value=fecha_max
    )

    # Filtro de vehículos
    vehiculos = sorted(df_detalle['Vehiculo'].unique().tolist())
    vehiculos_seleccionados = st.sidebar.multiselect(
        "Vehículos",
        options=vehiculos,
        default=vehiculos
    )

    # Filtro de geocerca
    geocercas = df_detalle['Geocerca_Limpia'].unique().tolist()
    geocercas_seleccionadas = st.sidebar.multiselect(
        "Geocerca",
        options=geocercas,
        default=geocercas
    )

    # Filtro de duración mínima (en minutos)
    duracion_min = st.sidebar.slider(
        "Duración mínima en cola (minutos)",
        min_value=0,
        max_value=int(df_detalle['Duracion_Min_En'].max()) if not df_detalle.empty else 60,
        value=0
    )

    # Aplicar filtros
    df_filtrado = df_detalle[
        (df_detalle['Hora_Entrada'].dt.date >= fecha_inicio) &
        (df_detalle['Hora_Entrada'].dt.date <= fecha_fin) &
        (df_detalle['Vehiculo'].isin(vehiculos_seleccionados)) &
        (df_detalle['Geocerca_Limpia'].isin(geocercas_seleccionadas)) &
        (df_detalle['Duracion_Min_En'] >= duracion_min)
    ].copy()

    # Mostrar contador de registros
    st.sidebar.markdown("---")
    st.sidebar.markdown(f"**Mostrando {len(df_filtrado):,} de {len(df_detalle):,} registros**")

    # Botón para limpiar filtros
    if st.sidebar.button("Limpiar Filtros"):
        st.rerun()

    # === KPIs PRINCIPALES ===
    st.markdown('<h2 class="sub-header">Indicadores Clave de Rendimiento (KPIs)</h2>', unsafe_allow_html=True)

    # Calcular KPIs
    total_registros = len(df_filtrado)
    tiempo_total_en_cola = df_filtrado['Duracion_Min_En'].sum()
    tiempo_total_estacionamiento = df_filtrado['Duracion_Min_Est'].sum()
    tiempo_promedio_cola = df_filtrado['Duracion_Min_En'].mean()
    tiempo_maximo_cola = df_filtrado['Duracion_Min_En'].max()
    tiempo_minimo_cola = df_filtrado['Duracion_Min_En'].min()
    vehiculos_unicos = df_filtrado['Vehiculo'].nunique()

    # Mostrar KPIs en columnas
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric(
            label="Tiempo Total en Cola",
            value=formatear_tiempo(tiempo_total_en_cola),
            delta=f"{tiempo_total_en_cola/60:.1f} horas"
        )

    with col2:
        st.metric(
            label="Tiempo Promedio en Cola",
            value=formatear_tiempo(tiempo_promedio_cola),
            delta=f"{tiempo_promedio_cola:.1f} min/evento"
        )

    with col3:
        st.metric(
            label="Vehículos Analizados",
            value=f"{vehiculos_unicos}",
            delta=f"{total_registros} eventos"
        )

    with col4:
        st.metric(
            label="Tiempo Máximo en Cola",
            value=formatear_tiempo(tiempo_maximo_cola),
            delta="Tiempo pico"
        )

    # Segunda fila de KPIs
    col5, col6, col7, col8 = st.columns(4)

    with col5:
        st.metric(
            label="Tiempo Total Estacionamiento",
            value=formatear_tiempo(tiempo_total_estacionamiento),
            delta=f"{tiempo_total_estacionamiento/60:.1f} horas"
        )

    with col6:
        tiempo_promedio_est = df_filtrado['Duracion_Min_Est'].mean()
        st.metric(
            label="Tiempo Promedio Estacionamiento",
            value=formatear_tiempo(tiempo_promedio_est),
            delta=f"{tiempo_promedio_est:.1f} min/evento"
        )

    with col7:
        eficiencia = (tiempo_total_estacionamiento / tiempo_total_en_cola * 100) if tiempo_total_en_cola > 0 else 0
        st.metric(
            label="Eficiencia de Tiempo",
            value=f"{eficiencia:.1f}%",
            delta="Estacionamiento vs Cola"
        )

    with col8:
        tiempo_minimo_cola = df_filtrado['Duracion_Min_En'].min()
        st.metric(
            label="Tiempo Mínimo en Cola",
            value=formatear_tiempo(tiempo_minimo_cola),
            delta="Tiempo más corto"
        )

    st.markdown("---")

    # === VISUALIZACIONES ===
    st.markdown('<h2 class="sub-header">Visualizaciones</h2>', unsafe_allow_html=True)

    # Crear tabs para organizar las visualizaciones
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "Tiempo por Vehículo",
        "Distribución Temporal",
        "Análisis de Geocercas",
        "Distribuciones",
        "Datos Crudos"
    ])

    # === TAB 1: TIEMPO POR VEHÍCULO ===
    with tab1:
        st.subheader("Tiempo Total en Cola por Vehículo")

        # Agrupar por vehículo
        df_vehiculo = df_filtrado.groupby('Vehiculo').agg({
            'Duracion_Min_En': 'sum',
            'Duracion_Min_Est': 'sum',
            'Hora_Entrada': 'count'
        }).rename(columns={'Hora_Entrada': 'Eventos'}).reset_index()

        df_vehiculo['Tiempo_Horas'] = df_vehiculo['Duracion_Min_En'] / 60

        # Gráfico de barras - Top 15 vehículos por tiempo
        df_vehiculo_sorted = df_vehiculo.sort_values('Duracion_Min_En', ascending=False).head(15)

        fig1 = go.Figure()
        fig1.add_trace(go.Bar(
            x=df_vehiculo_sorted['Vehiculo'],
            y=df_vehiculo_sorted['Tiempo_Horas'],
            marker_color='#3498db',
            text=df_vehiculo_sorted['Tiempo_Horas'].apply(lambda x: f'{x:.1f}h'),
            textposition='outside'
        ))

        fig1.update_layout(
            title='Top 15 Vehículos por Tiempo Total en Cola',
            xaxis_title='Vehículo',
            yaxis_title='Tiempo (horas)',
            template='plotly_white',
            height=500
        )

        st.plotly_chart(fig1, use_container_width=True)

        # Gráfico comparativo: Tiempo en cola vs estacionamiento
        col_a, col_b = st.columns(2)

        with col_a:
            fig2 = go.Figure()
            fig2.add_trace(go.Bar(
                name='Tiempo en Cola',
                x=df_vehiculo_sorted['Vehiculo'],
                y=df_vehiculo_sorted['Duracion_Min_En'] / 60,
                marker_color='#e74c3c'
            ))
            fig2.add_trace(go.Bar(
                name='Tiempo Estacionamiento',
                x=df_vehiculo_sorted['Vehiculo'],
                y=df_vehiculo_sorted['Duracion_Min_Est'] / 60,
                marker_color='#2ecc71'
            ))

            fig2.update_layout(
                title='Comparación: Cola vs Estacionamiento',
                xaxis_title='Vehículo',
                yaxis_title='Tiempo (horas)',
                barmode='group',
                template='plotly_white',
                height=400
            )
            st.plotly_chart(fig2, use_container_width=True)

        with col_b:
            # Gráfico de eficiencia por vehículo
            df_vehiculo_sorted['Eficiencia'] = (df_vehiculo_sorted['Duracion_Min_Est'] /
                                               df_vehiculo_sorted['Duracion_Min_En'] * 100).fillna(0)

            fig3 = go.Figure()
            fig3.add_trace(go.Bar(
                x=df_vehiculo_sorted['Vehiculo'],
                y=df_vehiculo_sorted['Eficiencia'],
                marker_color='#9b59b6',
                text=df_vehiculo_sorted['Eficiencia'].apply(lambda x: f'{x:.0f}%'),
                textposition='outside'
            ))

            fig3.update_layout(
                title='Eficiencia por Vehículo (%)',
                xaxis_title='Vehículo',
                yaxis_title='Eficiencia (%)',
                template='plotly_white',
                height=400
            )
            st.plotly_chart(fig3, use_container_width=True)

    # === TAB 2: DISTRIBUCIÓN TEMPORAL ===
    with tab2:
        st.subheader("Análisis Temporal")

        # Evolución del tiempo por día
        df_filtrado['Fecha_Str'] = df_filtrado['Hora_Entrada'].dt.strftime('%Y-%m-%d')
        df_tiempo_dia = df_filtrado.groupby('Fecha_Str').agg({
            'Duracion_Min_En': ['sum', 'mean', 'count'],
            'Duracion_Min_Est': 'sum'
        }).reset_index()

        df_tiempo_dia.columns = ['Fecha', 'Tiempo_Total', 'Tiempo_Promedio', 'Eventos', 'Tiempo_Est']

        col_a, col_b = st.columns(2)

        with col_a:
            fig4 = go.Figure()
            fig4.add_trace(go.Scatter(
                x=df_tiempo_dia['Fecha'],
                y=df_tiempo_dia['Tiempo_Total'] / 60,
                mode='lines+markers+text',
                name='Tiempo Total',
                line=dict(color='#3498db', width=3),
                marker=dict(size=10),
                text=df_tiempo_dia['Tiempo_Total'].apply(lambda x: f'{x/60:.1f}h'),
                textposition='top center'
            ))

            fig4.update_layout(
                title='Evolución del Tiempo Total en Cola por Día',
                xaxis_title='Fecha',
                yaxis_title='Tiempo (horas)',
                template='plotly_white',
                height=450
            )
            st.plotly_chart(fig4, use_container_width=True)

        with col_b:
            # Promedio por día
            fig5 = go.Figure()
            fig5.add_trace(go.Bar(
                x=df_tiempo_dia['Fecha'],
                y=df_tiempo_dia['Tiempo_Promedio'],
                marker_color='#e67e22',
                text=df_tiempo_dia['Tiempo_Promedio'].apply(lambda x: f'{x:.1f}'),
                textposition='outside'
            ))

            fig5.update_layout(
                title='Tiempo Promedio por Evento por Día',
                xaxis_title='Fecha',
                yaxis_title='Tiempo promedio (minutos)',
                template='plotly_white',
                height=450
            )
            st.plotly_chart(fig5, use_container_width=True)

        # Distribución por hora del día
        st.subheader("Distribución por Hora del Día")

        df_hora = df_filtrado.groupby('Hora').agg({
            'Duracion_Min_En': ['sum', 'mean', 'count']
        }).reset_index()
        df_hora.columns = ['Hora', 'Tiempo_Total', 'Tiempo_Promedio', 'Eventos']

        fig6 = make_subplots(rows=1, cols=2, subplot_titles=('Eventos por Hora', 'Tiempo Promedio por Hora'))

        fig6.add_trace(
            go.Bar(x=df_hora['Hora'], y=df_hora['Eventos'], marker_color='#1abc9c', name='Eventos'),
            row=1, col=1
        )

        fig6.add_trace(
            go.Scatter(x=df_hora['Hora'], y=df_hora['Tiempo_Promedio'],
                      mode='lines+markers', marker=dict(size=10), line=dict(color='#e74c3c', width=2), name='Tiempo Prom'),
            row=1, col=2
        )

        fig6.update_xaxes(title_text="Hora del día", row=1, col=1)
        fig6.update_xaxes(title_text="Hora del día", row=1, col=2)
        fig6.update_yaxes(title_text="Número de Eventos", row=1, col=1)
        fig6.update_yaxes(title_text="Tiempo Promedio (min)", row=1, col=2)

        fig6.update_layout(template='plotly_white', height=400, showlegend=False)
        st.plotly_chart(fig6, use_container_width=True)

    # === TAB 3: ANÁLISIS DE GEOCERCAS ===
    with tab3:
        st.subheader("Análisis por Geocerca")

        df_geocerca = df_filtrado.groupby('Geocerca_Limpia').agg({
            'Duracion_Min_En': 'sum',
            'Duracion_Min_Est': 'sum',
            'Vehiculo': 'nunique',
            'Hora_Entrada': 'count'
        }).rename(columns={
            'Vehiculo': 'Vehiculos_Unicos',
            'Hora_Entrada': 'Total_Eventos'
        }).reset_index()

        col_a, col_b = st.columns(2)

        with col_a:
            # Pie chart de distribución por geocerca
            fig7 = px.pie(
                df_geocerca,
                values='Duracion_Min_En',
                names='Geocerca_Limpia',
                title='Distribución del Tiempo en Cola por Geocerca',
                hole=0.4,
                color_discrete_sequence=px.colors.qualitative.Set2
            )
            fig7.update_traces(textposition='inside', textinfo='percent+label')
            fig7.update_layout(template='plotly_white', height=400)
            st.plotly_chart(fig7, use_container_width=True)

        with col_b:
            # Barras horizontales por geocerca
            df_geocerca_sorted = df_geocerca.sort_values('Duracion_Min_En', ascending=True)

            fig8 = go.Figure()
            fig8.add_trace(go.Bar(
                y=df_geocerca_sorted['Geocerca_Limpia'],
                x=df_geocerca_sorted['Duracion_Min_En'] / 60,
                orientation='h',
                marker_color='#3498db',
                text=df_geocerca_sorted['Duracion_Min_En'].apply(lambda x: f'{x/60:.1f}h'),
                textposition='outside'
            ))

            fig8.update_layout(
                title='Tiempo Total en Cola por Geocerca',
                xaxis_title='Tiempo (horas)',
                yaxis_title='Geocerca',
                template='plotly_white',
                height=400
            )
            st.plotly_chart(fig8, use_container_width=True)

        # Tabla resumen por geocerca
        st.subheader("Resumen por Geocerca")

        df_geocerca_display = df_geocerca.copy()
        df_geocerca_display['Tiempo Total (h)'] = (df_geocerca_display['Duracion_Min_En'] / 60).round(2)
        df_geocerca_display['Tiempo Promedio (min)'] = (df_geocerca_display['Duracion_Min_En'] /
                                                         df_geocerca_display['Total_Eventos']).round(1)

        st.dataframe(
            df_geocerca_display[['Geocerca_Limpia', 'Total_Eventos', 'Vehiculos_Unicos', 'Tiempo Total (h)', 'Tiempo Promedio (min)']],
            use_container_width=True,
            hide_index=True
        )

    # === TAB 4: DISTRIBUCIONES ===
    with tab4:
        st.subheader("Análisis de Distribuciones")

        col_a, col_b = st.columns(2)

        with col_a:
            # Histograma de duración en cola
            fig9 = go.Figure()
            fig9.add_trace(go.Histogram(
                x=df_filtrado['Duracion_Min_En'],
                nbinsx=30,
                marker_color='#3498db',
                opacity=0.75,
                name='Duración en Cola'
            ))

            fig9.update_layout(
                title='Distribución de Tiempo en Cola',
                xaxis_title='Duración (minutos)',
                yaxis_title='Frecuencia',
                template='plotly_white',
                height=400,
                bargap=0.05
            )
            st.plotly_chart(fig9, use_container_width=True)

        with col_b:
            # Histograma de duración de estacionamiento
            fig10 = go.Figure()
            fig10.add_trace(go.Histogram(
                x=df_filtrado['Duracion_Min_Est'].dropna(),
                nbinsx=30,
                marker_color='#2ecc71',
                opacity=0.75,
                name='Duración Estacionamiento'
            ))

            fig10.update_layout(
                title='Distribución de Tiempo de Estacionamiento',
                xaxis_title='Duración (minutos)',
                yaxis_title='Frecuencia',
                template='plotly_white',
                height=400,
                bargap=0.05
            )
            st.plotly_chart(fig10, use_container_width=True)

        # Box plot por vehículo
        st.subheader("Variabilidad del Tiempo en Cola por Vehículo")

        # Filtrar top 10 vehículos por número de eventos para mejor visualización
        top_vehiculos = df_filtrado['Vehiculo'].value_counts().head(10).index.tolist()
        df_box = df_filtrado[df_filtrado['Vehiculo'].isin(top_vehiculos)]

        fig11 = px.box(
            df_box,
            x='Vehiculo',
            y='Duracion_Min_En',
            title='Distribución del Tiempo en Cola por Vehículo (Top 10)',
            color='Vehiculo',
            template='plotly_white'
        )
        fig11.update_layout(height=500, showlegend=False)
        fig11.update_xaxes(title_text='Vehículo')
        fig11.update_yaxes(title_text='Tiempo en Cola (minutos)')
        st.plotly_chart(fig11, use_container_width=True)

        # Scatter plot: Relación entre tiempo en cola y estacionamiento
        st.subheader("Relación entre Tiempo en Cola y Estacionamiento")

        fig12 = px.scatter(
            df_filtrado,
            x='Duracion_Min_En',
            y='Duracion_Min_Est',
            color='Vehiculo',
            title='Tiempo en Cola vs Tiempo de Estacionamiento',
            labels={'Duracion_Min_En': 'Tiempo en Cola (min)', 'Duracion_Min_Est': 'Tiempo Estacionamiento (min)'},
            template='plotly_white',
            hover_data=['Hora_Entrada']
        )
        fig12.update_layout(height=500)
        st.plotly_chart(fig12, use_container_width=True)

    # === TAB 5: DATOS CRUDOS ===
    with tab5:
        st.subheader("Datos Filtrados")

        # Preparar datos para visualización
        df_display = df_filtrado[[
            'Vehiculo', 'Geocerca', 'Hora_Entrada', 'Hora_Salida',
            'Duracion_En', 'Duracion_Estacionamiento'
        ]].copy()

        df_display.columns = ['Vehículo', 'Geocerca', 'Hora de Entrada', 'Hora de Salida',
                             'Duración en Cola', 'Duración Estacionamiento']

        st.dataframe(df_display, use_container_width=True, hide_index=True)

        # Botón de descarga
        csv = df_filtrado.to_csv(index=False).encode('utf-8')

        st.download_button(
            label="Descargar datos filtrados (CSV)",
            data=csv,
            file_name='tiempo_en_cola_filtrado.csv',
            mime='text/csv'
        )

        # Estadísticas resumen
        st.subheader("Estadísticas Resumen")

        col_a, col_b = st.columns(2)

        with col_a:
            st.markdown("**Estadísticas de Tiempo en Cola (minutos):**")
            stats_cola = df_filtrado['Duracion_Min_En'].describe()
            stats_cola_df = pd.DataFrame(stats_cola).round(2)
            st.dataframe(stats_cola_df)

        with col_b:
            st.markdown("**Estadísticas de Tiempo de Estacionamiento (minutos):**")
            stats_est = df_filtrado['Duracion_Min_Est'].describe()
            stats_est_df = pd.DataFrame(stats_est).round(2)
            st.dataframe(stats_est_df)


if __name__ == "__main__":
    main()