import streamlit as st
import pandas as pd

from utils_elt import *

st.set_page_config(page_title="ETL", layout="wide")

st.title("ETL Inteligente - PDF / CSV / Excel")

file = st.file_uploader("Upload do arquivo", type=["csv", "xlsx", "pdf"])

if file:

    # ======================
    # EXTRACT
    # ======================
    try:
        if file.name.endswith(".csv"):
            try:
                df = pd.read_csv(file, encoding="utf-8")
            except:
                df = pd.read_csv(file, encoding="latin1")
            tipo = "csv"

        elif file.name.endswith(".xlsx"):
            df = pd.read_excel(file)
            tipo = "excel"

        else:
            df, tipo = extract_pdf_smart(file)

    except Exception as e:
        st.error(f"Erro ao ler arquivo: {e}")
        st.stop()

    if df.empty:
        st.error("Arquivo sem dados válidos")
        st.stop()

    df_original = df.copy()

    st.success(f"Tipo detectado: {tipo}")

    # ======================
    # SIDEBAR
    # ======================
    st.sidebar.header("Transformações")

    auto = st.sidebar.button("🔥 Auto ETL Inteligente")

    apply_clean = st.sidebar.checkbox("Padronizar colunas")
    apply_trim = st.sidebar.checkbox("Remover espaços")
    apply_types = st.sidebar.checkbox("Inferir tipos")
    apply_standard = st.sidebar.checkbox("Padronizar dados")
    apply_duplicates = st.sidebar.checkbox("Remover duplicados")

    null_strategy = st.sidebar.selectbox(
        "Tratamento de Nulos",
        ["Nenhum", "Remover linhas", "Zero"]
    )

    df_transformed = df.copy()
    detected = {}

    # ======================
    # AUTO ETL
    # ======================
    if auto:
        df_transformed = clean_columns(df_transformed)
        df_transformed = trim_strings(df_transformed)
        df_transformed, detected = smart_infer_types(df_transformed)
        df_transformed = smart_standardize(df_transformed)
        df_transformed = remove_duplicates(df_transformed)

        st.sidebar.success("Auto ETL aplicado")
        st.sidebar.json(detected)

    else:
        if apply_clean:
            df_transformed = clean_columns(df_transformed)

        if apply_trim:
            df_transformed = trim_strings(df_transformed)

        if apply_types:
            df_transformed, detected = smart_infer_types(df_transformed)
            st.sidebar.json(detected)

        if apply_standard:
            df_transformed = smart_standardize(df_transformed)

        if apply_duplicates:
            df_transformed = remove_duplicates(df_transformed)

    # ======================
    # NULOS
    # ======================
    if null_strategy == "Remover linhas":
        df_transformed = remove_nulls(df_transformed, "drop")
    elif null_strategy == "Zero":
        df_transformed = remove_nulls(df_transformed, "zero")

    # ======================
    # VISUAL (OTIMIZADO)
    # ======================
    st.subheader("Preview dos Dados")

    col1, col2 = st.columns(2)

    with col1:
        st.write("Original (top 50)")
        st.dataframe(df_original.head(50))

    with col2:
        st.write("Transformado (top 50)")
        st.dataframe(df_transformed.head(50))

    # ======================
    # QUALIDADE
    # ======================
    st.subheader("Qualidade dos Dados")

    score, status = data_quality_score(df_transformed)

    st.metric("Score de Qualidade", round(score, 3))
    st.progress(score)
    st.write(f"Classificação: {status}")

    issues = data_quality_issues(df_transformed)

    if issues:
        st.warning("Problemas encontrados:")
        for i in issues:
            st.write("-", i)

    # ======================
    # INFO EXTRA
    # ======================
    st.subheader("Resumo")

    st.write("Linhas:", df_transformed.shape[0])
    st.write("Colunas:", df_transformed.shape[1])

    # ======================
    # DOWNLOAD
    # ======================
    st.download_button(
        "Baixar CSV",
        df_transformed.to_csv(index=False).encode("utf-8"),
        "dados_tratados.csv",
        "text/csv"
    )