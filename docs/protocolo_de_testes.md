# Protocolo de testes

## Como obter o valor real (ground truth)

Para cada foto ou vídeo, a equipe mede o ângulo **à mão**, no mesmo momento:
- com um **goniômetro** (o laboratório de fisioterapia costuma ter), ou
- com um **transferidor** sobre a foto impressa ou na tela, alinhado ao
  quadril/joelho/tornozelo (ou ombro/cotovelo/punho).

Anotar em `data_samples/ground_truth.csv`:

```
arquivo,movimento,lado,amplitude_real
joelho_90_P001.jpg,Flexão de joelho,Direito,90
```

Para vídeo, `amplitude_real` é a **maior** amplitude alcançada no vídeo.

## Gravação

- Gravado pela própria equipe, com autorização de quem aparece.
- Câmera **parada e perpendicular** ao plano do movimento, na altura da articulação.
- Membro inteiro no quadro; roupa que deixe a articulação visível (bermuda, regata).
- Fotos: 3 a 5 ângulos diferentes por movimento (ex.: joelho a ~30°, 60°, 90°, 120°).
- Vídeos: 10 a 20 segundos, 720p.

## Conjunto sugerido (mínimo 15 arquivos)

| Caso | Objetivo |
|---|---|
| 3 a 5 fotos por movimento (pelo menos 3 movimentos), câmera bem posicionada | Medir o erro no cenário ideal |
| 2 fotos com a câmera inclinada (~30° fora do plano) | Mostrar a limitação da medida 2D |
| 1 vídeo com pouca luz | Testar o efeito do CLAHE (com e sem) |
| 1 vídeo de cada lado do mesmo movimento | Testar a comparação esquerdo × direito |
| 1 vídeo com outra pessoa ao fundo | Testar a região de interesse |

## Execução

```bash
python scripts/evaluate.py
python scripts/evaluate.py --modelo full
```

Registrar nos slides: tabela de métricas, prints de acertos e de erros e a
comparação lite × full (erro × FPS).
