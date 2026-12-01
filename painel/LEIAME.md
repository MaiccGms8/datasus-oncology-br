# Painel de Predição — Atraso no Tratamento Oncológico (SUS)

Módulo de implantação web desenvolvido em **Streamlit** para estimar o risco de início de tratamento oncológico após 60 dias do diagnóstico (**Lei nº 12.732/2012**), integrado ao pipeline de Machine Learning do projeto `datasus-oncology-br`.

## Arquitetura da Pasta `painel/`

- `app.py`: Aplicação Streamlit com simulador interativo de risco, ajuste dinâmico de limiar operacional e visualização das métricas de validação/teste.
- `modelo.pkl`: Artefato serializado via `joblib` gerado na etapa de modelagem (`src/`), contendo o `Pipeline` (`ColumnTransformer` + `RandomForestClassifier`), categorias aprendidas, medianas de imputação, limiar ótimo e métricas de teste.
- `requirements_painel.txt`: Dependências isoladas para execução do painel.
- `LEIAME.md`: Instruções de integração e execução local.

## Como Executar Localmente

1. Ative o ambiente virtual do projeto na raiz do repositório:
   ```bash
   source .venv/bin/activate