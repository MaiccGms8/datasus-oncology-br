import pandas as pd
import numpy as np
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"

def executar_limpeza():
    print("Iniciando limpeza dos dados")
    
    caminho_csv = DATA_DIR / "1_bruto" / "oncological_panel_datasus.csv"
    pasta_saida = DATA_DIR / "2_tratado"
    pasta_saida.mkdir(parents=True, exist_ok=True)
    caminho_salvamento = pasta_saida / "oncological_panel_limpo.csv"

    df = pd.read_csv(caminho_csv, low_memory=False)
    print(f"Dataset carregado: {df.shape[0]} linhas e {df.shape[1]} colunas.")

    # Limpando a coluna de tempo de tratamento (removendo negativos e > 5000 dias)
    df['TEMPO_TRAT'] = pd.to_numeric(df['TEMPO_TRAT'], errors='coerce')
    df.loc[(df['TEMPO_TRAT'] < 0) | (df['TEMPO_TRAT'] > 5000), 'TEMPO_TRAT'] = np.nan
    
    df = df.dropna(subset=['TEMPO_TRAT']).copy()
    print(f"Registros válidos após filtro de TEMPO_TRAT: {len(df)}")

    # Criação da variável-alvo ATRASO_60_DIAS
    df['ATRASO_60_DIAS'] = (df['TEMPO_TRAT'] > 60).astype(int)

    # Conversão das datas de diagnóstico
    df['DT_DIAG'] = pd.to_datetime(df['DT_DIAG'], format='%Y-%m-%d', errors='coerce')
    df['ANOMES_DIA'] = pd.to_datetime(df['ANOMES_DIA'].astype(str).str.slice(0, 6), format='%Y%m', errors='coerce')
    df = df.dropna(subset=['ANOMES_DIA'])

    # Remoção imediata de colunas futuras (Data Leakage)
    colunas_vazamento = ['TEMPO_TRAT', 'DT_TRAT', 'ANO_TRATAM', 'ANOMES_TRA']
    colunas_existentes = [c for c in colunas_vazamento if c in df.columns]
    df.drop(columns=colunas_existentes, inplace=True)
    print(f"Colunas de vazamento removidas: {colunas_existentes}")

    df.to_csv(caminho_salvamento, index=False)
    print(f"Base limpa salva com sucesso em: {caminho_salvamento}")

if __name__ == "__main__":
    executar_limpeza()