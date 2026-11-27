import pandas as pd
from pathlib import Path

# Configuração de caminhos
ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"

# Caminhos de entrada
ARQUIVO_PAINEL = DATA_DIR / "2_tratado" / "oncological_panel_limpo.csv"
ARQUIVO_MUNICIPIOS = DATA_DIR / "1_bruto" / "municipios.csv"

# Caminho de saída
OUTPUT_DIR = DATA_DIR / "3_integracao"
ARQUIVO_SAIDA = OUTPUT_DIR / "oncological_panel_integrado.csv"


def integrar_dados():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    for arquivo in [ARQUIVO_PAINEL, ARQUIVO_MUNICIPIOS]:
        if not arquivo.exists():
            raise FileNotFoundError(f"Arquivo não encontrado: {arquivo}")

    print("Lendo as bases de dados...")
    painel_df = pd.read_csv(ARQUIVO_PAINEL, low_memory=False)
    municipios_df = pd.read_csv(ARQUIVO_MUNICIPIOS, low_memory=False)

    print(f"Dimensões Painel Oncológico: {painel_df.shape}")
    print(f"Dimensões Municípios: {municipios_df.shape}")

    # Tratamento da chave e seleção das colunas úteis
    print("\nAjustando código IBGE de 7 para 6 dígitos e filtrando colunas geográficas...")
    municipios_df['codigo_ibge_6'] = municipios_df['codigo_ibge'].astype(str).str[:6]
    
    colunas_mun = ['codigo_ibge_6', 'latitude', 'longitude', 'capital']
    municipios_reduzido = municipios_df[colunas_mun].drop_duplicates(subset=['codigo_ibge_6'])

    # Garante que a chave do painel esteja formatada como string limpa de 6 dígitos
    painel_df['MUN_RESID'] = (
        painel_df['MUN_RESID']
        .astype(str)
        .str.split('.')
        .str[0]
        .str.strip()
    )

    # Integração segura dos dados
    print("Realizando o cruzamento das tabelas pelo Município de Residência (MUN_RESID)...")
    df_integrado = pd.merge(
        painel_df,
        municipios_reduzido,
        left_on='MUN_RESID',
        right_on='codigo_ibge_6',
        how='left',
        validate='many_to_one'
    )

    # Remove a coluna de chave duplicada vinda da tabela secundária
    df_integrado.drop(columns=['codigo_ibge_6'], inplace=True)

    sem_match = df_integrado['latitude'].isna().sum()
    print(f"Pacientes sem correspondência geográfica: {sem_match} ({sem_match / len(df_integrado):.2%})")
    print(f"Dimensões da Base Integrada: {df_integrado.shape}")

    # Exportação
    print(f"\nSalvando resultado final em: {ARQUIVO_SAIDA}")
    df_integrado.to_csv(ARQUIVO_SAIDA, index=False)
    print("Integração concluída com sucesso!")


if __name__ == "__main__":
    integrar_dados()