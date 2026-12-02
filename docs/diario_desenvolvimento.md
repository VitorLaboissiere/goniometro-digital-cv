# Diário de desenvolvimento

| Data | Quem | O que foi feito | Dificuldades / decisões |
|---|---|---|---|
| 24/11 | Equipe | Primeiro tema: contador de repetições de exercícios com MediaPipe. Estrutura do repositório, pipeline e interface. | MediaPipe escolhido por não exigir treino nem GPU. A versão atual não tem mais `mp.solutions`: usamos a Tasks API. |
| 28/11 | Equipe | **Mudança de tema** para goniometria (fisioterapia), reaproveitando a pipeline. Conversão para ADM, referências de Marques (2003), goniômetro virtual, ficha do paciente com evolução, visual mais suave e vídeo limitado em altura. | Queríamos uma aplicação com uso profissional. A medida 2D exige câmera perpendicular ao movimento; a fonte padrão do OpenCV não tem acentos, então usamos a Inter via Pillow. |
| | | | |
