# Declaração de uso de inteligência artificial

| Ferramenta | Finalidade | Partes afetadas | Como foi revisado e validado |
|---|---|---|---|
| Claude (Anthropic) | Sugestão do tema e da mudança para goniometria; estrutura do repositório; código base dos módulos; testes automáticos; pesquisa dos valores de referência; rascunho da documentação e dos slides | `src/`, `app.py`, `scripts/`, `tests/`, `README.md`, `docs/`, slides | Cada integrante leu e testou a própria parte antes do commit; os 42 testes automáticos foram executados; o app foi aberto e testado nos computadores da equipe; os valores de referência foram conferidos no Manual de Goniometria (Marques, 2003) |
| Claude (Anthropic) | Execução dos testes de métricas e **marcação manual dos pontos** usada como referência (`docs/anotacao_manual.md`) | `data_samples/`, `docs/results/`, `docs/relatorio_testes.md` | Método e coordenadas registrados para conferência; a referência é declarada como feita com ajuda de IA e com incerteza de ±5° a ±8° |

## Alterações feitas pela equipe depois da versão inicial

| Integrante | Alteração |
|---|---|
| Wanderson Rodrigues | `scripts/evaluate.py`: gravação das imagens de resultado compatível com pastas com acento no Windows e leitura do CSV salvo pelo Excel (`utf-8-sig`). `src/storage/sessions.py`: código do paciente lido como texto (evita que "001" vire 1) |
| Vitor Alexandre Laboissiere Pereira | Montagem e correção do repositório; README final |
| Marcelo Mendes Bastos | _(descrever, se houver)_ |
| George Panayotis | _(descrever, se houver)_ |
