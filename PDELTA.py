# -*- coding: utf-8 -*-
"""
Aplicación para la Verificación de Efectos P-Delta y Esbeltez en Columnas de Hormigón Armado.
Incluye cálculo completo, verificación normativa y generación automática de memoria de cálculo en PDF.
"""

import math
import streamlit as st
from fpdf import FPDF


# ==========================================
# MÓDULO MATEMÁTICO DE CÁLCULO P-DELTA
# ==========================================

def calcular_propiedades_seccion(tipo_seccion, b, h, d):
    """
    Calcula el área bruta (Ag), el momento de inercia (Ig) y el radio de giro (r).
    """
    if tipo_seccion in ["Rectangular", "Cuadrada"]:
        ag = b * h
        ig = (b * (h ** 3)) / 12.0
    elif tipo_seccion == "Circular":
        ag = (math.pi * (d ** 2)) / 4.0
        ig = (math.pi * (d ** 4)) / 64.0
    else:
        raise ValueError("Tipo de sección no válido.")

    r = math.sqrt(ig / ag)
    return ag, ig, r


def calcular_modulo_elasticidade(fc_prime, ec_manual=None):
    """
    Calcula el módulo de elasticidad del hormigón Ec (kg/cm²).
    """
    if ec_manual and ec_manual > 0:
        return ec_manual
    else:
        return 15100.0 * math.sqrt(fc_prime)


def calcular_rigidez_flexional(ec, ig, beta_dns=0.60, es_viga=False):
    """
    Calcula la rigidez flexional EI efectiva considerando agrietamiento según el ACI.
    """
    if es_viga:
        ei = (0.50 * ec * ig) / (1.0 + beta_dns)
    else:
        ei = (0.80 * ec * ig) / (1.0 + beta_dns)
    return ei


def calcular_carga_critica(ei, k, lu):
    """
    Calcula la carga crítica de pandeo de Euler (Pcr) en kg.
    """
    klu = k * lu
    if klu <= 0:
        raise ValueError("La longitud efectiva (K * Lu) debe ser mayor a cero.")
    pcr = (math.pi ** 2 * ei) / (klu ** 2)
    return pcr


def verificar_esbeltez(k, lu, r, m1, m2, es_arriostrado=True):
    """
    Verifica si la columna se considera esbelta o corta según el sistema estructural.
    """
    relacion_esbeltez = (k * lu) / r

    if es_arriostrado:
        razon_momentos = (m1 / m2) if m2 != 0 else 0
        limite = 34.0 + 12.0 * razon_momentos
        limite = min(limite, 40.0)
        es_esbelta = relacion_esbeltez > limite
    else:
        limite = 22.0
        es_esbelta = relacion_esbeltez > limite

    return relacion_esbeltez, limite, es_esbelta


# ==========================================
# GENERADOR DE MEMORIA DE CÁLCULO EN PDF
# ==========================================

class PDFMemoriaCalculo(FPDF):
    def header(self):
        self.set_font('helvetica', 'B', 12)
        self.cell(0, 8, 'MEMORIA DE CALCULO - VERIFICACION EFECTOS P-DELTA', 0, 1, 'C')
        self.set_font('helvetica', '', 9)
        self.cell(0, 5, 'Diseno Estructural de Hormigon Armado', 0, 1, 'C')
        self.ln(5)

    def footer(self):
        self.set_y(-15)
        self.set_font('helvetica', 'I', 8)
        self.cell(0, 10, f'Pagina {self.page_no()}', 0, 0, 'C')


