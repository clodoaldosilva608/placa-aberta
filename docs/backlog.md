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

## Fase 4 — Studio

- [ ] API FastAPI + supervision + RF-DETR core; entrada arquivo/RTSP
- [ ] Calibração de zona e transformação de perspectiva
- [ ] Contagem, permanência e velocidade estimada com margem e aviso
- [ ] Painel React, Docker Compose e vídeo de demonstração reproduzível

## Fase 5 — Benchmark, release, divulgação

- [ ] Benchmark público com conjunto licenciado e scripts reproduzíveis
- [ ] Acessibilidade, i18n PT/EN, release Android assinada
- [ ] README com demonstração real; kit de divulgação para redes sociais
- [ ] Busca de marca concluída e nome definitivo registrado em ADR
