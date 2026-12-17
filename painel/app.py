import joblib
import pandas as pd
import numpy as np
import plotly.express as px
import streamlit as st
from pathlib import Path

# Configuração da página
st.set_page_config(
    page_title="Painel Oncológico | Monitoramento dos 60 dias",
    page_icon="🏥",
    layout="wide",
)

BASE_DIR = Path(__file__).resolve().parent
ROOT_DIR = BASE_DIR.parent
ARQUIVO_MODELO = ROOT_DIR / "models" / "modelo_atraso_oncologico.joblib"
ARQUIVO_DADOS = ROOT_DIR / "data" / "5_split" / "oncological_panel_teste.csv"
ARQUIVO_BRUTO = ROOT_DIR / "data" / "1_bruto" / "oncological_panel_datasus.csv"
ARQUIVO_TEMPO_RESUMO = ROOT_DIR / "data" / "5_split" / "tempo_mediano_resumo.csv"

# Mapeamento de códigos IBGE -> Sigla UF
MAPA_UF = {
    "11": "RO", "12": "AC", "13": "AM", "14": "RR", "15": "PA", "16": "AP", "17": "TO",
    "21": "MA", "22": "PI", "23": "CE", "24": "RN", "25": "PB", "26": "PE", "27": "AL",
    "28": "SE", "29": "BA", "31": "MG", "32": "ES", "33": "RJ", "35": "SP", "41": "PR",
    "42": "SC", "43": "RS", "50": "MS", "51": "MT", "52": "GO", "53": "DF",
}

