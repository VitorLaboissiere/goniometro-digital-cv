# Diário de desenvolvimento

| Data | Quem | O que foi feito | Dificuldades / decisões |
|---|---|---|---|
| 24/11 | Equipe | Primeiro tema: contador de repetições de exercícios com MediaPipe. Estrutura do repositório, pipeline e interface. | MediaPipe escolhido por não exigir treino nem GPU. A versão atual não tem mais `mp.solutions`: usamos a Tasks API. |
| 28/11 | Equipe | **Mudança de tema** para goniometria (fisioterapia), reaproveitando a pipeline. Conversão para ADM, referências de Marques (2003), goniômetro virtual, ficha do paciente com evolução, visual mais suave e vídeo limitado em altura. | Queríamos uma aplicação com uso profissional. A medida 2D exige câmera perpendicular ao movimento; a fonte padrão do OpenCV não tem acentos, então usamos a Inter via Pillow. |
| 01/12 | Vitor | Upload do projeto inteiro pelo site do GitHub, em um único commit. | O upload levou caches do Python, o modelo e vídeos, e deixou de fora o `.gitignore` (arquivos que começam com ponto). Decidimos recriar o repositório. |
| 02/12 | Vitor | Repositório recriado só com a parte dele (estrutura, aquisição, pré-processamento). | Aprendemos que o upload pelo site ignora arquivos ocultos; o `.gitkeep` foi criado com "Create new file". |
| 02/12 | Wanderson | Métricas, ficha do paciente, documentação e script de avaliação, em 4 commits. | Ajustou o `evaluate.py` e o `sessions.py` para funcionar no Windows e com CSV do Excel. |
| 03/12 | Marcelo | Pose, ângulo e conversão para ADM, por pull request (#1). | Trabalho em branch separada e merge sem conflitos. |
| 03/12 | George | Visualização, Analyzer e interface, por pull request (#2). | O `.streamlit/config.toml` precisou ser criado à parte por ser pasta oculta. |
| 03/12 | Equipe | Testes com vídeos da Western University e referência por marcação manual. | O app subestima flexões grandes (MAE 11,7° no lite, 8,8° no full); o modelo full é mais preciso. Câmera de frente e escolha automática do lado são limitações. |
