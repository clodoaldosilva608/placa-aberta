package br.visionflow.app.ui

import android.Manifest
import android.content.pm.PackageManager
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.graphics.ImageFormat
import android.graphics.Matrix
import android.graphics.Rect
import android.graphics.YuvImage
import android.view.WindowManager
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.camera.core.CameraSelector
import androidx.camera.core.ImageAnalysis
import androidx.camera.core.ImageProxy
import androidx.camera.core.Preview
import androidx.camera.lifecycle.ProcessCameraProvider
import androidx.camera.view.PreviewView
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Button
import androidx.compose.material3.FilterChip
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableDoubleStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalLifecycleOwner
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.drawText
import androidx.compose.ui.text.rememberTextMeasurer
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.viewinterop.AndroidView
import androidx.core.content.ContextCompat
import br.visionflow.app.core.VoteResult
import br.visionflow.app.data.HistoryEntry
import androidx.compose.foundation.lazy.LazyRow
import androidx.compose.foundation.lazy.items
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import br.visionflow.app.core.VoteStatus
import br.visionflow.app.provider.DetectedObject
import br.visionflow.app.provider.MlKitPlateReader
import br.visionflow.app.provider.ObjectDetector
import br.visionflow.app.provider.RawReading
import java.io.ByteArrayOutputStream
import java.util.concurrent.Executors

/** Módulos do VisionFlow no aparelho; todos leem a câmera continuamente. */
enum class VisionModule(val title: String, val hint: String) {
    PLACAS("Placas", "Enquadre a placa na moldura. Só placa confirmada pela votação entra no histórico."),
    TRANSITO("Trânsito (para-brisa)", "Modo para-brisa: veículos, pessoas, semáforos e placas lidos continuamente, tela sempre acesa."),
    VAGAS("Vagas", "Aponte para as vagas: carros detectados indicam ocupação do quadro."),
    MESAS("Mesas", "Mesas/cadeiras e pessoas no quadro indicam ocupação do ambiente."),
    FILAS("Filas", "Pessoas no quadro = tamanho atual da fila observada."),
    VIGILANCIA("Vigilância", "Pessoa ou veículo no quadro gera estado de atenção imediato."),
}

