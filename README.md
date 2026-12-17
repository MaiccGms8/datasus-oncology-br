# Predição de Atrasos no Tratamento Oncológico (DataSUS)

[![Streamlit App](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://datasus-oncology-br.streamlit.app)

Projeto de Ciência de Dados voltado à análise preditiva do tempo para início do tratamento oncológico no Sistema Único de Saúde (**DataSUS**), avaliando o risco de descumprimento do prazo legal de 60 dias (**Lei nº 12.732/2012**).

🔗 **Acesse o painel interativo online:** [datasus-oncology-br.streamlit.app](https://datasus-oncology-br.streamlit.app)

---

## O que é o Produto (Objetivo e Público-Alvo)

Este produto é um pipeline reprodutível de engenharia de dados, aprendizado de máquina e visualização interativa voltado a **gestores do SUS, analistas de saúde pública e equipes de regulação oncológica**.

A ferramenta identifica, no momento do diagnóstico, pacientes com alto risco de iniciar o tratamento após o prazo legal de 60 dias (`ATRASO_60_DIAS = 1`). Com essas informações e indicadores geográficos, o leitor pode:

- **Priorizar o agendamento na fila de regulação** para perfis de maior risco estimado de atraso;
- **Monitorar UFs e grandes regiões** com maior proporção de descumprimento da Lei nº 12.732/2012;
- **Acompanhar o desempenho preditivo** do modelo em comparação com a linha de base.

---

## Estrutura do Projeto

```text
datasus-oncology-br/
├── data/                                # Diretório de dados
│   ├── 1_bruto/                         # Dados originais (ignorado pelo Git)
│   ├── 2_tratado/                       # Base limpa e sem leakage (ignorado pelo Git)
│   ├── 3_integracao/                    # Base com coordenadas geográficas (ignorado pelo Git)
│   ├── 4_features/                      # Base final com engenharia de atributos (ignorado pelo Git)
│   └── 5_split/                         # Partições estratificadas (70/30)
│       └── oncological_panel_teste.csv  # Base de teste (30%) versionada para o painel online
|       └── tempo_mediano_resumo.csv     # Mediana de TEMPO_TRAT por ano e UF
├── models/
│   └── modelo_atraso_oncologico.joblib  # Artefato do modelo Random Forest treinado
├── notebooks/
│   ├── 01_linha_base.ipynb              # Análise da distribuição do alvo e modelos Baseline
│   └── 02_modelagem.ipynb               # Treinamento, avaliação e seleção do modelo final
├── painel/
│   └── app.py                           # Aplicação web interativa em Streamlit
├── src/
│   ├── 01_ingestao.py                   # Validação da base principal e download de municípios
│   ├── 02_limpeza.py                    # Filtro de inconsistências, criação do alvo e remoção de leakage
│   ├── 03_integracao.py                 # Cruzamento geográfico via código IBGE (6 dígitos)
│   ├── 04_atributos.py                  # Engenharia de atributos clínicos, temporais e logísticos
│   └── 05_split.py                      # Divisão estratificada (70/30) com validação de segurança
├── requirements.txt                     # Dependências unificadas do pipeline e do painel (versões fixadas)
└── README.md
```

---

## Como Rodar Localmente

Siga os comandos na ordem abaixo, do clone até a abertura no navegador:

### 1. Clonar o repositório
```bash
git clone https://github.com/MaiccGms8/datasus-oncology-br.git
cd datasus-oncology-br
```

### 2. Criar e ativar o ambiente virtual
```bash
python -m venv .venv
source .venv/bin/activate  # Linux/macOS
# .venv\Scripts\activate   # Windows
```

### 3. Instalar as dependências
```bash
pip install -r requirements.txt
```

### 4. Iniciar o painel interativo (Streamlit)
```bash
streamlit run painel/app.py
```

Após executar o comando, o painel abrirá automaticamente no endereço local:
- **`http://localhost:8501`**

*(Para apenas rodar o painel localmente ou utilizar o modelo já treinado, **não é necessário baixar os dados brutos**, pois o artefato do modelo e a partição de teste já estão versionados no repositório.)*

---

## Dependências

Todas as dependências do pipeline e do painel estão listadas no arquivo `requirements.txt` na raiz do repositório, com **versões fixadas** para garantir reprodutibilidade no ambiente local e na publicação no Streamlit Community Cloud:

- `pandas`
- `numpy`
- `scikit-learn==1.9.1`
- `joblib`
- `matplotlib`
- `seaborn`
- `plotly`
- `streamlit`

---

## Os Dados

### Origem
- **Base principal:** Painel Oncológico do DataSUS (2013–2023), obtida via Kaggle — [Oncology Treatment DataSUS Brazil (2013–2023)](https://www.kaggle.com/datasets/lhucastenorio/oncology-treatment-datasus-brazil-20132023).
- **Base auxiliar de municípios:** `municipios.csv` (coordenadas geográficas e indicador de capital), baixada automaticamente na etapa de ingestão (`src/01_ingestao.py`).

### Versionamento e como obter a base bruta
Por questões de tamanho, as pastas intermediárias e a base bruta (`data/1_bruto/`, `data/2_tratado/`, `data/3_integracao/` e `data/4_features/`) estão no `.gitignore`. Apenas a partição de teste (`data/5_split/oncological_panel_teste.csv`, com 168.717 registros) está versionada para viabilizar o painel online.

Caso deseje reproduzir o pipeline desde o início:
1. Acesse o dataset no Kaggle: [Oncology Treatment DataSUS Brazil (2013–2023)](https://www.kaggle.com/datasets/lhucastenorio/oncology-treatment-datasus-brazil-20132023).
2. Baixe e descompacte o arquivo principal.
3. Renomeie-o para `oncological_panel_datasus.csv` e salve em:
   ```text
   data/1_bruto/oncological_panel_datasus.csv
   ```

> **Nota sobre o tempo mediano (`TEMPO_TRAT`):** A coluna `TEMPO_TRAT` é removida antes da modelagem para evitar *data leakage*. Localmente, quando `data/1_bruto/oncological_panel_datasus.csv` está presente, o painel lê apenas as colunas necessárias para exibir a mediana real. No ambiente online (onde apenas a base de teste está disponível), o card exibe `N/D` de forma segura.

---

## Execução do Pipeline de Dados

Execute os scripts sequencialmente a partir da raiz do projeto:

```bash
python src/01_ingestao.py
python src/02_limpeza.py
python src/03_integracao.py
python src/04_atributos.py
python src/05_split.py
```

### Detalhamento das Etapas

1. **Ingestão (`01_ingestao.py`):** Verifica a presença do painel oncológico em `data/1_bruto/` e realiza o download automático da base auxiliar de municípios brasileiros (`municipios.csv`).
2. **Limpeza (`02_limpeza.py`):**
   - Remove registros sem tempo de tratamento ou com valores inconsistentes (`TEMPO_TRAT < 0` ou `TEMPO_TRAT > 5000`), reduzindo a base de 995.374 para **562.389 registros válidos**.
   - Cria a variável-alvo binária `ATRASO_60_DIAS` (`1` se `TEMPO_TRAT > 60`, caso contrário `0`).
   - Remove imediatamente variáveis futuras do momento do tratamento (`TEMPO_TRAT`, `DT_TRAT`, `ANO_TRATAM`, `ANOMES_TRA`) para evitar **vazamento de dados (*data leakage*)**.
3. **Integração (`03_integracao.py`):**
   - Normaliza os códigos IBGE para 6 dígitos e cruza o município de residência (`MUN_RESID`) com a base de municípios (`validate='many_to_one'`), incorporando `latitude`, `longitude` e indicador de `capital` com 100% de correspondência.
4. **Engenharia de Atributos (`04_atributos.py`):**
   - Calcula a `IDADE` no diagnóstico (filtrando outliers `< 0` ou `> 115` anos) e categoriza em `FAIXA_ETARIA`.
   - Extrai componentes temporais (`MES_DIAG`, `DIA_SEMANA_DIAG`) e descarta datas brutas.
   - Cria indicadores de deslocamento assistencial: `DESLOCOU_MUNICIPIO` e `DESLOCOU_ESTADO` (comparando residência e local de tratamento).
5. **Divisão Treino/Teste (`05_split.py`):**
   - Executa uma verificação automatizada contra colunas de vazamento.
   - Realiza o particionamento estratificado (`random_state=42`), mantendo exatamente **44,99%** de casos de atraso em ambas as partições:
     - **Treino:** 393.672 registros (70%)
     - **Teste:** 168.717 registros (30%)

---

## O Modelo e Avaliação

A experimentação e o treinamento ficam documentados na pasta `notebooks/`:

- **Linha de Base (`notebooks/01_linha_base.ipynb`):** Avalia classificadores ingênuos (`DummyClassifier`) para estabelecer o piso mínimo de desempenho. Como o custo de falsos negativos (deixar de detectar um paciente em risco de atraso) é crítico na saúde pública, priorizam-se **Recall**, **F1-Score (Classe 1)**, **ROC-AUC** e **PR-AUC** em vez da acurácia isolada.
- **Modelagem Final (`notebooks/02_modelagem.ipynb`):** Treina e avalia modelos supervisionados sobre os dados processados, selecionando o **Random Forest** como melhor estimador (alcançando **57.613 verdadeiros positivos** e **61.086 verdadeiros negativos** na matriz de confusão do conjunto de teste).
- **Artefato do modelo:** `models/modelo_atraso_oncologico.joblib` (serializado via `joblib`, contendo o modelo treinado, imputadores, `scaler`, categorias aprendidas, referência de municípios e métricas de teste).
- **Data de treinamento:** Dezembro de 2026 (`scikit-learn==1.9.1`).
- **Notebook gerador:** `notebooks/02_modelagem.ipynb`.

---

## Painel Interativo (Streamlit)

A aplicação web em `painel/app.py` está hospedada no **Streamlit Community Cloud** e consome o artefato `models/modelo_atraso_oncologico.joblib` juntamente com a base de teste (`data/5_split/oncological_panel_teste.csv`).

- **Acesso Online:** [https://datasus-oncology-br.streamlit.app](https://datasus-oncology-br.streamlit.app)

### Funcionalidades do Painel
- **Panorama & Geografia:** Indicadores da base de teste (taxa de atraso, UF e região com maior atraso), distribuição por faixa etária, comparativo por UF/região, mapa interativo e síntese conclusiva com rodapé contendo fonte e período.
- **Simulador Individual de Risco:** Permite inserir dados demográficos, clínicos, temporais e de deslocamento geográfico de um paciente para estimar a probabilidade de início do tratamento ultrapassar 60 dias.
- **Avaliação do Modelo:** Exibe a comparação frente ao baseline, métricas de classificação (Acurácia, ROC-AUC, Recall, F1-Score) e a matriz de confusão no conjunto de teste.

> **Aviso de uso:** O painel apresenta estimativas estatísticas do modelo e não substitui avaliação clínica ou decisão técnica da equipe de regulação. No plano gratuito do Streamlit Community Cloud, o aplicativo hiberna após inatividade — recomenda-se abri-lo alguns minutos antes de apresentações ou demonstrações.