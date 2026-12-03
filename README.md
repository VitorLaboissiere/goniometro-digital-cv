# 🩺 Goniômetro Digital

Projeto final da disciplina de **Computação Gráfica** (Prof. Pedro Cândido).

Aplicação em Python que mede a **amplitude de movimento articular (ADM)** por
visão computacional, como apoio à avaliação fisioterapêutica. A câmera filma o
paciente, o **MediaPipe Pose Landmarker** localiza os pontos do corpo, e a
aplicação calcula o ângulo da articulação, desenha um **goniômetro virtual**
sobre a imagem, compara com valores de referência e guarda a evolução do
paciente entre as sessões.

> ⚠️ **Ferramenta de apoio ao profissional.** Não é um instrumento validado
> clinicamente, não faz diagnóstico e não substitui o goniômetro nem a
> avaliação do fisioterapeuta.

**Equipe:** Vitor Alexandre Laboissiere Pereira · Marcelo Mendes Bastos · George Panayotis · Wanderson Rodrigues

---

## 1. Problema e público

Na fisioterapia, a ADM é medida com um goniômetro de plástico apoiado sobre o
paciente. A medida depende do posicionamento manual do instrumento e não fica
registrada em imagem. Esta aplicação mede o ângulo a partir de vídeo, mostra o
resultado de forma visual durante o movimento e mantém um histórico por
paciente.

| | |
|---|---|
| **Público** | Fisioterapeutas e estudantes de fisioterapia (apoio), pacientes em reabilitação |
| **Entradas** | Webcam, vídeo (`.mp4 .avi .mov .mkv .webm`) ou foto (`.jpg .png .bmp .webp`) |
| **Saídas** | Imagem com goniômetro virtual; ADM atual e maior ADM da sessão; % da referência; pico e duração de cada tentativa; gráfico da ADM no tempo; ficha com a evolução do paciente; comparação lado esquerdo × direito; CSV e MP4 anotado |
| **Movimentos** | Flexão de joelho, flexão de cotovelo, flexão de quadril, flexão de ombro, abdução de ombro |

## 2. Instalação e execução

Requisitos: **Python 3.11 a 3.13**. Webcam opcional.

```bash
git clone <url-do-repositorio>
cd goniometro-digital-cv
python -m venv .venv
# Windows: .venv\Scripts\activate    |    Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
python -m pytest                 # testes automáticos
streamlit run app.py             # abre a aplicação no navegador
```

Na primeira execução, o modelo de pose (~6 MB) é baixado para
`assets/models/`. Sem internet: `python scripts/download_model.py` antes, ou
baixe pelos links em `src/config.py`.

Avaliação no conjunto de testes: `python scripts/evaluate.py`.

## 3. Como usar

1. Na barra lateral, informe o **código do paciente** (ex.: `P001`, nunca o nome).
2. Escolha o **movimento** e o **lado** (automático, esquerdo ou direito).
   A barra lateral mostra como posicionar a câmera e a referência do movimento.
3. Escolha a **fonte** e clique em **▶ Medir**. **■ Parar** interrompe.
4. Veja o resultado e clique em **💾 Salvar** para registrar na ficha.
5. Na aba **Evolução do paciente**, acompanhe as sessões e a comparação entre lados.

### Parâmetros ajustáveis

| Parâmetro | Efeito |
|---|---|
| Movimento / lado | Articulação medida, conversão e referência; lado automático ou fixo |
| Início de uma tentativa | ADM a partir da qual uma tentativa começa (termina na metade) |
| Modelo `lite`/`full` | Velocidade × precisão |
| Confiança mínima / visibilidade mínima | Filtram detecções e pontos pouco confiáveis |
| Suavização (alfa da EMA) | Estabilidade × atraso |
| Resolução, CLAHE, blur, espelhar | Pré-processamento |
| Região de interesse | Analisa só uma parte da imagem |
| Visão comparativa, trajetória, vídeo anotado | Visualização |

## 4. Arquitetura e pipeline