@Composable
fun CameraScreen(
    lastVote: VoteResult?,
    recentPlates: List<HistoryEntry> = emptyList(),
    queuePending: Int = 0,
    watchAlert: String? = null,
    onReadings: (List<RawReading>, String) -> Unit,
    onDemo: () -> Unit,
) {
    val context = LocalContext.current
    var module by remember { mutableStateOf(VisionModule.TRANSITO) }
    var hasPermission by remember {
        mutableStateOf(
            ContextCompat.checkSelfPermission(context, Manifest.permission.CAMERA) ==
                PackageManager.PERMISSION_GRANTED
        )
    }
    val launcher = rememberLauncherForActivityResult(
        ActivityResultContracts.RequestPermission()
    ) { granted -> hasPermission = granted }
    LaunchedEffect(Unit) {
        if (!hasPermission) launcher.launch(Manifest.permission.CAMERA)
    }
    // Modo para-brisa: tela não apaga enquanto dirige/observa.
    val activity = context as? android.app.Activity
    DisposableEffect(module) {
        if (module == VisionModule.TRANSITO) {
            activity?.window?.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        } else {
            activity?.window?.clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        }
        onDispose {
            activity?.window?.clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        }
    }

    Column(Modifier.fillMaxSize()) {
        Row(
            Modifier.fillMaxWidth().horizontalScroll(rememberScrollState())
                .padding(horizontal = 8.dp, vertical = 6.dp),
            horizontalArrangement = Arrangement.spacedBy(6.dp),
        ) {
            VisionModule.entries.forEach { m ->
                FilterChip(
                    selected = module == m,
                    onClick = { module = m },
                    label = { Text(m.title) },
                )
            }
        }
        Box(Modifier.weight(1f).fillMaxSize()) {
            if (hasPermission) {
                CameraPreview(module, onReadings)
            } else {
                Column(
                    Modifier.align(Alignment.Center).padding(24.dp),
                    horizontalAlignment = Alignment.CenterHorizontally,
                ) {
                    Text("Permissão de câmera necessária para ler no aparelho.")
                    Button(onClick = { launcher.launch(Manifest.permission.CAMERA) }) {
                        Text("Permitir câmera")
                    }
                }
            }
            if (module == VisionModule.PLACAS) {
                Box(
                    Modifier.align(Alignment.Center).fillMaxWidth(0.82f).height(110.dp)
                        .border(2.dp, Color.White.copy(alpha = 0.85f), RoundedCornerShape(12.dp))
                )
            }
            Hud(lastVote, module, Modifier.align(Alignment.TopStart))
            // Contadores como no vídeo: confirmadas, fila de consultas, atenção.
            Row(
                Modifier.align(Alignment.TopCenter).padding(top = 52.dp),
                horizontalArrangement = Arrangement.spacedBy(6.dp),
            ) {
                CounterChip("✓ ${recentPlates.size} placas")
                CounterChip("⏳ $queuePending na fila")
                if (watchAlert != null) CounterChip("⚠ atenção")
            }
            watchAlert?.let { plate ->
                Text(
                    "⚠ RESTRIÇÃO / ATENÇÃO\n$plate está na sua lista de atenção",
                    color = Color.White,
                    fontWeight = FontWeight.Bold,
                    modifier = Modifier.align(Alignment.Center).padding(16.dp)
                        .background(Color(0xFFE65100), RoundedCornerShape(14.dp))
                        .padding(horizontal = 18.dp, vertical = 14.dp),
                )
            }
            // Cartões de placa na parte inferior, como no vídeo.
            if (recentPlates.isNotEmpty() &&
                (module == VisionModule.TRANSITO || module == VisionModule.PLACAS)
            ) {
                LazyRow(
                    Modifier.align(Alignment.BottomCenter).fillMaxWidth()
                        .padding(bottom = 64.dp, start = 10.dp, end = 10.dp),
                    horizontalArrangement = Arrangement.spacedBy(8.dp),
                ) {
                    items(recentPlates.take(8)) { entry -> PlateCard(entry) }
                }
            }
        }
        Row(
            Modifier.fillMaxWidth().padding(horizontal = 12.dp, vertical = 8.dp),
            horizontalArrangement = Arrangement.SpaceBetween,
        ) {
            Text(module.hint, Modifier.weight(1f))
            TextButton(onClick = onDemo) { Text("Demo (SIMULADO)") }
        }
    }
}

@Composable
private fun CounterChip(text: String) {
    Text(
        text, color = Color.White, fontSize = 12.sp,
        modifier = Modifier.background(Color.Black.copy(alpha = 0.55f), RoundedCornerShape(20.dp))
            .padding(horizontal = 10.dp, vertical = 4.dp),
    )
}

@Composable
private fun PlateCard(entry: HistoryEntry) {
    val time = java.text.SimpleDateFormat("HH:mm:ss", java.util.Locale("pt", "BR"))
        .format(java.util.Date(entry.confirmedAtMillis))
    Column(
        Modifier.background(Color.White.copy(alpha = 0.94f), RoundedCornerShape(12.dp))
            .padding(horizontal = 12.dp, vertical = 8.dp)
    ) {
        Text(
            entry.plate, fontFamily = FontFamily.Monospace,
            fontWeight = FontWeight.Bold, fontSize = 20.sp, color = Color.Black,
        )
        Text(
            if (entry.source == "demo-simulado") "SIMULADO · $time"
            else "CONFIRMADA · ${entry.votes} votos · $time",
            fontSize = 11.sp, color = Color(0xFF2E7D32),
        )
    }
}

@Composable
private fun Hud(lastVote: VoteResult?, module: VisionModule, modifier: Modifier = Modifier) {
    if (module != VisionModule.PLACAS && module != VisionModule.TRANSITO) return
    val text = when {
        lastVote == null -> "Aguardando placa…"
        lastVote.status == VoteStatus.CONFIRMED ->
            "PLACA ${lastVote.plate} (${lastVote.votes} votos)"
        else -> "Lendo placa… ${lastVote.votes} voto(s)"
    }
    Text(
        text = text,
        color = Color.White,
        maxLines = 2,
        modifier = modifier.padding(12.dp).fillMaxWidth(0.62f)
            .background(Color.Black.copy(alpha = 0.55f), RoundedCornerShape(8.dp))
            .padding(horizontal = 10.dp, vertical = 6.dp),
    )
}

