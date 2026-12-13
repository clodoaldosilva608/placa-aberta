# Studio Web

Painel funcional do VisionFlow Studio, sem build: HTML/CSS/JS estático
servido pela própria API (`apps/studio-api`) em `/`, consumindo os
endpoints de cenas/estado/eventos.

Mostra mapa de vagas e mesas (livre/ocupada/incerta/recém-liberada),
filas com espera estimada e método, fluxo por linha, velocidade estimada
com margem e aviso, alertas, eventos recentes e editor básico de cena
via JSON. O selo **SIMULADO** aparece sempre que a cena é de demonstração.

**Estado: funcional, design provisório.** O design fino (identidade,
layout, componentes) vem depois, a partir do Google Stitch — esta versão
prioriza validar o pipeline ponta a ponta.
