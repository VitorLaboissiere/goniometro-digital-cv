# Dados de teste

- Coloque aqui as fotos e vídeos gravados pela equipe (veja `docs/protocolo_de_testes.md`).
- Os vídeos aparecem na opção **"Vídeo de exemplo"** da interface.
- `ground_truth.csv` guarda o ângulo medido à mão de cada arquivo, usado por
  `scripts/evaluate.py`. As linhas atuais são exemplos: troque pelos seus
  arquivos. Arquivos listados que não existem são pulados.
- Mantenha os arquivos pequenos (720p, < 15 MB cada) e só com pessoas que autorizaram.

## Arquivos de teste atuais

- `joelho_uwo_01_q*.jpg`: 10 quadros do vídeo "Knee Flexion Extension Full Body 1"
  (vista de lado), usados na avaliação. Referência em `ground_truth.csv`,
  obtida por marcação manual (ver `docs/anotacao_manual.md`).
- Vídeos usados nos testes (não versionados por tamanho; baixe pelos links):
  - https://rsc.lib.uwo.ca/files/original/4a84d1840ecad0fb491ebabacfbf44baf4cb0b04.mp4 (de lado)
  - https://rsc.lib.uwo.ca/files/original/b155c21c1ee96384005a388e63e5af5dbf8a8a0c.mp4 (de frente)

Crédito: "Video by Schulich School of Medicine and Dentistry from the Health
Education Media Library is used under a CC BY-NC 4.0 License."
