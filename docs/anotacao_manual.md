# Anotação manual da referência

## Método

Para cada quadro, três pontos foram marcados na imagem original (1920×1080),
seguindo os pontos de referência da goniometria do joelho:

| Ponto | Regra de marcação |
|---|---|
| Quadril | Altura fixa y = 470 px (nível do trocânter maior, cerca de 70 px abaixo da cintura). x = meio da largura do short nessa altura, medida pelos pixels escuros da linha |
| Joelho | Centro da massa do joelho da perna em movimento, entre a dobra posterior e a frente do joelho |
| Tornozelo | Maléolo lateral, visível como saliência acima do calcanhar |

As marcações foram feitas em recortes ampliados 3×, com grade de 10 px.
O ângulo de flexão é o ângulo entre o prolongamento da coxa (quadril → joelho)
e a perna (joelho → tornozelo), o mesmo usado pelo app.

## Quadros escolhidos

10 quadros do vídeo `joelho_uwo_01.mp4` cobrindo repouso, flexões parciais e
picos. Quadros em que as duas pernas se sobrepõem perto do joelho (150, 180,
227, 257) foram excluídos, porque não era possível saber qual joelho era qual.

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

## Ressalvas

- A marcação foi feita **com ajuda de IA (Claude)**, a pedido da equipe, e
  não substitui uma medida com goniômetro físico.
- O quadril fica escondido pelo short; deslocar o ponto em 20 px muda o
  ângulo em cerca de 7°. Por isso a incerteza estimada é de ±5° a ±8°.
- Quem marcou já tinha visto alguns valores do app antes da marcação, o que
  pode introduzir viés. O ideal é a equipe conferir alguns quadros com um
  transferidor sobre a imagem.