@Composable
private fun CameraPreview(
    module: VisionModule,
    onReadings: (List<RawReading>, String) -> Unit,
) {
    val context = LocalContext.current
    val lifecycleOwner = LocalLifecycleOwner.current
    var fps by remember { mutableDoubleStateOf(0.0) }
    var objects by remember { mutableStateOf<List<DetectedObject>>(emptyList()) }
    val reader = remember { MlKitPlateReader() }
    var detectorError by remember { mutableStateOf<String?>(null) }
    val detector = remember {
        try {
            ObjectDetector(context)
        } catch (e: Throwable) {
            detectorError = "Detector indisponível: ${e.message}"
            null
        }
    }
    val analysisExecutor = remember { Executors.newSingleThreadExecutor() }
    val moduleRef = remember { mutableStateOf(module) }
    moduleRef.value = module

    DisposableEffect(Unit) {
        onDispose {
            reader.close()
            detector?.close()
            analysisExecutor.shutdown()
        }
    }

    Box(Modifier.fillMaxSize()) {
        AndroidView(
            modifier = Modifier.fillMaxSize(),
            factory = { ctx ->
                val previewView = PreviewView(ctx)
                val providerFuture = ProcessCameraProvider.getInstance(ctx)
                providerFuture.addListener({
                    val provider = providerFuture.get()
                    val preview = Preview.Builder().build().also {
                        it.setSurfaceProvider(previewView.surfaceProvider)
                    }
                    var frameCount = 0
                    var windowStart = System.nanoTime()
                    var lastDetectAt = 0L
                    var lastOcrAt = 0L
                    val analysis = ImageAnalysis.Builder()
                        .setBackpressureStrategy(ImageAnalysis.STRATEGY_KEEP_ONLY_LATEST)
                        .build()
                    analysis.setAnalyzer(analysisExecutor) { image ->
                        try {
                            frameCount++
                            val now = System.nanoTime()
                            if (now - windowStart >= 1_000_000_000L) {
                                fps = frameCount * 1e9 / (now - windowStart)
                                frameCount = 0
                                windowStart = now
                            }
                            val m = moduleRef.value
                            // Detecção de objetos contínua (~5x/s) em todos os módulos.
                            if (now - lastDetectAt > 200_000_000L) {
                                lastDetectAt = now
                                val bmp = image.toBitmapCompat()?.downscaled(1280)?.rotated(
                                    image.imageInfo.rotationDegrees
                                )
                                if (bmp != null && detector != null) {
                                    objects = detector.detect(bmp)
                                }
                            }
                            // OCR de placa nos módulos Placas e Trânsito (~1,4x/s).
                            if ((m == VisionModule.PLACAS || m == VisionModule.TRANSITO) &&
                                now - lastOcrAt > 700_000_000L
                            ) {
                                lastOcrAt = now
                                val bmp = image.toBitmapCompat()
                                if (bmp != null) {
                                    val readings = reader.read(
                                        bmp, image.imageInfo.rotationDegrees
                                    )
                                    if (readings.isNotEmpty()) {
                                        onReadings(readings, "camera")
                                    }
                                }
                            }
                        } catch (e: Throwable) {
                            if (detectorError == null) detectorError = e.message
                            // Quadro ruim não derruba a câmera.
                        } finally {
                            image.close()
                        }
                    }
                    provider.unbindAll()
                    provider.bindToLifecycle(
                        lifecycleOwner,
                        CameraSelector.DEFAULT_BACK_CAMERA,
                        preview,
                        analysis,
                    )
                }, ContextCompat.getMainExecutor(ctx))
                previewView
            },
        )
        ObjectOverlay(objects, module)
        detectorError?.let { err ->
            Text(
                "⚠ $err",
                color = Color.White,
                modifier = Modifier.align(Alignment.Center).padding(16.dp)
                    .background(Color(0xFFB3261E), RoundedCornerShape(10.dp))
                    .padding(horizontal = 14.dp, vertical = 10.dp),
            )
        }
        Text(
            text = "%.0f FPS".format(fps),
            color = Color.White,
            modifier = Modifier.align(Alignment.TopEnd).padding(12.dp)
                .background(Color.Black.copy(alpha = 0.55f), RoundedCornerShape(8.dp))
                .padding(horizontal = 10.dp, vertical = 6.dp),
        )
        CountersBar(objects, module, Modifier.align(Alignment.BottomCenter))
    }
}

