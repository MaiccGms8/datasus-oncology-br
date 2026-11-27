import pandas as pd
import numpy as np
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"

ARQUIVO_ENTRADA = DATA_DIR / "3_integracao" / "oncological_panel_integrado.csv"
OUTPUT_DIR = DATA_DIR / "4_features"
ARQUIVO_SAIDA = OUTPUT_DIR / "oncological_panel_features.csv"

def criar_atributos():
    if not ARQUIVO_ENTRADA.exists():
        raise FileNotFoundError(f"Arquivo não encontrado: {ARQUIVO_ENTRADA}. Rode o 03_integracao.py primeiro.")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    print(f"Lendo base integrada: {ARQUIVO_ENTRADA}")
    df = pd.read_csv(ARQUIVO_ENTRADA, low_memory=False)

    # Tratamento de datas e cálculo de idade
    for col in ['DT_NASC', 'DT_DIAG']:
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], errors='coerce')

    if 'DT_NASC' in df.columns and 'DT_DIAG' in df.columns:
        df['IDADE'] = (df['DT_DIAG'] - df['DT_NASC']).dt.days / 365.25
        # Filtra idades biologicamente impossíveis
        df.loc[(df['IDADE'] < 0) | (df['IDADE'] > 115), 'IDADE'] = np.nan
        df['IDADE'] = df['IDADE'].round()

        bins = [0, 18, 30, 40, 50, 60, 70, 80, 120]
        labels = ['0-18', '19-30', '31-40', '41-50', '51-60', '61-70', '71-80', '80+']
        df['FAIXA_ETARIA'] = pd.cut(df['IDADE'], bins=bins, labels=labels, right=False).astype(str)
        df.loc[df['FAIXA_ETARIA'] == 'nan', 'FAIXA_ETARIA'] = np.nan

    # Padrões temporais
    if 'DT_DIAG' in df.columns:
        df['MES_DIAG'] = df['DT_DIAG'].dt.month
        df['DIA_SEMANA_DIAG'] = df['DT_DIAG'].dt.dayofweek

    # Features de deslocamento assistencial (Domain Knowledge)
    if 'MUN_RESID' in df.columns and 'MUN_TRATAM' in df.columns:
        mun_resid = df['MUN_RESID'].astype(str).str.split('.').str[0]
        mun_trat = df['MUN_TRATAM'].astype(str).str.split('.').str[0]
        df['DESLOCOU_MUNICIPIO'] = (mun_resid != mun_trat).astype(int)

    if 'UF_RESID' in df.columns and 'UF_TRATAM' in df.columns:
        df['DESLOCOU_ESTADO'] = (df['UF_RESID'] != df['UF_TRATAM']).astype(int)

    # Integridade da variável alvo (sem imputar zeros falsos)
    df['ATRASO_60_DIAS'] = pd.to_numeric(df['ATRASO_60_DIAS'], errors='coerce')
    df = df.dropna(subset=['ATRASO_60_DIAS']).copy()
    df['ATRASO_60_DIAS'] = df['ATRASO_60_DIAS'].astype(int)

    # Remoção de colunas brutas/desnecessárias
    colunas_para_remover = ['Unnamed: 0', 'DT_NASC', 'DT_DIAG', 'ANOMES_DIA']
    colunas_existentes_remover = [c for c in colunas_para_remover if c in df.columns]
    df.drop(columns=colunas_existentes_remover, inplace=True)

    print(f"Dimensões finais com features: {df.shape}")
    df.to_csv(ARQUIVO_SAIDA, index=False)
    print(f"Base salva em: {ARQUIVO_SAIDA}")

if __name__ == "__main__":
    criar_atributos()