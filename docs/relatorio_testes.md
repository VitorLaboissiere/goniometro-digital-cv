# Relatório de testes e métricas

Testes executados em 03/12/2026 com o código da branch `main`
(commit `8319309`), modelos MediaPipe Pose Landmarker *lite* e *full*.

## 1. Dados usados

| Arquivo | Origem | Vista | Uso |
|---|---|---|---|
| `joelho_uwo_01.mp4` (1920×1080, 24 fps, 382 quadros) | Health Education Media Library, Schulich School of Medicine and Dentistry (Western University), licença CC BY-NC 4.0 | De lado | Métricas de qualidade e desempenho |
| `joelho_uwo_02.mp4` (1920×1080, 24 fps, 488 quadros) | Mesma fonte | De frente | Exemplo de limitação |
| 10 quadros de `joelho_uwo_01.mp4` (`data_samples/joelho_uwo_01_q*.jpg`) | Extraídos do vídeo acima | De lado | Avaliação contra a referência manual |

Crédito: "Video by Schulich School of Medicine and Dentistry from the Health
Education Media Library is used under a CC BY-NC 4.0 License."

## 2. Referência ("valor real")

A referência foi obtida por **marcação manual dos pontos na imagem**, como
descrito em `docs/anotacao_manual.md`. A marcação foi feita com ajuda de IA
(Claude) e precisa ser lida com essa ressalva: não é uma medida com goniômetro
físico, e tem incerteza estimada de ±5° a ±8° (principalmente na posição do
quadril, escondido pelo short).

## 3. Qualidade: erro em relação à referência manual

Saída de `python scripts/evaluate.py` (cada quadro analisado como foto isolada):

| Métrica | Modelo lite | Modelo full |
|---|---|---|
| Quadros avaliados | 10 | 10 |
| Quadros em que o app mediu | 100% | 100% |
| Erro absoluto médio (MAE) | **11,7°** | **8,8°** |
| RMSE | 12,3° | 9,7° |
| Medições com erro até 5° | 10% | 10% |
| Medições com erro até 10° | 20% | 60% |
| Maior erro | 18,8° | 14,1° |

| Quadro | Arquivo | Quadril (x, y) | Joelho (x, y) | Tornozelo (x, y) | Manual | App lite | App full |
|---|---|---|---|---|---|---|---|
| 37 | `joelho_uwo_01_q037.jpg` | (906, 470) | (972, 628) | (787, 602) | 120.7° | 106.1° | 108.4° |
| 53 | `joelho_uwo_01_q053.jpg` | (909, 470) | (971, 628) | (784, 616) | 115.1° | 103.9° | 103.0° |
| 119 | `joelho_uwo_01_q119.jpg` | (906, 470) | (948, 628) | (767, 592) | 116.3° | 103.4° | 106.9° |
| 199 | `joelho_uwo_01_q199.jpg` | (908, 470) | (945, 635) | (766, 596) | 115.1° | 102.0° | 101.0° |
| 224 | `joelho_uwo_01_q224.jpg` | (912, 470) | (950, 640) | (776, 715) | 79.4° | 67.1° | 66.8° |
| 248 | `joelho_uwo_01_q248.jpg` | (910, 470) | (940, 664) | (947, 831) | 6.2° | 9.2° | 7.1° |
| 270 | `joelho_uwo_01_q270.jpg` | (906, 470) | (932, 632) | (751, 586) | 113.2° | 102.2° | 107.3° |
| 278 | `joelho_uwo_01_q278.jpg` | (908, 470) | (936, 628) | (752, 590) | 111.7° | 100.6° | 106.6° |
| 352 | `joelho_uwo_01_q352.jpg` | (909, 470) | (945, 628) | (764, 586) | 115.9° | 97.1° | 106.7° |
| 361 | `joelho_uwo_01_q361.jpg` | (910, 470) | (945, 635) | (759, 682) | 88.0° | 78.9° | 81.3° |

**Leitura dos resultados**

