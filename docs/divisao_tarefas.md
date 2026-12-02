# Divisão de tarefas e cronograma

Entrega: **04/12/2026**. Cada integrante faz commits **do próprio trabalho**,
do próprio computador (ver o plano de commits).

| Integrante | Responsabilidade | Arquivos principais | Na apresentação, explica |
|---|---|---|---|
| 1 — Vitor Alexandre Laboissiere Pereira | Aquisição, pré-processamento e tratamento de erros | `src/acquisition/`, `src/preprocessing/`, `tests/test_entradas.py`, `tests/test_preprocessing.py` | Entradas, validação e operações de pré-processamento |
| 2 — Marcelo Mendes Bastos | Pose, ângulo, conversão para ADM e tentativas | `src/models/`, `tests/test_movements.py` | Saída do MediaPipe, cálculo do ângulo, convenção goniométrica e referências |
| 3 — George Panayotis | Goniômetro virtual, camadas e interface | `src/visualization/`, `src/analyzer.py`, `app.py`, `.streamlit/`, `assets/fonts/`, `tests/test_visualizacao.py` | Mapeamento de coordenadas, desenho do goniômetro, transparência e interface |
| 4 — Wanderson Rodrigues | Ficha do paciente, métricas, testes e documentação | `src/storage/`, `src/metrics/`, `scripts/evaluate.py`, `tests/test_ficha.py`, `data_samples/`, `docs/`, `README.md` | Protocolo de testes, métricas, acertos, erros, limitações e privacidade |

## Cronograma

| Data | Marco |
|---|---|
| 28–29/11 | Repositório criado, rodada 1 de commits, app rodando em todos os PCs |
| 30/11 | Rodada 2 (Analyzer e interface); fotos e vídeos de teste gravados |
| 01–02/12 | Medição manual (goniômetro/transferidor), `evaluate.py`, prints de acertos e erros, melhorias próprias |
| 03/12 | README final, slides com métricas, vídeo de segurança, cópia de segurança |
| 04/12 | Entrega |