@Composable
private fun ObjectOverlay(objects: List<DetectedObject>, module: VisionModule) {
    val measurer = rememberTextMeasurer()
    Canvas(Modifier.fillMaxSize()) {
        for (o in objects) {
            val color = when {
                o.label == "person" -> Color(0xFF00E676)
                o.label in ObjectDetector.VEHICLES -> Color(0xFF40C4FF)
                o.label == "traffic light" || o.label == "stop sign" -> Color(0xFFFFD740)
                else -> Color.White
            }
            val left = o.left * size.width
            val top = o.top * size.height
            val w = (o.right - o.left) * size.width
            val h = (o.bottom - o.top) * size.height
            drawRect(color, Offset(left, top), Size(w, h), style = Stroke(3f))
            val label = "${o.labelPt} ${(o.score * 100).toInt()}%"
            val layout = measurer.measure(label, TextStyle(color = color, fontSize = 13.sp))
            drawRect(
                Color.Black.copy(alpha = 0.55f),
                Offset(left, (top - layout.size.height - 4).coerceAtLeast(0f)),
                Size(layout.size.width + 8f, layout.size.height + 4f),
            )
            drawText(layout, topLeft = Offset(left + 4, (top - layout.size.height - 2).coerceAtLeast(0f)))
        }
    }
}

@Composable
private fun CountersBar(
    objects: List<DetectedObject>,
    module: VisionModule,
    modifier: Modifier = Modifier,
) {
    val people = objects.count { it.label == "person" }
    val vehicles = objects.count { it.label in ObjectDetector.VEHICLES }
    val text = when (module) {
        VisionModule.TRANSITO ->
            "🚗 $vehicles veículos · 🚶 $people pessoas" +
                objects.filter { it.label == "traffic light" || it.label == "stop sign" }
                    .takeIf { it.isNotEmpty() }
                    ?.joinToString(" · ", prefix = " · ") { it.labelPt }.orEmpty()
        VisionModule.VAGAS -> "Vagas no quadro com veículo: $vehicles"
        VisionModule.MESAS ->
            "Mesas: ${objects.count { it.label == "dining table" }} · " +
                "cadeiras: ${objects.count { it.label == "chair" }} · pessoas: $people"
        VisionModule.FILAS -> "Pessoas na fila observada: $people"
        VisionModule.VIGILANCIA ->
            if (people + vehicles > 0) "⚠ ATENÇÃO: $people pessoa(s), $vehicles veículo(s) no quadro"
            else "Sem pessoa/veículo no quadro"
        VisionModule.PLACAS -> "Objetos no quadro: ${objects.size}"
    }
    Text(
        text = text,
        color = Color.White,
        modifier = modifier.padding(12.dp)
            .background(Color.Black.copy(alpha = 0.6f), RoundedCornerShape(10.dp))
            .padding(horizontal = 14.dp, vertical = 8.dp),
    )
}

private fun Bitmap.downscaled(maxSide: Int): Bitmap {
    val longest = maxOf(width, height)
    if (longest <= maxSide) return this
    val ratio = maxSide.toFloat() / longest
    return Bitmap.createScaledBitmap(
        this, (width * ratio).toInt(), (height * ratio).toInt(), true
    )
}

private fun Bitmap.rotated(degrees: Int): Bitmap {
    if (degrees == 0) return this
    val matrix = Matrix().apply { postRotate(degrees.toFloat()) }
    return Bitmap.createBitmap(this, 0, 0, width, height, matrix, true)
}

/** YUV_420_888 -> Bitmap via NV21/JPEG, sem depender de extensões novas. */
private fun ImageProxy.toBitmapCompat(): Bitmap? {
    if (format != ImageFormat.YUV_420_888) return null
    val yPlane = planes[0].buffer
    val uPlane = planes[1].buffer
    val vPlane = planes[2].buffer
    val ySize = yPlane.remaining()
    val uSize = uPlane.remaining()
    val vSize = vPlane.remaining()
    val nv21 = ByteArray(ySize + uSize + vSize)
    yPlane.get(nv21, 0, ySize)
    vPlane.get(nv21, ySize, vSize)
    uPlane.get(nv21, ySize + vSize, uSize)
    val yuv = YuvImage(nv21, ImageFormat.NV21, width, height, null)
    val out = ByteArrayOutputStream()
    yuv.compressToJpeg(Rect(0, 0, width, height), 80, out)
    val bytes = out.toByteArray()
    return BitmapFactory.decodeByteArray(bytes, 0, bytes.size)
}