```
 Aquisição ─► Validação ─► Pré-processamento ─► Pose (MediaPipe) ─► Suavização (EMA)
 (webcam,     (formato,    (ROI, resize,         33 pontos                 │
  vídeo,       leitura)     espelho, CLAHE,       normalizados              ▼
  foto)                     blur, RGB)                         Ângulo interno → ADM
                                                               (convenção goniométrica)
                                                                           │
   Ficha do   ◄── Interface ◄── Desenho em camadas ◄── Tentativas e picos ◄┘
   paciente       Streamlit     (goniômetro virtual)
   (CSV local)
```

### Estrutura das pastas

```
├── app.py                          # interface Streamlit
├── .streamlit/config.toml          # tema visual (cores suaves)
├── src/
│   ├── config.py                   # caminhos relativos e URLs dos modelos
│   ├── analyzer.py                 # junta todas as etapas da pipeline
│   ├── acquisition/sources.py      # webcam, vídeo e foto, com validação
│   ├── preprocessing/pipeline.py   # operações de pré-processamento
│   ├── models/pose_estimator.py    # wrapper do MediaPipe Pose Landmarker
│   ├── models/movements.py         # ângulo, conversão para ADM, referências, tentativas
│   ├── visualization/coords.py     # mapeamento de coordenadas
│   ├── visualization/smoothing.py  # suavização temporal (EMA)
│   ├── visualization/draw.py       # goniômetro virtual e desenho em camadas
│   ├── metrics/                    # desempenho (FPS, ms) e qualidade (erro em graus)
│   └── storage/sessions.py         # ficha do paciente (CSV local)
├── scripts/evaluate.py             # avaliação contra medição manual
├── tests/                          # testes automáticos (pytest)
├── data_samples/                   # fotos/vídeos de teste + ground_truth.csv
├── assets/fonts/                   # fonte Inter (OFL) para textos com acento
├── assets/models/                  # modelos baixados (fora do Git)
├── data/                           # fichas dos pacientes (fora do Git)
└── docs/                           # diário, uso de IA, protocolo de testes, resultados
```

## 5. Pré-processamento

| # | Operação | Por que é necessária |
|---|---|---|
| 0 | **Recorte da região de interesse** | Ignora outras pessoas ou objetos da sala. O deslocamento é guardado para mapear as coordenadas de volta. |
| 1 | **Redimensionamento mantendo a proporção** (`INTER_AREA`) | Reduz o custo. O mesmo fator nos dois eixos: esticar a imagem **mudaria os ângulos medidos**. |
| 2 | **Espelhamento** | Na webcam, o paciente se vê como num espelho. |
| 3 | **CLAHE no canal L (LAB)** | Consultórios com pouca luz ou janela ao fundo; melhora o contraste sem alterar as cores. |
| 4 | **Suavização Gaussiana** (opcional) | Reduz o ruído de webcams simples. |
| 5 | **BGR → RGB** | O OpenCV lê em BGR; o MediaPipe espera RGB. |

## 6. Método de visão computacional

**Modelo:** MediaPipe Pose Landmarker (BlazePose), variantes *lite* e *full*,
modo `VIDEO`. Saída: 33 pontos com `x, y` normalizados (0 a 1) e `visibility`.

**Interpretação (implementada pela equipe):**

1. **Escolha do lado:** automático (lado mais visível, troca só com margem de
   0,1 para não oscilar) ou fixado pelo usuário.
2. **Ângulo interno** no vértice B: `θ = arccos( (BA·BC) / (|BA|·|BC|) )`,
   com `x` multiplicado pela proporção largura/altura.
3. **Conversão para ADM (convenção goniométrica, 0° = posição anatômica):**

| Movimento | Pontos (A, **B**, C) | Conversão | Referência* |
|---|---|---|---|
| Flexão de joelho | quadril, **joelho**, tornozelo | 180° − θ | 0–140° |
| Flexão de cotovelo | ombro, **cotovelo**, punho | 180° − θ | 0–145° |
| Flexão de quadril (joelho fletido) | ombro, **quadril**, joelho | 180° − θ | 0–125° |
| Flexão de ombro | quadril, **ombro**, cotovelo | θ | 0–180° |
| Abdução de ombro | quadril, **ombro**, cotovelo | θ | 0–180° |