# Mapeamento Sigla UF -> Grande Região
MAPA_REGIAO = {
    "AC": "Norte", "AP": "Norte", "AM": "Norte", "PA": "Norte", "RO": "Norte", "RR": "Norte", "TO": "Norte",
    "AL": "Nordeste", "BA": "Nordeste", "CE": "Nordeste", "MA": "Nordeste", "PB": "Nordeste",
    "PE": "Nordeste", "PI": "Nordeste", "RN": "Nordeste", "SE": "Nordeste",
    "DF": "Centro-Oeste", "GO": "Centro-Oeste", "MT": "Centro-Oeste", "MS": "Centro-Oeste",
    "ES": "Sudeste", "MG": "Sudeste", "RJ": "Sudeste", "SP": "Sudeste",
    "PR": "Sul", "RS": "Sul", "SC": "Sul",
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


def adicionar_rodape(fig, texto_rodape: str, margem_inferior: int = 110):
    """Padroniza os gráficos em tema escuro e inclui fonte/período no rodapé."""
    fig.update_layout(
        margin=dict(l=45, r=30, t=65, b=margem_inferior),
        font=dict(family="Arial, sans-serif", color="#EAEAEA", size=12),
        paper_bgcolor="#111111",
        plot_bgcolor="#111111",
        title_font=dict(size=17, color="#FFFFFF"),
        legend=dict(
            orientation="h", yanchor="bottom", y=1.02,
            xanchor="left", x=0, font=dict(color="#EAEAEA")
        ),
    )
    fig.update_xaxes(color="#D8D8D8", gridcolor="#292929", zerolinecolor="#444444")
    fig.update_yaxes(color="#D8D8D8", gridcolor="#292929", zerolinecolor="#444444")
    fig.add_annotation(
        text=texto_rodape,
        xref="paper", yref="paper", x=0, y=-0.31,
        showarrow=False, xanchor="left", yanchor="top",
        align="left", font=dict(size=10, color="#BDBDBD"),
    )
    return fig


@st.cache_resource
def carregar_modelo():
    if not ARQUIVO_MODELO.exists():
        return None
    return joblib.load(ARQUIVO_MODELO)


@st.cache_data
def carregar_dados():
    """Carrega todos os registros para que os indicadores não sejam amostrais."""
    if not ARQUIVO_DADOS.exists():
        return None
    df = pd.read_csv(ARQUIVO_DADOS, low_memory=False)
    df["UF_SIGLA"] = (
        df["UF_RESID"]
        .astype(str)
        .str.split(".")
        .str[0]
        .map(MAPA_UF)
        .fillna(df["UF_RESID"].astype(str))
    )
    df["REGIAO"] = df["UF_SIGLA"].map(MAPA_REGIAO).fillna("Não Informada")
    df["ATRASO_60_DIAS"] = pd.to_numeric(df["ATRASO_60_DIAS"], errors="coerce")
    df["STATUS_ATRASO"] = df["ATRASO_60_DIAS"].map({0: "No Prazo (≤ 60 dias)", 1: "Atraso (> 60 dias)"})
    return df


@st.cache_data
def carregar_tempo_mediano_bruto():
    """Carrega TEMPO_TRAT da base bruta (local) ou do resumo pré-calculado (online)."""
    if ARQUIVO_BRUTO.exists():
        df_b = pd.read_csv(
            ARQUIVO_BRUTO,
            usecols=["TEMPO_TRAT", "ANO_DIAGN", "UF_RESID"],
            low_memory=False,
        )
        df_b["TEMPO_TRAT"] = pd.to_numeric(df_b["TEMPO_TRAT"], errors="coerce")
        df_b = df_b[
            df_b["TEMPO_TRAT"].notna()
            & np.isfinite(df_b["TEMPO_TRAT"])
            & (df_b["TEMPO_TRAT"] >= 0)
            & (df_b["TEMPO_TRAT"] != 99999)
        ].copy()
        df_b["UF_SIGLA"] = (
            df_b["UF_RESID"]
            .astype(str)
            .str.split(".")
            .str[0]
            .map(MAPA_UF)
            .fillna(df_b["UF_RESID"].astype(str))
        )
        return df_b, "bruto"

    if ARQUIVO_TEMPO_RESUMO.exists():
        df_r = pd.read_csv(ARQUIVO_TEMPO_RESUMO)
        return df_r, "resumo"

    return None, None


def formatar_decimal(valor, casas=1):
    """Formata números no padrão brasileiro, sem alterar os valores calculados."""
    return f"{valor:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def formatar_uf(codigo):
    cod_str = str(codigo).split(".")[0]
    sigla = MAPA_UF.get(cod_str, "")
    return f"{sigla} ({cod_str})" if sigla else cod_str


artefato = carregar_modelo()
df = carregar_dados()

if artefato is None:
    st.error("Arquivo `models/modelo_atraso_oncologico.joblib` não encontrado. Execute o notebook `02_modelagem.ipynb` primeiro.")
    st.stop()

if df is None:
    st.error("Base de dados não encontrada em `data/5_split/oncological_panel_teste.csv`.")
    st.stop()

# Identidade visual do painel
st.markdown("""
<style>
    :root {
        --bg: #080A0D; --panel: #11151B; --panel2: #171D25;
        --text: #F3F5F7; --muted: #AAB4C0; --border: #28313C;
        --red: #F06464; --blue: #48A9C5; --accent: #69B7D0;
    }
    .stApp { background: radial-gradient(ellipse at 12% 0%, #14202A 0%, #080A0D 42%); color: var(--text); }
    [data-testid="stHeader"] { background: rgba(8,10,13,.92); }
    [data-testid="stSidebar"] { background: #0D1218; border-right: 1px solid var(--border); }
    [data-testid="stSidebar"] > div { background: transparent; }
    .block-container {
        padding-top: 4.5rem;
        padding-bottom: 3rem;
        max-width: 1500px;
    }
    h1, h2, h3, h4, p, label, [data-testid="stMarkdownContainer"] { color: var(--text); }
    h1 { font-weight: 800 !important; line-height: 1.14 !important; letter-spacing: -.035em; }
    h2, h3 { font-weight: 720 !important; letter-spacing: -.015em; }
    [data-testid="stMetric"] {
        background: linear-gradient(145deg, #171E27, #10151B);
        border: 1px solid #2A3541; border-radius: 15px;
        padding: 17px 18px; box-shadow: 0 8px 24px rgba(0,0,0,.22);
        min-height: 122px;
    }
    [data-testid="stMetricLabel"] { color: #B8C3CE !important; font-weight: 650; font-size: .86rem; }
    [data-testid="stMetricValue"] { color: #FFFFFF !important; font-weight: 800; font-size: clamp(1.05rem, 1.45vw, 1.55rem); white-space: normal; overflow-wrap: anywhere; }
    [data-testid="stMetricDelta"] { color: #C9D5DF !important; }
    [data-testid="stTabs"] { border-bottom: 1px solid var(--border); }
    [data-testid="stTabs"] button { color: #AEBAC6 !important; font-weight: 650; padding-top: .8rem; padding-bottom: .8rem; }
    [data-testid="stTabs"] button[aria-selected="true"] { color: #FFFFFF !important; border-bottom-color: var(--accent) !important; }
    [data-testid="stPlotlyChart"] { background: #11161D; border: 1px solid #27313C; border-radius: 15px; padding: 8px 8px 2px; }
    [data-testid="stCaptionContainer"], .section-note { color: #AAB5C0 !important; }
    .hero-kicker { color: #F07878; font-size: .76rem; font-weight: 800; letter-spacing: .14em; text-transform: uppercase; margin-bottom: .55rem; }
    .hero-note { color: #C2CCD6; font-size: 1.02rem; line-height: 1.65; margin-top: -.25rem; }
    div[data-testid="stAlert"] { border-radius: 13px; border: 1px solid #34404C; }
    hr { border-color: #29333E !important; margin: 1.5rem 0 !important; }
    input, textarea { color: #FFFFFF !important; }
    [data-baseweb="select"] > div, [data-baseweb="input"] > div, [data-baseweb="textarea"] > div { background: #151C24; border-color: #34404C; }
    [data-baseweb="popover"] [role="listbox"] { background: #151C24; }
    [data-testid="stSlider"] [data-baseweb="slider"] { padding-top: .4rem; }
    .stButton > button { border-radius: 10px; font-weight: 700; min-height: 2.8rem; }
    .stButton > button[kind="primary"] { background: #287D98; border: 1px solid #3A9AB7; color: white; }
    .stButton > button[kind="primary"]:hover { background: #3292AE; border-color: #66C0D8; }
    [data-testid="stDataFrame"] { border: 1px solid var(--border); border-radius: 12px; }
</style>
""", unsafe_allow_html=True)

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

# Indicadores de atraso consideram somente registros com desfecho conhecido.
df_indicadores = df_filtrado.dropna(subset=["ATRASO_60_DIAS"]).copy()

# Período e rodapé padrão para os gráficos
if not df_filtrado.empty and df_filtrado["ANO_DIAGN"].notna().any():
    ano_min = int(df_filtrado["ANO_DIAGN"].min())
    ano_max = int(df_filtrado["ANO_DIAGN"].max())
    texto_periodo = f"{ano_min}" if ano_min == ano_max else f"{ano_min}–{ano_max}"
else:
    texto_periodo = "Não disponível"

RODAPE_DATASUS = (
    (
        f"Fonte: Painel Oncológico – DATASUS | Lei nº 12.732/2012 | "
        f"Ano do diagnóstico: {texto_periodo} | Registros: {len(df_filtrado):,} | "
        "Data de extração: não informada no arquivo"
    ).replace(",", ".")
)

# Cálculos principais para títulos orientados à conclusão
total_pacientes = len(df_indicadores)
taxa_atraso = df_indicadores["ATRASO_60_DIAS"].mean() * 100 if total_pacientes > 0 else 0.0

atraso_uf = (
    df_indicadores.groupby("UF_SIGLA")["ATRASO_60_DIAS"]
    .agg(Taxa_Atraso=lambda x: x.mean() * 100, Total="count")
    .reset_index()
    .sort_values(["Taxa_Atraso", "Total"], ascending=[False, False])
)
atraso_regiao = (
    df_indicadores.groupby("REGIAO")["ATRASO_60_DIAS"]
    .agg(Taxa_Atraso=lambda x: x.mean() * 100, Total="count")
    .reset_index()
    .sort_values(["Taxa_Atraso", "Total"], ascending=[False, False])
)

uf_pior = atraso_uf.iloc[0]["UF_SIGLA"] if not atraso_uf.empty else "N/D"
taxa_uf_pior = float(atraso_uf.iloc[0]["Taxa_Atraso"]) if not atraso_uf.empty else 0.0
regiao_pior = atraso_regiao.iloc[0]["REGIAO"] if not atraso_regiao.empty else "N/D"
taxa_regiao_pior = float(atraso_regiao.iloc[0]["Taxa_Atraso"]) if not atraso_regiao.empty else 0.0

# Cabeçalho orientado ao principal achado
st.markdown('<div class="hero-kicker">Painel de monitoramento • Saúde pública</div>', unsafe_allow_html=True)
if total_pacientes > 0:
    st.title(f"{formatar_decimal(taxa_atraso)}% dos pacientes ultrapassam o prazo legal de 60 dias")
    st.markdown(
        f'<p class="hero-note">A maior proporção estadual foi observada em '
        f'<b>{uf_pior}</b> ({formatar_decimal(taxa_uf_pior)}%), enquanto a região com maior taxa foi '
        f'<b>{regiao_pior}</b> ({formatar_decimal(taxa_regiao_pior)}%).</p>',
        unsafe_allow_html=True,
    )
else:
    st.title("Monitoramento Oncológico SUS")
    st.warning("Não há registros para os filtros selecionados. Ajuste os filtros para visualizar os indicadores.")

st.caption(
    (
        f"Fonte: Painel Oncológico DATASUS • Período do diagnóstico: {texto_periodo} • "
        f"Registros com desfecho conhecido: {total_pacientes:,} • "
        "Arquivo analítico: oncological_panel_teste.csv (conjunto de teste; não equivale necessariamente à base completa)"
    ).replace(",", ".")
)

# Abas principais
aba_eda, aba_pred, aba_modelo = st.tabs(
    [" Panorama & Geografia", " Simulador de Risco", " Avaliação do Modelo"]
)

# ABA 1: PANORAMA EPIDEMIOLÓGICO
with aba_eda:
    # Tempo mediano calculado na base bruta (local) ou no resumo (online).
    df_tempo, origem_tempo = carregar_tempo_mediano_bruto()
    qtd_tempo = 0
    qtd_tempo_zero = 0

    if df_tempo is not None:
        if anos_selecionados:
            df_tempo = df_tempo[df_tempo["ANO_DIAGN"].isin(anos_selecionados)]
        if ufs_selecionadas:
            df_tempo = df_tempo[df_tempo["UF_SIGLA"].isin(ufs_selecionadas)]

        if not df_tempo.empty:
            if origem_tempo == "bruto":
                tempo_mediano = float(df_tempo["TEMPO_TRAT"].median())
                qtd_tempo = len(df_tempo)
                qtd_tempo_zero = int((df_tempo["TEMPO_TRAT"] == 0).sum())
            else:
                tempo_mediano = float(df_tempo["TEMPO_TRAT_MEDIANO"].median())
        else:
            tempo_mediano = None
    else:
        tempo_mediano = None

    col1, col2, col3, col4, col5 = st.columns(5)
    col1.metric("Registros Analisados", f"{total_pacientes:,}".replace(",", "."))
    col2.metric("Taxa de Atraso (> 60d)", f"{formatar_decimal(taxa_atraso)}%")
    col3.metric(
        "Mediana diagnóstico–tratamento",
        f"{formatar_decimal(tempo_mediano, 0)} dias" if tempo_mediano is not None else "N/D",
        help=(
            "Mediana da coluna TEMPO_TRAT calculada na base bruta (local) ou na tabela "
            "agregada pré-calculada (online). Valores zero foram mantidos; o código sentinela 99999 foi excluído."
        ),
    )
    col4.metric("UF com Maior Atraso", f"{uf_pior} ({formatar_decimal(taxa_uf_pior)}%)")
    col5.metric("Região com Maior Atraso", f"{regiao_pior} ({formatar_decimal(taxa_regiao_pior)}%)")

    if tempo_mediano is not None:
        if origem_tempo == "bruto":
            st.caption(
                f"Mediana calculada em {qtd_tempo:,} registros da base bruta; "
                f"{qtd_tempo_zero:,} registro(s) apresentam TEMPO_TRAT igual a zero. ".replace(",", ".")
                + "Zeros foram mantidos; 99999 foi tratado como sentinela e excluído."
            )
        else:
            st.caption(
                "Mediana estimada a partir da tabela agregada pré-calculada "
                "(tempo_mediano_resumo.csv por ano e UF; base bruta não versionada no repositório)."
            )
    else:
        st.caption(
            "Mediana diagnóstico–tratamento indisponível "
            "(base bruta e resumo pré-calculado ausentes)."
        )

    st.divider()

    c1, c2 = st.columns(2)

    with c1:
        if taxa_atraso >= 50:
            titulo_pizza = f"Maioria ({formatar_decimal(taxa_atraso)}%) inicia o tratamento após o prazo legal"
        else:
            titulo_pizza = f"{formatar_decimal(100 - taxa_atraso)}% iniciam no prazo, mas {formatar_decimal(taxa_atraso)}% sofrem atraso"

        st.subheader(titulo_pizza)
        dist_alvo = df_indicadores["STATUS_ATRASO"].value_counts().reset_index()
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
        fig_pizza.update_traces(textposition="inside", textinfo="percent+label", hole=0.52)
        adicionar_rodape(fig_pizza, RODAPE_DATASUS)
        st.plotly_chart(fig_pizza, width="stretch")

    with c2:
        if "FAIXA_ETARIA" in df_filtrado.columns:
            ordem_faixas = ["0-18", "19-30", "31-40", "41-50", "51-60", "61-70", "71-80", "80+"]
            atraso_idade = (
                df_indicadores.groupby("FAIXA_ETARIA", observed=False)["ATRASO_60_DIAS"]
                .mean()
                .mul(100)
                .reset_index()
            )
            atraso_idade["FAIXA_ETARIA"] = pd.Categorical(
                atraso_idade["FAIXA_ETARIA"], categories=ordem_faixas, ordered=True
            )
            atraso_idade = atraso_idade.sort_values("FAIXA_ETARIA").dropna()
            col_faixa = "FAIXA_ETARIA"
        else:
            df_temp = df_indicadores.copy()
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
            col_faixa = "FAIXA_CALC"

        if not atraso_idade.empty:
            linha_max_idade = atraso_idade.loc[atraso_idade["ATRASO_60_DIAS"].idxmax()]
            st.subheader(
                f"Faixa {linha_max_idade[col_faixa]} anos concentra o maior atraso "
                f"({linha_max_idade['ATRASO_60_DIAS']:.1f}%)"
            )
        else:
            st.subheader("Taxa de atraso por faixa etária")

        fig_idade = px.bar(
            atraso_idade,
            x=col_faixa,
            y="ATRASO_60_DIAS",
            labels={col_faixa: "Faixa Etária", "ATRASO_60_DIAS": "% com Atraso"},
            color="ATRASO_60_DIAS",
            color_continuous_scale="Reds",
        )
        fig_idade.update_layout(
            coloraxis_showscale=False,
            yaxis_title="Pacientes com atraso (%)",
            xaxis_title="Faixa etária",
            yaxis=dict(gridcolor="#2B3540", zeroline=False),
        )
        adicionar_rodape(fig_idade, RODAPE_DATASUS)
        st.plotly_chart(fig_idade, width="stretch")

    # Comparativo por UF e por Região
    g1, g2 = st.columns([2, 1])

    with g1:
        st.subheader(f"{uf_pior} lidera a taxa de atraso no país ({formatar_decimal(taxa_uf_pior)}%)")
        fig_uf = px.bar(
            atraso_uf,
            x="UF_SIGLA",
            y="Taxa_Atraso",
            hover_data=["Total"],
            labels={"UF_SIGLA": "UF de Residência", "Taxa_Atraso": "Taxa de Atraso (%)"},
            color="Taxa_Atraso",
            color_continuous_scale="RdYlBu_r",
        )
        fig_uf.update_layout(
            xaxis_title="Unidade da Federação", yaxis_title="Pacientes com atraso (%)",
            yaxis=dict(gridcolor="#2B3540", zeroline=False),
        )
        adicionar_rodape(fig_uf, RODAPE_DATASUS)
        st.plotly_chart(fig_uf, width="stretch")

    with g2:
        st.subheader(f"Região {regiao_pior} tem o maior atraso ({formatar_decimal(taxa_regiao_pior)}%)")
        fig_regiao = px.bar(
            atraso_regiao,
            x="REGIAO",
            y="Taxa_Atraso",
            hover_data=["Total"],
            labels={"REGIAO": "Região", "Taxa_Atraso": "Taxa de Atraso (%)"},
            color="Taxa_Atraso",
            color_continuous_scale="RdYlBu_r",
        )
        fig_regiao.update_layout(
            coloraxis_showscale=False,
            xaxis_title="Grande Região", yaxis_title="Pacientes com atraso (%)",
            yaxis=dict(gridcolor="#2B3540", zeroline=False),
        )
        adicionar_rodape(fig_regiao, RODAPE_DATASUS)
        st.plotly_chart(fig_regiao, width="stretch")

    if {"latitude", "longitude"}.issubset(df_filtrado.columns):
        st.subheader(f"Concentração geográfica dos casos — destaque crítico em {uf_pior} ({regiao_pior})")
        # A amostragem é usada somente para desenhar o mapa; não afeta os indicadores.
        dados_mapa = df_filtrado.dropna(subset=["latitude", "longitude"])
        amostra_mapa = dados_mapa.sample(
            n=min(5000, len(dados_mapa)), random_state=42
        ) if not dados_mapa.empty else dados_mapa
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
            map_style="carto-darkmatter",
            opacity=0.6,
        )
        adicionar_rodape(
            fig_mapa,
            f"{RODAPE_DATASUS} | Amostra exibida no mapa: {len(amostra_mapa):,} pontos".replace(",", "."),
        )
        st.plotly_chart(fig_mapa, width="stretch")

    # Síntese interpretativa dos resultados filtrados
    st.divider()
    st.header("Conclusão dos dados")
    if total_pacientes > 0:
        if tempo_mediano is not None:
            if origem_tempo == "bruto":
                tempo_texto = (
                    f"A mediana do tempo entre diagnóstico e tratamento foi de **{formatar_decimal(tempo_mediano, 0)} dias**. "
                    f"Esse indicador é calculado separadamente, a partir de {qtd_tempo:,} registros da base bruta."
                ).replace(",", ".")
            else:
                tempo_texto = (
                    f"A mediana do tempo entre diagnóstico e tratamento foi estimada em **{formatar_decimal(tempo_mediano, 0)} dias**, "
                    "a partir da tabela agregada pré-calculada (`tempo_mediano_resumo.csv`)."
                )
        else:
            tempo_texto = "O tempo mediano não pôde ser calculado para os filtros selecionados."

        st.markdown(
            f"""
            A análise considera **{formatar_decimal(total_pacientes, 0)} registros com informação de atraso**. Desse total, **{formatar_decimal(taxa_atraso)}%** ultrapassaram o prazo legal de 60 dias.

            Entre as unidades da Federação, **{uf_pior}** apresentou a maior proporção de atrasos (**{formatar_decimal(taxa_uf_pior)}%**). Na comparação entre grandes regiões, o maior indicador foi observado no **{regiao_pior}** (**{formatar_decimal(taxa_regiao_pior)}%**).

            {tempo_texto}

            *A maior taxa representa a maior proporção dentro dos registros analisados, não necessariamente o maior número absoluto de pacientes. Os indicadores de atraso são calculados sobre o conjunto de teste e variam conforme os filtros selecionados. A mediana utiliza a base bruta (ou seu resumo pré-calculado na versão online) e deve ser interpretada como um indicador separado.*
            """
        )
    else:
        st.info("Não há dados suficientes para produzir uma conclusão com os filtros atuais.")