def generar_pdf_memoria(data):
    pdf = PDFMemoriaCalculo()
    pdf.add_page()
    pdf.set_font('helvetica', '', 10)

    # 1. Datos Generales
    pdf.set_font('helvetica', 'B', 11)
    pdf.cell(0, 6, '1. DATOS GENERALES DEL PROYECTO', 0, 1, 'L')
    pdf.set_font('helvetica', '', 10)
    pdf.cell(0, 6, f"Proyecto: {data['proyecto']}", 0, 1)
    pdf.cell(0, 6, f"Nivel: {data['nivel']} | Elemento: {data['elemento']} | Direccion: {data['direccion']}", 0, 1)
    pdf.ln(4)

    # 2. Geometría y Materiales
    pdf.set_font('helvetica', 'B', 11)
    pdf.cell(0, 6, '2. GEOMETRIA Y PROPIEDADES DE LOS MATERIALES', 0, 1, 'L')
    pdf.set_font('helvetica', '', 10)
    pdf.cell(0, 6, f"Tipo de Seccion: {data['tipo_seccion']}", 0, 1)
    if data['tipo_seccion'] in ["Rectangular", "Cuadrada"]:
        pdf.cell(0, 6, f"Dimensiones: b = {data['b']} cm, h = {data['h']} cm", 0, 1)
    else:
        pdf.cell(0, 6, f"Diametro: D = {data['d']} cm", 0, 1)

    pdf.cell(0, 6, f"Area Bruta (Ag): {data['ag']:.2f} cm^2 | Inercia Bruta (Ig): {data['ig']:.2e} cm^4", 0, 1)
    pdf.cell(0, 6, f"Radio de Giro (r): {data['r']:.2f} cm | Longitud Libre (Lu): {data['lu']} cm", 0, 1)
    pdf.cell(0, 6, f"Resistencia del Hormigon (f'c): {data['fc_prime']} kg/cm^2 | Ec: {data['ec']:.2f} kg/cm^2", 0, 1)
    pdf.ln(4)

    # 3. Solicitudes de Carga
    pdf.set_font('helvetica', 'B', 11)
    pdf.cell(0, 6, '3. SOLICITUDES DE DISENO', 0, 1, 'L')
    pdf.set_font('helvetica', '', 10)
    pdf.cell(0, 6, f"Carga Axial Ultima (Pu): {data['pu_ton']:.2f} ton", 0, 1)
    pdf.cell(0, 6, f"Momentos Extremos: M1 = {data['m1']} ton*m, M2 = {data['m2']} ton*m", 0, 1)
    pdf.cell(0, 6, f"Tipo de Sistema: {data['sistema_est']}", 0, 1)
    pdf.ln(4)

    # 4. Resultados y Verificación
    pdf.set_font('helvetica', 'B', 11)
    pdf.cell(0, 6, '4. RESULTADOS Y VERIFICACION DE ESBELTEZ', 0, 1, 'L')
    pdf.set_font('helvetica', '', 10)
    pdf.cell(0, 6, f"Factor de Longitud Efectiva (K): {data['k']:.3f}", 0, 1)
    pdf.cell(
        0, 6,
        f"Relacion de Esbeltez (K*Lu / r): {data['rel_esbeltez']:.2f} (Limite: {data['limite_esbeltez']:.2f})",
        0, 1
    )
    pdf.cell(0, 6, f"Estado: {'COLUMNA ESBELTA (Requiere P-Delta)' if data['es_esbelta'] else 'COLUMNA CORTA'}", 0, 1)
    pdf.cell(0, 6, f"Carga Critica de Pandeo (Pcr): {data['pcr_ton']:.2f} ton", 0, 1)
    pdf.cell(0, 6, f"Factor de Amplificacion (delta_ns): {data['delta_ns']:.3f}", 0, 1)
    pdf.cell(0, 6, f"Momento Flector Amplificado Final (Mc): {data['mc']:.2f} ton*m", 0, 1)
    pdf.ln(6)

    # Conclusión
    pdf.set_font('helvetica', 'B', 11)
    pdf.cell(0, 6, '5. CONCLUSION TECNICA', 0, 1, 'L')
    pdf.set_font('helvetica', '', 10)
    if data['es_esbelta']:
        conclusion_txt = (
            "La columna presenta efectos de esbeltez significativos. Es obligatorio considerar "
            "la amplificacion de momentos por efectos P-Delta en el diseno definitivo."
        )
    else:
        conclusion_txt = (
            "La columna se clasifica como corta; los efectos de segundo orden son despreciables "
            "para el diseno."
        )
    pdf.multi_cell(0, 6, conclusion_txt)

    return bytes(pdf.output(dest='S'))


# ==========================================
# INTERFAZ GRÁFICA CON STREAMLIT
# ==========================================

def configurar_pagina():
    st.set_page_config(
        page_title="Verificación P-Delta en Columnas de H°A°",
        page_icon="🏗️",
        layout="wide"
    )