\*MARQUES, A. P. *Manual de goniometria*. 2. ed. Barueri: Manole, 2003.
São médias populacionais: servem de comparação, não definem o normal de um paciente.

4. **Tentativas com histerese:** uma tentativa começa quando a ADM passa do
   limiar de início (padrão 20°) e termina quando volta abaixo da metade dele.
   O pico e a duração de cada tentativa são registrados.

## 7. Computação Gráfica aplicada

| Item | Onde |
|---|---|
| **Mapeamento de coordenadas** modelo → imagem processada → original (escala + translação da ROI) → tela | `visualization/coords.py` |
| **Redimensionamento mantendo a proporção** (processamento e exibição limitada em altura) | `preprocessing/pipeline.py`, `app.show` |
| **Transformações**: espelhamento (escala −1 em x); rotação do goniômetro para alinhar a linha de 0° ao segmento proximal | `pipeline.py`, `draw.goniometer_geometry` |
| **Composição por camadas** e **transparência** (mistura alfa) | `visualization/draw.py` |
| **Cores e máscaras**: setor de referência claro, setor atual forte, marcador da maior ADM | `draw.draw_goniometer` |
| **Desenho** de esqueleto, arcos, linha tracejada, trajetória, etiquetas | `draw.py` |
| **Atualização em tempo real** | laço de quadros em `app.py` |
| **Suavização de coordenadas** (EMA) | `visualization/smoothing.py` |
| **Seleção e recorte de região de interesse** | `pipeline.crop_roi` |
| **Comparação** original × processada × resultado | `draw.compose_comparison` |

**Goniômetro virtual:** o vértice é a articulação; a linha de 0° tracejada
segue o prolongamento do segmento proximal (ou o tronco, no ombro); o sentido
do arco vem do produto vetorial entre a linha de 0° e o segmento distal.

## 8. Métricas

**Como medimos.** Para a qualidade, comparamos o ângulo do app com uma
referência obtida pela marcação manual dos pontos do quadril, do joelho e do
tornozelo em 10 quadros de um vídeo de flexão de joelho filmado de lado
(método em `docs/anotacao_manual.md`; marcação feita com ajuda de IA, com
incerteza estimada de ±5° a ±8°). O script `scripts/evaluate.py` calcula
**erro absoluto médio (MAE)**, **RMSE**, **% de medições com erro até 5° e 10°**,
maior erro e taxa de detecção. Para o desempenho, medimos **FPS de
processamento** e **tempo médio por etapa**.

| Métrica | Modelo lite | Modelo full |
|---|---|---|
| Erro absoluto médio (MAE) | 11,7° | 8,8° |
| RMSE | 12,3° | 9,7° |
| Medições com erro até 10° | 20% | 60% |
| Maior erro | 18,8° | 14,1° |
| FPS de processamento (CPU de 2 núcleos, sem GPU) | 43,9 | 35,3 |
| Tempo por quadro | 22,8 ms | 28,3 ms |

- Pessoa detectada em **100%** dos quadros; as **5 flexões** do vídeo de lado
  foram detectadas como tentativas.
- No notebook da equipe, o app processou os vídeos de teste a **77 FPS (13 ms por quadro)**.
- **Pouca luz:** com a imagem escurecida para 8% do brilho, os quadros medidos
  subiram de 93% (sem CLAHE) para 100% (com CLAHE).

Relatório completo: `docs/relatorio_testes.md`. Saídas do script: `docs/results/`.

## 9. Tratamento de erros

| Situação | Comportamento |
|---|---|
| Arquivo vazio, corrompido ou de formato não suportado | Mensagem de erro; a aplicação continua |
| Webcam ausente, ocupada ou sem permissão | Mensagem explicando o problema |
| Nenhuma pessoa no quadro | Aviso sobre a imagem; nada é medido |
| Articulação pouco visível (ou lado fixado escondido) | Aviso para ajustar a câmera |
| Código de paciente inválido ou com nome | Não salva e explica o formato |
| Ficha corrompida | Mensagem de erro na aba Evolução |
| Modelo sem internet para baixar | Mensagem com o link para download manual |
| Região de interesse menor que 10% | Mensagem de erro |

