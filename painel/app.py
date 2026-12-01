import joblib
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.figure_factory as ff
import streamlit as st
from pathlib import Path

# Configuração da página
st.set_page_config(
    page_title="Painel Oncológico DATASUS — Lei dos 60 Dias",
    page_icon="🏥",
    layout="wide",
)

BASE_DIR = Path(__file__).resolve().parent
ROOT_DIR = BASE_DIR.parent
ARQUIVO_MODELO = ROOT_DIR / "models" / "modelo_atraso_oncologico.joblib"
ARQUIVO_DADOS = ROOT_DIR / "data" / "5_split" / "oncological_panel_teste.csv"

# Mapeamento de códigos IBGE de UF para Siglas
MAPA_UF = {
    "11": "RO", "12": "AC", "13": "AM", "14": "RR", "15": "PA", "16": "AP", "17": "TO",
    "21": "MA", "22": "PI", "23": "CE", "24": "RN", "25": "PB", "26": "PE", "27": "AL",
    "28": "SE", "29": "BA", "31": "MG", "32": "ES", "33": "RJ", "35": "SP", "41": "PR",
    "42": "SC", "43": "RS", "50": "MS", "51": "MT", "52": "GO", "53": "DF",
}

DIAS_SEMANA = {
    0: "Segunda-feira",
    1: "Terça-feira",
    2: "Quarta-feira",
    3: "Quinta-feira",
    4: "Sexta-feira",
    5: "Sábado",
    6: "Domingo",
}


@st.cache_resource
def carregar_modelo():
    if not ARQUIVO_MODELO.exists():
        return None
    return joblib.load(ARQUIVO_MODELO)


@st.cache_data
def carregar_dados(limite_linhas: int = 80_000):
    if not ARQUIVO_DADOS.exists():
        return None
    df = pd.read_csv(ARQUIVO_DADOS, low_memory=False)
    if len(df) > limite_linhas:
        df = df.sample(n=limite_linhas, random_state=42)
    df["UF_SIGLA"] = (
        df["UF_RESID"]
        .astype(str)
        .str.split(".")
        .str[0]
        .map(MAPA_UF)
        .fillna(df["UF_RESID"].astype(str))
    )
    df["STATUS_ATRASO"] = df["ATRASO_60_DIAS"].map({0: "No Prazo (≤ 60 dias)", 1: "Atraso (> 60 dias)"})
    return df


def formatar_uf(codigo):
    cod_str = str(codigo).split(".")[0]
    sigla = MAPA_UF.get(cod_str, "")
    return f"{sigla} ({cod_str})" if sigla else cod_str


# Cabeçalho
st.title("🏥 Monitoramento Oncológico SUS — Previsão de Atraso (> 60 Dias)")
st.markdown(
    "Painel analítico e preditivo baseado nos dados do **Painel Oncológico DATASUS** "
    "(Lei nº 12.732/2012 — início do tratamento em até 60 dias após o diagnóstico)."
)

artefato = carregar_modelo()
df = carregar_dados()

if artefato is None:
    st.error("⚠️ Arquivo `models/modelo_atraso_oncologico.joblib` não encontrado. Execute o notebook `02_modelagem.ipynb` primeiro.")
    st.stop()

if df is None:
    st.error("⚠️ Base de dados não encontrada em `data/5_split/oncological_panel_teste.csv`.")
    st.stop()

# Filtros na barra lateral
st.sidebar.header("Filtros Exploratórios")

anos_disponiveis = sorted(df["ANO_DIAGN"].dropna().astype(int).unique().tolist())
anos_selecionados = st.sidebar.multiselect(
    "Ano do Diagnóstico",
    options=anos_disponiveis,
    default=anos_disponiveis[-3:] if len(anos_disponiveis) >= 3 else anos_disponiveis,
)

ufs_disponiveis = sorted(df["UF_SIGLA"].dropna().unique().tolist())
ufs_selecionadas = st.sidebar.multiselect(
    "UF de Residência",
    options=ufs_disponiveis,
    default=[],
    placeholder="Todas as UFs",
)

df_filtrado = df.copy()
if anos_selecionados:
    df_filtrado = df_filtrado[df_filtrado["ANO_DIAGN"].isin(anos_selecionados)]
if ufs_selecionadas:
    df_filtrado = df_filtrado[df_filtrado["UF_SIGLA"].isin(ufs_selecionadas)]

# Abas principais
aba_eda, aba_pred, aba_modelo = st.tabs(
    ["📊 Panorama & Geografia", "🔮 Simulador de Risco", "📈 Avaliação do Modelo"]
)