- **O app subestima a flexão do joelho de forma sistemática** (viés de cerca de
  −12° no lite e −9° no full). Na posição de repouso (quadro 248) o erro é
  pequeno (3°); ele aparece nas flexões grandes.
- **Causa principal:** o MediaPipe posiciona o ponto do joelho mais acima e
  mais para trás do que o centro da articulação quando o joelho está muito
  dobrado (ver `docs/results/manual_x_mediapipe_q037.png`). Com o ponto do
  joelho deslocado, a coxa parece menos inclinada e o ângulo diminui.
- **O modelo full reduz o erro** (MAE de 11,7° para 8,8°) porque coloca o
  joelho mais perto do centro da articulação.

## 4. Desempenho

Vídeo `joelho_uwo_01.mp4` completo (382 quadros), processado em 640 px no
maior lado, em uma máquina virtual com 2 núcleos de CPU (Intel Xeon 2,3 GHz), sem GPU. Em um notebook comum os valores devem ser parecidos ou melhores:

| Etapa | lite (ms/quadro) | full (ms/quadro) |
|---|---|---|
| Pré-processamento | 5,1 | 5,1 |
| Inferência (MediaPipe) | 15,0 | 20,2 |
| Interpretação (ângulo + tentativas) | 0,2 | 0,2 |
| Desenho | 2,5 | 2,9 |
| **Total** | **22,8** | **28,3** |
| **FPS de processamento** | **43,9** | **35,3** |

- Pessoa detectada em **100%** dos quadros nos dois vídeos.
- No notebook da equipe, os vídeos de teste foram processados a **77 FPS (13 ms por quadro)**, segundo o resumo exibido pelo próprio app.
- **Tentativas no vídeo de lado:** 5 flexões detectadas (picos de 99° a 106° no
  lite e de 103° a 110° no full), o mesmo número de repetições visíveis no vídeo.

## 5. Teste de pouca luz (efeito do CLAHE)

O vídeo de lado foi escurecido artificialmente (brilho multiplicado por 0,12
e 0,08, com ruído leve) e processado com e sem CLAHE (um a cada dois quadros):

| Brilho | Sem CLAHE | Com CLAHE (intensidade 3) |
|---|---|---|
| 12% do original | 100% dos quadros medidos | 100% |
| 8% do original | **93%** | **100%** |

Com a imagem muito escura, o CLAHE recuperou os quadros em que o modelo não
encontrava a pessoa (ver `docs/results/pouca_luz_sem_e_com_clahe.png`).

## 6. Limitações observadas

1. **Câmera de frente (`joelho_uwo_02.mp4`).** A flexão de joelho acontece
   no plano lateral; de frente, o ângulo 2D não representa a flexão real.
   No quadro 44, o app mediu cerca de 70° na perna levantada (67° com o quadro inteiro, 71° com a região de interesse), valor que não corresponde à flexão vista de lado.
2. **Escolha automática do lado.** No vídeo de frente, o modo "Automático"
   escolheu a perna de apoio (as duas pernas aparecem igualmente visíveis) e
   registrou no máximo 7°. Fixando "Direito", a perna em movimento foi medida.
   Ver `docs/results/limitacao_camera_de_frente.png`.
3. **Subestimação em flexões grandes** (seção 3).
4. **Referência sem goniômetro físico**, com incerteza de alguns graus.

## 7. Arquivos gerados

| Arquivo | Conteúdo |
|---|---|
| `docs/results/resumo_metricas.md` / `_full.md` | Saída do `evaluate.py` |
| `docs/results/metricas_por_arquivo.csv` / `_full.csv` | Erro por quadro |
| `docs/results/joelho_uwo_01_q*_resultado.jpg` | Imagem anotada de cada quadro |
| `docs/results/exemplo_acerto.png` | Repouso (8°) e flexão parcial (79°), com a região de interesse recortando as faixas pretas |
| `docs/results/manual_x_mediapipe_q037.png` | Pontos manuais × MediaPipe |
| `docs/results/limitacao_camera_de_frente.png` | Vista de frente |
| `docs/results/pouca_luz_sem_e_com_clahe.png` | Teste do CLAHE |
