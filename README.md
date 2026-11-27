# Predição de Atrasos no Tratamento Oncológico (DataSUS)

Projeto de Ciência de Dados voltado à análise preditiva do tempo para início do tratamento oncológico no Sistema Único de Saúde (**DataSUS**), avaliando o risco de descumprimento do prazo legal de 60 dias (**Lei nº 12.732/2012**).

---

## Objetivo

Construir um pipeline reprodutível de engenharia de dados e aprendizado de máquina capaz de identificar, no momento do diagnóstico, pacientes com alto risco de iniciar o tratamento após 60 dias (`ATRASO_60_DIAS = 1`), fornecendo métricas confiáveis para apoio à gestão em saúde pública.

---

## Estrutura do Projeto

```text
datasus-oncology-br/
├── data/                              # Diretório de dados (ignorado pelo Git)
│   ├── 1_bruto/                       # Dados originais (DataSUS e IBGE)
│   ├── 2_tratado/                     # Base limpa e sem vazamento de dados
│   ├── 3_integracao/                  # Base enriquecida com coordenadas geográficas
│   ├── 4_features/                    # Base final com engenharia de atributos
│   └── 5_split/                       # Conjuntos estratificados de treino (70%) e teste (30%)
├── notebooks/
│   └── 01_linha_base.ipynb            # Análise da distribuição do alvo e modelos Baseline
├── src/
│   ├── 01_ingestao.py                 # Validação da base principal e download de municípios
│   ├── 02_limpeza.py                  # Filtro de inconsistências, criação do alvo e remoção de leakage
│   ├── 03_integracao.py               # Cruzamento geográfico via código IBGE (6 dígitos)
│   ├── 04_atributos.py                # Engenharia de atributos clínicos, temporais e logísticos
│   └── 05_split.py                    # Divisão estratificada (70/30) com validação de segurança
├── requirements.txt                   # Dependências do ambiente Python
└── README.md
```

---

## Configuração do Ambiente

### 1. Clonar o Repositório

```bash
git clone https://github.com/MaiccGms8/datasus-oncology-br.git
cd datasus-oncology-br
```

### 2. Criar Ambiente Virtual e Instalar Dependências

```bash
python -m venv .venv
source .venv/bin/activate  # Linux/macOS
# .venv\Scripts\activate   # Windows

pip install -r requirements.txt
```

### 3. Obter a Base de Dados Principal

Devido ao tamanho dos arquivos CSV, os dados não são versionados no repositório.

1. Acesse o dataset no Kaggle: [Oncology Treatment DataSUS Brazil (2013–2023)](https://www.kaggle.com/datasets/lhucastenorio/oncology-treatment-datasus-brazil-20132023).
2. Baixe e descompacte o arquivo principal.
3. Renomeie-o para `oncological_panel_datasus.csv` e salve dentro de:

```text
data/1_bruto/oncological_panel_datasus.csv
```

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
   * Remove registros sem tempo de tratamento ou com valores inconsistentes (`TEMPO_TRAT < 0` ou `TEMPO_TRAT > 5000`), reduzindo a base de 995.374 para **562.389 registros válidos**.
   * Cria a variável-alvo binária `ATRASO_60_DIAS` (`1` se `TEMPO_TRAT > 60`, caso contrário `0`).
   * Remove imediatamente variáveis futuras do momento do tratamento (`TEMPO_TRAT`, `DT_TRAT`, `ANO_TRATAM`, `ANOMES_TRA`) para evitar **vazamento de dados (*data leakage*)**.
3. **Integração (`03_integracao.py`):**
   * Normaliza os códigos IBGE para 6 dígitos e cruza o município de residência (`MUN_RESID`) com a base de municípios (`validate='many_to_one'`), incorporando `latitude`, `longitude` e indicador de `capital` com 100% de correspondência.
4. **Engenharia de Atributos (`04_atributos.py`):**
   * Calcula a `IDADE` no diagnóstico (filtrando outliers `< 0` ou `> 115` anos) e categoriza em `FAIXA_ETARIA`.
   * Extrai componentes temporais (`MES_DIAG`, `DIA_SEMANA_DIAG`) e descarta datas brutas.
   * Cria indicadores de deslocamento assistencial: `DESLOCOU_MUNICIPIO` e `DESLOCOU_ESTADO` (comparando residência e local de tratamento).
5. **Divisão Treino/Teste (`05_split.py`):**
   * Executa uma verificação automatizada contra colunas de vazamento.
   * Realiza o particionamento estratificado (`random_state=42`), mantendo exatamente **44,99%** de casos de atraso em ambas as partições:
     * **Treino:** 393.672 registros (70%)
     * **Teste:** 168.717 registros (30%)

---

## Linha de Base (*Baseline*) e Métricas

O notebook `notebooks/01_linha_base.ipynb` avalia classificadores ingênuos (`DummyClassifier`) para estabelecer o piso mínimo de desempenho. Como o custo de falsos negativos (deixar de detectar um paciente em risco de atraso) é crítico na saúde pública, o projeto prioriza **Recall**, **F1-Score (Classe 1)**, **ROC-AUC** e **PR-AUC** em vez da acurácia isolada.