## 10. Ética e privacidade

- Processamento **100% local**: nenhuma imagem é enviada para serviços externos.
- Paciente identificado por **código**, nunca por nome; a ficha (`data/`) fica
  fora do Git.
- Imagens de teste gravadas pela própria equipe, com autorização.
- A aplicação não interpreta os valores clinicamente; a decisão é do profissional.

## 11. Limitações conhecidas

- A medida é **2D**: a câmera precisa estar perpendicular ao plano do
  movimento. Fora disso, o ângulo é subestimado.
- Roupas largas, pouca luz e membros cortados pioram a detecção dos pontos.
- O MediaPipe estima o centro das articulações, não os pontos ósseos que o
  fisioterapeuta palpa; pode haver diferença sistemática em relação ao goniômetro.
- Uma pessoa por vez.

**Observado nos testes** (`docs/relatorio_testes.md`):
- O app **subestima as flexões grandes** (viés de cerca de −12° no lite e −9° no
  full): o MediaPipe coloca o ponto do joelho acima do centro da articulação
  quando o joelho está muito dobrado. No repouso, o erro foi de 2°.
- **Câmera de frente:** a flexão de joelho vista de frente não é medida
  corretamente.
- **Escolha automática do lado:** de frente, o modo automático escolheu a perna
  de apoio (as duas igualmente visíveis). Fixar o lado na barra lateral resolve.

## 12. Exemplos de entrada e saída

| Entrada | Saída |
|---|---|
| `data_samples/joelho_uwo_01_q037.jpg` (flexão de joelho, de lado) | `docs/results/joelho_uwo_01_q037_resultado.jpg` (goniômetro virtual, 106°) |
| Repouso e flexão parcial | `docs/results/exemplo_acerto.png` (8° e 79°) |
| Pontos manuais × MediaPipe | `docs/results/manual_x_mediapipe_q037.png` |
| Vídeo de frente | `docs/results/limitacao_camera_de_frente.png` |
| Imagem escura, sem e com CLAHE | `docs/results/pouca_luz_sem_e_com_clahe.png` |

Vídeo de demonstração do app: entregue junto com a apresentação.

## 13. Fontes e créditos

| Recurso | Licença | Link |
|---|---|---|
| MediaPipe e modelos Pose Landmarker | Apache 2.0 | https://ai.google.dev/edge/mediapipe/solutions/vision/pose_landmarker |
| OpenCV | Apache 2.0 | https://opencv.org |
| Streamlit | Apache 2.0 | https://streamlit.io |
| NumPy, pandas | BSD 3-Clause | https://numpy.org · https://pandas.pydata.org |
| Pillow | MIT-CMU | https://python-pillow.org |
| Altair | BSD 3-Clause | https://altair-viz.github.io |
| Fonte Inter | SIL OFL 1.1 (`assets/fonts/LICENSE-Inter.txt`) | https://rsms.me/inter |
| Vídeos de teste (flexão de joelho) | CC BY-NC 4.0 | "Video by Schulich School of Medicine and Dentistry from the Health Education Media Library is used under a CC BY-NC 4.0 License." https://rsc.lib.uwo.ca/s/healthedu |
| Valores de referência de ADM | Citação | MARQUES, A. P. *Manual de goniometria*. 2. ed. Manole, 2003 |

## 14. Uso de inteligência artificial

Declarado em [`docs/uso_de_ia.md`](docs/uso_de_ia.md).

## 15. Apresentação

Slides em Claude, exportáveis para PPTX ou PDF. Exportar e salvar uma cópia em
`docs/` antes da entrega.

## 16. Contribuição dos integrantes

Ver [`docs/divisao_tarefas.md`](docs/divisao_tarefas.md) e o histórico de commits.