def main():
    configurar_pagina()

    st.title("Verificación de Efectos P-Delta y Esbeltez")
    st.markdown("Aplicación profesional para el análisis de segundo orden en columnas de hormigón armado.")

    with st.expander("ℹ️ Glosario y Definición de Variables Principales del Sistema"):
        st.markdown("""
        * **$A_g$ (Área Bruta):** Área total de la sección transversal de la columna ($b \\times h$ o $\\pi D^2 / 4$).
        * **$I_g$ (Momento de Inercia Bruto):** Inercia geométrica de la sección respecto a su eje centroidal.
        * **$E_c$ (Módulo de Elasticidad del Hormigón):** Rigidez elástica inicial del material, estimada normativamente como $15100 \\sqrt{f'_c}$.
        * **$P_{cr}$ (Carga Crítica de Pandeo):** Máxima carga axial elástica que soporta el elemento según la fórmula de Euler.
        * **$\\delta_{ns}$ (Factor de Amplificación de Momentos):** Multiplicador normativo que amplifica el momento fletor de primer orden para capturar los efectos de segundo orden ($P-\\delta$).
        * **$M_c$ (Momento Flector Amplificado):** Momento de diseño final corregido por esbeltez utilizado para el refuerzo longitudinal de la columna.
        """)

    # Barra lateral de configuración
    st.sidebar.header("Configuración de Trabajo")
    modo_trabajo = st.sidebar.radio(
        "Seleccione el Modo:",
        ["Modo Rápido (Columna Individual)", "Modo Avanzado (Análisis Completo de Nudos)"]
    )

    st.sidebar.subheader("1. Datos Generales")
    proyecto = st.sidebar.text_input("Nombre del Proyecto", "Edificio Multifamiliar")
    nivel = st.sidebar.text_input("Nivel / Piso", "Planta Tipo")
    elemento = st.sidebar.selectbox("Elemento Analizado", ["Columna Interior", "Columna Exterior", "Columna Esquina"])
    direccion = st.sidebar.selectbox("Dirección de Análisis", ["X", "Y"])

    # 1. Geometría
    st.header("1. Geometría y Propiedades de la Sección")
    col1, col2, col3 = st.columns(3)

    with col1:
        tipo_seccion = st.selectbox("Tipo de Sección", ["Rectangular", "Cuadrada", "Circular"])

    b, h, d = 0.0, 0.0, 0.0
    with col2:
        if tipo_seccion in ["Rectangular", "Cuadrada"]:
            b = st.number_input("Ancho b (cm)", min_value=10.0, value=40.0, step=5.0)
            h = st.number_input("Altura h (cm)", min_value=10.0, value=60.0, step=5.0)
        else:
            d = st.number_input("Diámetro D (cm)", min_value=10.0, value=50.0, step=5.0)

    with col3:
        lu = st.number_input("Altura Libre de Pandeo Lu (cm)", min_value=50.0, value=324.0, step=10.0)
        lc = st.number_input("Altura Eje a Eje Lc (cm)", min_value=50.0, value=360.0, step=10.0)

    try:
        ag, ig, r = calcular_propiedades_seccion(tipo_seccion, b, h, d)
        st.info(
            f"**Resultados Geométricos Automáticos:** Área Bruta ($A_g$) = {ag:.2f} cm², "
            f"Momento de Inercia ($I_g$) = {ig:.2e} cm^4, Radio de Giro ($r$) = {r:.2f} cm"
        )
    except Exception as e:
        st.error(f"Error en geometría: {e}")
        return

    # 2. Sistema y Materiales
    st.header("2. Sistema Estructural y Materiales")
    col_mat1, col_mat2, col_mat3 = st.columns(3)

    with col_mat1:
        sistema_est = st.selectbox("Sistema Estructural", ["Sistema No Arriostrado", "Sistema Arriostrado"])
        es_arriostrado = (sistema_est == "Sistema Arriostrado")

    with col_mat2:
        fc_prime = st.number_input("Resistencia del Hormigón f'c (kg/cm²)", min_value=100.0, value=280.0, step=10.0)
        usar_ec_manual = st.checkbox("Ingresar Ec manualmente")
        ec_manual = st.number_input("Módulo de Elasticidad Ec (kg/cm²)", value=250000.0) if usar_ec_manual else None

    with col_mat3:
        fy = st.number_input("Fluencia del Acero fy (kg/cm²)", min_value=1000.0, value=4200.0, step=100.0)
        beta_dns = st.number_input(
            "Relación de Carga Sostenida ($\\beta_{dns}$)",
            min_value=0.0, max_value=1.0, value=0.60, step=0.05
        )

    ec = calcular_modulo_elasticidade(fc_prime, ec_manual)

    # 3. Solicitudes de Carga
    st.header("3. Solicitudes de Carga y Momentos Últimos")
    col_c1, col_c2, col_c3 = st.columns(3)

    with col_c1:
        pu_ton = st.number_input("Carga Axial Última Pu (ton)", value=211.95, step=10.0)
        pu = pu_ton * 1000.0
    with col_c2:
        m1 = st.number_input("Menor Momento M1 (ton·m)", value=10.0, step=1.0)
        m2 = st.number_input("Mayor Momento M2 (ton·m)", value=25.0, step=1.0)
    with col_c3:
        curvatura = st.radio(
            "Tipo de Curvatura",
            ["Curvatura simple ($M_1/M_2$ negativo)", "Doble curvatura ($M_1/M_2$ positivo)"]
        )
        m1_calc = -abs(m1) if "simple" in curvatura else abs(m1)

    # 4. Factor K
    st.header("4. Factor de Longitud Efectiva (K)")
    k = 1.0
    if modo_trabajo.startswith("Modo Rápido"):
        cond_apoyo = st.selectbox(
            "Condición de Apoyo Estándar",
            ["Empotrado - Empotrado", "Empotrado - Articulado", "Personalizado"]
        )
        if "Empotrado - Empotrado" in cond_apoyo:
            k = 0.70 if es_arriostrado else 1.20
        elif "Empotrado - Articulado" in cond_apoyo:
            k = 0.85 if es_arriostrado else 1.50
        else:
            k = st.number_input("Ingrese Factor K manualmente", value=1.0, step=0.05)
    else:
        psi_a = st.number_input("Factor de nudo superior $\\Psi_A$", value=8.08)
        psi_b = st.number_input("Factor de nudo inferior $\\Psi_B$", value=8.10)
        if es_arriostrado:
            k = min(0.7 + 0.05 * (psi_a + psi_b), 1.0)
            k = min(k, 0.85 + 0.05 * min(psi_a, psi_b))
        else:
            psi_m = (psi_a + psi_b) / 2.0
            if psi_m >= 2.0:
                k = 0.9 * math.sqrt(1.0 + psi_m)
            else:
                k = ((20.0 - psi_m) / 20.0) * math.sqrt(1.0 + psi_m)
        st.success(f"Factor K calculado analíticamente: **{k:.3f}**")

    # Botón de cálculo y generación de reporte
    st.markdown("---")
    if st.button("Ejecutar Verificación y Generar Memoria", type="primary"):
        st.subheader("Resultados del Análisis")

        rel_esbeltez, limite_esbeltez, es_esbelta = verificar_esbeltez(k, lu, r, m1_calc, m2, es_arriostrado)

        col_res1, col_res2 = st.columns(2)
        with col_res1:
            st.metric("Relación de Esbeltez ($K \\cdot L_u / r$)", f"{rel_esbeltez:.2f}")
            st.metric("Límite normativo", f"{limite_esbeltez:.2f}")

        with col_res2:
            if es_esbelta:
                st.error("🔴 **Columna Esbelta**: Se deben considerar efectos de segundo orden ($P$-Delta).")
            else:
                st.success("🟢 **Columna Corta**: No se requieren efectos de segundo orden.")

        ei = calcular_rigidez_flexional(ec, ig, beta_dns, es_viga=False)
        pcr = calcular_carga_critica(ei, k, lu)
        pcr_ton = pcr / 1000.0

        st.markdown(f"* **Rigidez Flexional Efectiva ($EI$):** `{ei:.2e} kg·cm²`")
        st.markdown(f"* **Carga Crítica de Pandeo ($P_{{cr}}$):** `{pcr_ton:.2f} ton`")

        cm = max(0.6 - 0.4 * (m1_calc / m2), 0.4) if es_arriostrado else 1.0

        denominador_delta = 1.0 - (pu / (0.75 * pcr))
        delta_ns = 999.0 if denominador_delta <= 0 else max(cm / denominador_delta, 1.0)

        st.markdown(f"* **Factor $C_m$:** `{cm:.3f}`")
        st.markdown(f"* **Factor de Amplificación ($\\delta_{{ns}}$):** `{delta_ns:.3f}`")

        mc = delta_ns * m2
        st.info(f"### Momento Fletor Amplificado Final ($M_c$): **{mc:.2f} ton·m**")

        data_pdf = {
            'proyecto': proyecto,
            'nivel': nivel,
            'elemento': elemento,
            'direccion': direccion,
            'tipo_seccion': tipo_seccion,
            'b': b, 'h': h, 'd': d,
            'ag': ag, 'ig': ig, 'r': r,
            'lu': lu, 'fc_prime': fc_prime,
            'ec': ec, 'pu_ton': pu_ton,
            'm1': m1, 'm2': m2,
            'sistema_est': sistema_est,
            'k': k, 'rel_esbeltez': rel_esbeltez,
            'limite_esbeltez': limite_esbeltez,
            'es_esbelta': es_esbelta,
            'pcr_ton': pcr_ton,
            'delta_ns': delta_ns,
            'mc': mc
        }

        pdf_bytes = generar_pdf_memoria(data_pdf)

        st.download_button(
            label="📥 Descargar Memoria de Cálculo en PDF",
            data=pdf_bytes,
            file_name="Memoria_Calculo_PDelta.pdf",
            mime="application/pdf"
        )


if __name__ == "__main__":
    main()