# ==============================================================================
# ABA 1: PANORAMA EPIDEMIOLÓGICO
# ==============================================================================
with aba_eda:
    total_pacientes = len(df_filtrado)
    taxa_atraso = df_filtrado["ATRASO_60_DIAS"].mean() * 100 if total_pacientes > 0 else 0
    tempo_mediano = df_filtrado["TEMPO_TRAT"].median() if "TEMPO_TRAT" in df_filtrado.columns and total_pacientes > 0 else 0
    idade_media = df_filtrado["IDADE"].mean() if "IDADE" in df_filtrado.columns and total_pacientes > 0 else 0

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Registros Analisados", f"{total_pacientes:,}".replace(",", "."))
    col2.metric("Taxa de Atraso (> 60d)", f"{taxa_atraso:.1f}%")
    col3.metric("Tempo Mediano até Tratamento", f"{tempo_mediano:.0f} dias")
    col4.metric("Idade Média no Diagnóstico", f"{idade_media:.1f} anos")

    st.divider()

    c1, c2 = st.columns(2)

    with c1:
        st.subheader("Proporção: No Prazo vs. Atraso")
        dist_alvo = df_filtrado["STATUS_ATRASO"].value_counts().reset_index()
        dist_alvo.columns = ["Status", "Quantidade"]
        fig_pizza = px.pie(
            dist_alvo,
            names="Status",
            values="Quantidade",
            hole=0.45,
            color="Status",
            color_discrete_map={
                "No Prazo (≤ 60 dias)": "#2E86AB",
                "Atraso (> 60 dias)": "#D9534F",
            },
        )
        st.plotly_chart(fig_pizza, use_container_width=True)

    with c2:
        st.subheader("Taxa de Atraso (%) por Faixa Etária")
        if "FAIXA_ETARIA" in df_filtrado.columns:
            ordem_faixas = ["0-18", "19-30", "31-40", "41-50", "51-60", "61-70", "71-80", "80+"]
            atraso_idade = (
                df_filtrado.groupby("FAIXA_ETARIA", observed=False)["ATRASO_60_DIAS"]
                .mean()
                .mul(100)
                .reset_index()
            )
            atraso_idade["FAIXA_ETARIA"] = pd.Categorical(
                atraso_idade["FAIXA_ETARIA"], categories=ordem_faixas, ordered=True
            )
            atraso_idade = atraso_idade.sort_values("FAIXA_ETARIA").dropna()

            fig_idade = px.bar(
                atraso_idade,
                x="FAIXA_ETARIA",
                y="ATRASO_60_DIAS",
                labels={"FAIXA_ETARIA": "Faixa Etária", "ATRASO_60_DIAS": "% com Atraso"},
                color="ATRASO_60_DIAS",
                color_continuous_scale="Reds",
            )
            fig_idade.update_layout(coloraxis_showscale=False)
            st.plotly_chart(fig_idade, use_container_width=True)
        else:
            df_temp = df_filtrado.copy()
            bins = [0, 18, 30, 40, 50, 60, 70, 80, 120]
            labels = ["0-18", "19-30", "31-40", "41-50", "51-60", "61-70", "71-80", "80+"]
            df_temp["FAIXA_CALC"] = pd.cut(df_temp["IDADE"], bins=bins, labels=labels, right=False)
            atraso_idade = (
                df_temp.groupby("FAIXA_CALC", observed=False)["ATRASO_60_DIAS"]
                .mean()
                .mul(100)
                .reset_index()
                .dropna()
            )
            fig_idade = px.bar(
                atraso_idade,
                x="FAIXA_CALC",
                y="ATRASO_60_DIAS",
                labels={"FAIXA_CALC": "Faixa Etária", "ATRASO_60_DIAS": "% com Atraso"},
                color="ATRASO_60_DIAS",
                color_continuous_scale="Reds",
            )
            fig_idade.update_layout(coloraxis_showscale=False)
            st.plotly_chart(fig_idade, use_container_width=True)

    st.subheader("Taxa de Atraso por Unidade da Federação (UF)")
    atraso_uf = (
        df_filtrado.groupby("UF_SIGLA")["ATRASO_60_DIAS"]
        .agg(Taxa_Atraso=lambda x: x.mean() * 100, Total="count")
        .reset_index()
        .sort_values("Taxa_Atraso", ascending=False)
    )
    fig_uf = px.bar(
        atraso_uf,
        x="UF_SIGLA",
        y="Taxa_Atraso",
        hover_data=["Total"],
        labels={"UF_SIGLA": "UF de Residência", "Taxa_Atraso": "Taxa de Atraso (%)"},
        color="Taxa_Atraso",
        color_continuous_scale="RdYlBu_r",
    )
    st.plotly_chart(fig_uf, use_container_width=True)

    if {"latitude", "longitude"}.issubset(df_filtrado.columns):
        st.subheader("Distribuição Geográfica dos Casos (Município de Residência)")
        amostra_mapa = df_filtrado.dropna(subset=["latitude", "longitude"]).head(5000)
        fig_mapa = px.scatter_map(
            amostra_mapa,
            lat="latitude",
            lon="longitude",
            color="STATUS_ATRASO",
            color_discrete_map={
                "No Prazo (≤ 60 dias)": "#2E86AB",
                "Atraso (> 60 dias)": "#D9534F",
            },
            zoom=3.2,
            height=450,
            map_style="carto-positron",
            opacity=0.6,
        )
        st.plotly_chart(fig_mapa, use_container_width=True)

