# VisionFlow Android

App nativo Kotlin + Jetpack Compose + CameraX. UI funcional e limpa;
design fino depois (Google Stitch).

## O que funciona

- **Câmera**: preview CameraX, permissão tratada, `ImageAnalysis` com
  `STRATEGY_KEEP_ONLY_LATEST` (descarta quadro atrasado) e HUD com FPS
  real medido + estado da votação.
- **plate-core em Kotlin** (`core/PlateCore.kt`): porte fiel do pacote
  Python — formatos antigo/Mercosul, correção de confusões por posição e
  votação temporal. Testes JVM equivalentes em `app/src/test`.
- **Histórico** persistente (Room) das placas confirmadas, apagar tudo e
  exportar CSV/JSON pela share sheet.
- **Listas** permitidos/atenção (Room, CRUD); placa confirmada na lista de
  atenção dispara banner, diálogo e vibração.
- **Fila offline** de consultas persistida (Room) com estados
  PENDING/DONE/FAILED, processada por WorkManager quando há rede ou pelo
  botão "Processar agora".
- **BYOK**: URL base + chave do usuário em EncryptedSharedPreferences
  (Keystore), teto de consultas/dia, custo estimado configurável exibido
  antes de confirmar, teste de conexão. Contrato genérico declarado:
  `GET {URL base}/lookup?plate=ABC1D23` com `Authorization: Bearer <chave>`.
  Sem chave embutida, sem scraping.
- **Modo demo rotulado SIMULADO**: injeta leituras de exemplo para testar
  votação/histórico/listas sem câmera; a fonte fica registrada como
  `demo-simulado` no histórico.

## Limitações honestas

- **Detector de veículo/placa ainda é spike** (ver
  [`docs/spike-detector.md`](../../docs/spike-detector.md)): o OCR lê o
  quadro inteiro e candidatos a placa são extraídos do texto, alimentando
  a votação com um único track da sessão. Não há caixa de detecção nem
  rastreamento por veículo ainda — a UI declara isso.
- **OCR ML Kit é proprietário** (termos do Google), usado como adaptador
  opcional atrás da interface `PlateReader`
  (`com.google.mlkit:text-recognition`, modelo bundled). Um OCR aberto
  pode substituí-lo sem tocar no restante. O ML Kit não expõe confiança
  por bloco nesta API; usamos confiança fixa conservadora (0.75).
- Sem GPS, sem conta, sem telemetria, sem upload de vídeo.

## Build

Versões fixadas: AGP 8.5.2, Kotlin 2.0.20, KSP 2.0.20-1.0.25,
Compose BOM 2024.09.00, CameraX 1.3.4, Room 2.6.1, compileSdk/targetSdk
34, minSdk 26, JDK 17.

O wrapper do Gradle não está versionado (gerar uma vez com um Gradle
8.7+ local ou no CI via `gradle/actions/setup-gradle`):

```bash
cd apps/android
gradle wrapper --gradle-version 8.7   # só na primeira vez, se faltar ./gradlew
./gradlew assembleDebug testDebugUnitTest
```
