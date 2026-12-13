# Backlog e critérios de aceite

## Fase 1 — Fatia vertical Android

- [ ] Spike do detector de placa com licença redistribuível (portão)
- [ ] Projeto Android Kotlin/Compose/CameraX com CI e APK de teste
- [ ] `plate-core`: formato antigo/Mercosul, correção por posição, votação
      — com testes unitários
- [ ] Pipeline câmera → detecção → OCR → votação → histórico local
- [ ] HUD com FPS real; telas de histórico e exclusão total
- [ ] Benchmark inicial publicado (método, aparelho, limitações)

Aceite: nenhuma placa incerta vira histórico como fato; evidência em
aparelho real; CI verde; limitações declaradas no README.

## Fase 2 — Listas, alertas, fila, exportação

- [ ] CRUD de listas do usuário e alerta local imediato
- [ ] Fila offline com deduplicação e estados visíveis
- [ ] Exportação CSV/JSON e compartilhamento de evento com recorte
- [ ] Retenção configurável e expurgo automático

## Fase 3 — Provedores BYOK

- [ ] Interface `VehicleLookupProvider` + `local` + `demo` rotulado
- [ ] Adaptador BYOK inicial com guia, link oficial e teste de conexão
- [ ] Teto de custo, confirmação prévia e log de consultas/custo
- [ ] Chave somente no cofre do aparelho, com leitura de volta verificada

## Fase 4 — Studio base (motor de cena + tráfego)

- [ ] API FastAPI + supervision + RF-DETR core; entrada arquivo/RTSP/webcam
- [ ] Editor de cena: zonas poligonais, linhas e calibração em metros,
      configuração versionada e exportável
- [ ] Contagem por classe/sentido, permanência e velocidade estimada com
      margem e aviso de não aferição
- [ ] Eventos/métricas em SQLite local, exportação CSV/JSON, webhook/MQTT
- [ ] Painel React, Docker Compose e vídeo de demonstração reproduzível

## Fase 5 — Módulos de ocupação e vigilância inteligente

- [ ] Máquina de estados de ocupação com histerese (livre/ocupada/incerta)
- [ ] Vagas: mapa de vagas, giro, permanência acima do limite, placa opcional
- [ ] Mesas: livre/ocupada/recém-liberada, giro e tempo médio de ocupação
- [ ] Filas: tamanho, espera estimada pela taxa de atendimento, abandono,
      alertas por limiar e relatório por hora
- [ ] Fluxo de pessoas, densidade por área e heatmap de circulação
- [ ] Vigilância inteligente: área restrita, perímetro, permanência
      anormal, aglomeração e saúde da câmera; sem reconhecimento facial
- [ ] Benchmark por módulo com cena real declarada e limitações

## Fase 6 — Benchmark, release, divulgação

- [ ] Benchmark público com conjunto licenciado e scripts reproduzíveis
- [ ] Acessibilidade, i18n PT/EN, release Android assinada
- [ ] README com demonstração real; kit de divulgação para redes sociais
- [ ] Busca de marca concluída e nome definitivo registrado em ADR