# ==============================================================================
# ABA 2: SIMULADOR DE RISCO INDIVIDUAL
# ==============================================================================
with aba_pred:
    st.subheader("Simulação de Risco de Atraso no Início do Tratamento")
    st.write("Preencha os dados do paciente no momento do diagnóstico para calcular a probabilidade de atraso (> 60 dias).")

    categorias_unicas = artefato.get("categorias_unicas", {})
    df_mun = pd.DataFrame(artefato.get("municipios_ref", []))

    col_a, col_b, col_c = st.columns(3)

    with col_a:
        idade = st.number_input("Idade no Diagnóstico", min_value=0, max_value=115, value=58)
        ano_diagn = st.selectbox("Ano do Diagnóstico", options=sorted(anos_disponiveis, reverse=True))
        mes_diagn = st.slider("Mês do Diagnóstico", min_value=1, max_value=12, value=6)
        dia_semana_diag = st.selectbox(
            "Dia da Semana do Diagnóstico",
            options=list(DIAS_SEMANA.keys()),
            index=2,
            format_func=lambda x: DIAS_SEMANA[x],
        )

    with col_b:
        ufs_opcoes = categorias_unicas.get("UF_RESID", list(MAPA_UF.keys()))
        idx_pb = ufs_opcoes.index("25") if "25" in ufs_opcoes else 0
        uf_resid = st.selectbox("UF de Residência", options=ufs_opcoes, index=idx_pb, format_func=formatar_uf)

        # Seleção dinâmica de Município vinculada à UF de Residência
        if not df_mun.empty and str(uf_resid) in df_mun["uf_codigo"].values:
            mun_uf = df_mun[df_mun["uf_codigo"] == str(uf_resid)].sort_values("nome")
            lista_muns = mun_uf["nome"].tolist()
            idx_mun = lista_muns.index("Campina Grande") if "Campina Grande" in lista_muns else 0
            mun_selecionado = st.selectbox("Município de Residência", options=lista_muns, index=idx_mun)
            dados_mun = mun_uf[mun_uf["nome"] == mun_selecionado].iloc[0]
            latitude = float(dados_mun["latitude"])
            longitude = float(dados_mun["longitude"])
            reside_capital = int(dados_mun["capital"])
        else:
            reside_capital = st.radio(
                "Município de Residência é Capital?",
                options=[1, 0],
                format_func=lambda x: "Sim" if x == 1 else "Não",
                horizontal=True,
            )
            latitude = -15.78
            longitude = -47.93

        uf_diagn = st.selectbox(
            "UF do Diagnóstico",
            options=categorias_unicas.get("UF_DIAGN", ufs_opcoes),
            index=categorias_unicas.get("UF_DIAGN", ufs_opcoes).index(uf_resid)
            if uf_resid in categorias_unicas.get("UF_DIAGN", ufs_opcoes)
            else 0,
            format_func=formatar_uf,
        )
        uf_tratam = st.selectbox(
            "UF do Tratamento",
            options=categorias_unicas.get("UF_TRATAM", ufs_opcoes),
            index=categorias_unicas.get("UF_TRATAM", ufs_opcoes).index(uf_resid)
            if uf_resid in categorias_unicas.get("UF_TRATAM", ufs_opcoes)
            else 0,
            format_func=formatar_uf,
        )

    with col_c:
        bins = [0, 18, 30, 40, 50, 60, 70, 80, 120]
        labels = ["0-18", "19-30", "31-40", "41-50", "51-60", "61-70", "71-80", "80+"]
        faixa_auto = str(pd.cut([idade], bins=bins, labels=labels, right=False)[0])
        st.info(f"Faixa Etária: **{faixa_auto}** | Capital: **{'Sim' if reside_capital == 1 else 'Não'}**")

        sexo = st.selectbox("SEXO", options=categorias_unicas.get("SEXO", ["F", "M"]))
        diagnostic = st.selectbox("DIAGNOSTIC (CID)", options=categorias_unicas.get("DIAGNOSTIC", ["C50"]))
        tratamento = st.selectbox("TRATAMENTO", options=categorias_unicas.get("TRATAMENTO", ["1", "2", "3"]))
        estadiam = st.selectbox("ESTADIAM", options=categorias_unicas.get("ESTADIAM", ["0", "1", "2", "3", "4", "9"]))

        deslocou_estado = 1 if str(uf_resid) != str(uf_tratam) else 0
        deslocou_municipio = st.radio(
            "Deslocou-se de Município para Tratar?",
            options=[0, 1],
            index=deslocou_estado,
            format_func=lambda x: "Sim" if x == 1 else "Não",
            horizontal=True,
        )

    submit = st.button("Calcular Probabilidade de Atraso", type="primary")

    if submit:
        entrada = {
            "IDADE": idade,
            "ANO_DIAGN": ano_diagn,
            "MES_DIAG": mes_diagn,
            "DIA_SEMANA_DIAG": dia_semana_diag,
            "latitude": latitude,
            "longitude": longitude,
            "capital": reside_capital,
            "DESLOCOU_MUNICIPIO": deslocou_municipio,
            "DESLOCOU_ESTADO": deslocou_estado,
            "SEXO": sexo,
            "DIAGNOSTIC": diagnostic,
            "TRATAMENTO": tratamento,
            "ESTADIAM": estadiam,
            "UF_RESID": str(uf_resid),
            "UF_TRATAM": str(uf_tratam),
            "UF_DIAGN": str(uf_diagn),
        }

        df_input = pd.DataFrame([entrada])
        colunas_numericas = artefato["colunas_numericas"]
        colunas_categoricas = artefato["colunas_categoricas"]

        # Mesmo pipeline de pré-processamento do notebook
        df_input[colunas_numericas] = artefato["imputer_num"].transform(df_input[colunas_numericas])
        for col in colunas_categoricas:
            df_input[col] = (
                df_input[col]
                .fillna("NAO_INFORMADO")
                .astype(str)
                .str.replace(r"\.0$", "", regex=True)
            )

        df_encoded = pd.get_dummies(df_input, columns=colunas_categoricas, drop_first=True)
        df_encoded = df_encoded.reindex(columns=artefato["colunas_finais"], fill_value=0)
        X_scaled = artefato["scaler"].transform(df_encoded)

        prob_atraso = float(artefato["modelo"].predict_proba(X_scaled)[0][1])

        st.divider()
        res_col1, res_col2 = st.columns([1, 2])
        with res_col1:
            st.metric("Probabilidade Estimada de Atraso", f"{prob_atraso * 100:.1f}%")
        with res_col2:
            if prob_atraso >= 0.50:
                st.error(
                    "🚨 **Alto Risco de Atraso (> 60 dias):** Recomenda-se priorização na regulação "
                    "e monitoramento ativo do agendamento terapêutico."
                )
            else:
                st.success(
                    "✅ **Baixo Risco de Atraso (≤ 60 dias):** Perfil compatível com início "
                    "de tratamento dentro do prazo legal."
                )

