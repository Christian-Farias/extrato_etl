import pandas as pd
import pdfplumber
import re

# ========================
# EXTRACT PDF UNIVERSAL
# ========================

def extract_pdf_smart(file):
    linhas = []

    with pdfplumber.open(file) as pdf:
        for page in pdf.pages:
            texto = page.extract_text()
            if texto:
                linhas.extend(texto.split("\n"))

    dados = []
    data_atual = None

    for linha in linhas:
        linha = linha.strip()

        # ======================
        # DATA (vários formatos)
        # ======================
        match_data = re.search(
            r"(\d{2} \w{3}, \d{4}|\d{2}/\d{2}/\d{4})", linha
        )
        if match_data:
            data_atual = match_data.group(1)

        # ======================
        # IGNORAR RUÍDO
        # ======================
        if any(x in linha.lower() for x in [
            "saldo",
            "total",
            "extrato",
            "data hora",
            "lançamentos",
            "descrição"
        ]):
            continue

        # ======================
        # PADRÃO 1 (InfinitePay)
        # ======================
        match1 = re.search(
            r"(\d{2}:\d{2})\s+(Pix|TED|DOC)\s+(.*?)\s+(Enviado|Recebido)\s+([+-]?\d+,\d{2})",
            linha
        )

        # ======================
        # PADRÃO 2 (Nubank / Inter)
        # ======================
        match2 = re.search(
            r"(\d{2}:\d{2})\s+(.*?)\s+([+-]?\d+,\d{2})",
            linha
        )

        # ======================
        # PADRÃO 3 (Caixa / BB)
        # ======================
        match3 = re.search(
            r"(\d{2}/\d{2}/\d{4})\s+(.*?)\s+([+-]?\d+,\d{2})",
            linha
        )

        # ======================
        # APLICAÇÃO DOS PADRÕES
        # ======================

        if match1:
            tipo = match1.group(2)
            nome = match1.group(3)
            detalhe = match1.group(4)
            valor = match1.group(5)

        elif match2:
            tipo = "transacao"
            nome = match2.group(2)
            detalhe = "desconhecido"
            valor = match2.group(3)

        elif match3:
            tipo = "transacao"
            nome = match3.group(2)
            detalhe = "desconhecido"
            valor = match3.group(3)

        else:
            continue

        # ======================
        # TRATAR VALOR (SINAL)
        # ======================
        valor_float = (
            valor.replace(".", "")
            .replace(",", ".")
        )

        try:
            valor_float = float(valor_float)
        except:
            continue

        # regra enviado / recebido
        if "enviado" in linha.lower():
            valor_float = -abs(valor_float)
        elif "recebido" in linha.lower():
            valor_float = abs(valor_float)

        dados.append({
            "data": data_atual,
            "tipo": tipo,
            "nome": nome,
            "detalhe": detalhe,
            "valor": valor_float
        })

    df = pd.DataFrame(dados)

    return df, "extrato_multibanco"


# ========================
# LIMPEZA
# ========================

def clean_columns(df):
    df.columns = (
        df.columns
        .str.strip()
        .str.lower()
        .str.replace(" ", "_")
    )
    return df


def trim_strings(df):
    for col in df.select_dtypes(include="object"):
        df[col] = df[col].astype(str).str.strip()
    return df


def remove_duplicates(df):
    return df.drop_duplicates()


def remove_nulls(df, strategy="none"):
    if strategy == "drop":
        return df.dropna()
    elif strategy == "zero":
        return df.fillna(0)
    return df


# ========================
# INFERÊNCIA
# ========================

def smart_infer_types(df):
    detected = {}

    for col in df.columns:

        if df[col].dtype == "float64":
            detected[col] = "numero"
            continue

        if col == "data":
            df[col] = pd.to_datetime(df[col], errors="coerce", dayfirst=True)
            detected[col] = "data"
            continue

        detected[col] = "texto"

    return df, detected


# ========================
# PADRONIZAÇÃO
# ========================

def smart_standardize(df):

    for col in df.columns:

        if pd.api.types.is_numeric_dtype(df[col]):
            continue

        elif pd.api.types.is_datetime64_any_dtype(df[col]):
            df[col] = df[col].dt.strftime("%Y-%m-%d")

        else:
            df[col] = df[col].astype(str).str.lower().str.strip()

    return df


# ========================
# QUALIDADE
# ========================

def data_quality_issues(df):
    issues = []

    for col in df.columns:
        if df[col].isna().mean() > 0.2:
            issues.append(f"{col}: muitos nulos")

        if df[col].nunique() == 1:
            issues.append(f"{col}: sem variação")

    return issues


def classify_score(score):
    if score >= 0.9:
        return "Excelente"
    elif score >= 0.75:
        return "Bom"
    elif score >= 0.5:
        return "Regular"
    else:
        return "Ruim"


def data_quality_score(df):

    if df.empty:
        return 0, "Ruim"

    total = df.shape[0] * df.shape[1]

    completeness = df.notna().sum().sum() / total
    duplicate_ratio = 1 - (len(df.drop_duplicates()) / len(df))
    consistency = 1 - (sum(df.nunique() == 1) / len(df.columns))

    score = (completeness * 0.4) + ((1 - duplicate_ratio) * 0.3) + (consistency * 0.3)

    return score, classify_score(score)