# ABA 2: SIMULADOR DE RISCO INDIVIDUAL
with aba_pred:
    st.subheader("Simulador de risco individual")
    st.markdown('<p class="section-note">Estime a probabilidade de atraso a partir das características informadas no momento do diagnóstico.</p>', unsafe_allow_html=True)
    st.info("Esta ferramenta apresenta uma estimativa do modelo, não substitui avaliação clínica ou decisão da regulação.")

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

        df_input[colunas_numericas] = artefato["imputer_num"].transform(df_input[colunas_numericas])
        for col in colunas_categoricas:
            df_input[col] = (
                df_input[col]
                .astype(str)
                .replace("nan", "NAO_INFORMADO")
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
                    "**Alto Risco de Atraso (> 60 dias):** Recomenda-se priorização na regulação "
                    "e monitoramento ativo do agendamento terapêutico."
                )
            else:
                st.success(
                    "**Baixo Risco de Atraso (≤ 60 dias):** Perfil compatível com início "
                    "de tratamento dentro do prazo legal."
                )

# ABA 3: DESEMPENHO DO MODELO
with aba_modelo:
    st.subheader("Desempenho preditivo")
    st.markdown('<p class="section-note">Indicadores de avaliação do modelo no conjunto de teste.</p>', unsafe_allow_html=True)
    metricas = artefato.get("metricas", {})

    if "baseline_acuracia" in metricas:
        ganho = (metricas["acuracia"] - metricas["baseline_acuracia"]) * 100
        st.subheader(
            f"Modelo {artefato.get('modelo_nome', '')} supera o baseline em {ganho:+.2f} p.p. de acurácia"
        )
        m1, m2, m3, m4, m5 = st.columns(5)
        m1.metric("Acurácia Baseline", f"{metricas['baseline_acuracia']:.2%}")
        m2.metric("Acurácia Modelo", f"{metricas['acuracia']:.2%}", delta=f"{ganho:+.2f} p.p.")
        m3.metric("ROC-AUC", f"{metricas['roc_auc']:.4f}")
        m4.metric("Recall (Sensibilidade)", f"{metricas['recall']:.2%}")
        m5.metric("F1-Score", f"{metricas['f1']:.4f}")
    else:
        st.subheader(f"Desempenho do Modelo: {artefato.get('modelo_nome', '')}")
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
        fig_cm.update_layout(title="Matriz de confusão no conjunto de teste")
        adicionar_rodape(fig_cm, RODAPE_DATASUS)
        st.plotly_chart(fig_cm, width="stretch")