# ==============================================================================
# ABA 3: DESEMPENHO DO MODELO
# ==============================================================================
with aba_modelo:
    st.subheader(f"Comparação com a Regra Ingênua — Modelo Ativo: {artefato.get('modelo_nome', '')}")
    metricas = artefato.get("metricas", {})

    if "baseline_acuracia" in metricas:
        ganho = (metricas["acuracia"] - metricas["baseline_acuracia"]) * 100
        m1, m2, m3, m4, m5 = st.columns(5)
        m1.metric("Acurácia Baseline", f"{metricas['baseline_acuracia']:.2%}")
        m2.metric("Acurácia Modelo", f"{metricas['acuracia']:.2%}", delta=f"{ganho:+.2f} p.p.")
        m3.metric("ROC-AUC", f"{metricas['roc_auc']:.4f}")
        m4.metric("Recall (Sensibilidade)", f"{metricas['recall']:.2%}")
        m5.metric("F1-Score", f"{metricas['f1']:.4f}")
    else:
        st.info("Reexecute a última célula do notebook `02_modelagem.ipynb` para preencher as métricas de comparação e a matriz de confusão.")

    if "matriz_confusao" in metricas:
        st.divider()
        cm = np.array(metricas["matriz_confusao"])
        fig_cm = px.imshow(
            cm,
            text_auto="d",
            x=["Predito: No Prazo (0)", "Predito: Atraso (1)"],
            y=["Real: No Prazo (0)", "Real: Atraso (1)"],
            color_continuous_scale="Blues",
            labels={"x": "Classe Predita", "y": "Classe Real", "color": "Registros"},
        )
        fig_cm.update_layout(title="Matriz de Confusão no Conjunto de Teste")
        st.plotly_chart(fig_cm, use_container_width=True)