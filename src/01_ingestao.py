from pathlib import Path
import urllib.request

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"

def executar_ingestao():
    print("Iniciando ingestão dos dados")
    
    pasta_destino = DATA_DIR / "1_bruto"
    pasta_destino.mkdir(parents=True, exist_ok=True)
    
    caminho_base_principal = pasta_destino / "oncological_panel_datasus.csv"
    caminho_base_secundaria = pasta_destino / "municipios.csv"
    
    if caminho_base_principal.exists():
        print(f"Base principal encontrada em {caminho_base_principal}")
    else:
        print(f"A base principal não foi encontrada em {caminho_base_principal}.")
        print(f"Coloque o arquivo oncological_panel_datasus.csv dentro de {pasta_destino}")
        
    url_municipios = "https://raw.githubusercontent.com/kelvins/Municipios-Brasileiros/main/csv/municipios.csv"
    print(f"Baixando base secundária de: {url_municipios}")
    try:
        urllib.request.urlretrieve(url_municipios, caminho_base_secundaria)
        print(f"Base secundária salva em {caminho_base_secundaria}")
    except Exception as e:
        print(f"Erro ao baixar a base secundária: {e}")

if __name__ == "__main__":
    executar_ingestao()