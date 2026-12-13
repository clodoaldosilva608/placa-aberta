package br.visionflow.app.ui

import android.Manifest
import android.content.pm.PackageManager
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.graphics.ImageFormat
import android.graphics.Rect
import android.graphics.YuvImage
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.camera.core.CameraSelector
import androidx.camera.core.ImageAnalysis
import androidx.camera.core.ImageProxy
import androidx.camera.core.Preview
import androidx.camera.lifecycle.ProcessCameraProvider
import androidx.camera.view.PreviewView
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.Button
import androidx.compose.material3.TextButton
import androidx.compose.material3.Text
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
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalLifecycleOwner
import androidx.compose.ui.unit.dp
import androidx.compose.ui.viewinterop.AndroidView
import androidx.core.content.ContextCompat
import br.visionflow.app.core.VoteResult
import br.visionflow.app.core.VoteStatus
import br.visionflow.app.provider.MlKitPlateReader
import br.visionflow.app.provider.RawReading
import java.io.ByteArrayOutputStream
import java.util.concurrent.Executors

/**
 * Câmera com preview + ImageAnalysis (descarta quadro atrasado) e HUD com
 * FPS real medido. O detector de veículo/placa ainda é spike: o OCR lê o
 * quadro inteiro e candidatos a placa alimentam a votação — declarado na UI.
 */
@Composable
fun CameraScreen(
    lastVote: VoteResult?,
    onReadings: (List<RawReading>, String) -> Unit,
    onDemo: () -> Unit,
) {
    val context = LocalContext.current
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

    Column(Modifier.fillMaxSize()) {
        Box(Modifier.weight(1f).fillMaxSize()) {
            if (hasPermission) {
                CameraPreview(onReadings)
            } else {
                Column(
                    Modifier.align(Alignment.Center).padding(24.dp),
                    horizontalAlignment = Alignment.CenterHorizontally,
                ) {
                    Text("Permissão de câmera necessária para ler placas no aparelho.")
                    Button(onClick = { launcher.launch(Manifest.permission.CAMERA) }) {
                        Text("Permitir câmera")
                    }
                }
            }
            // Moldura de enquadramento da placa (guia visual do modo real).
            Box(
                Modifier
                    .align(Alignment.Center)
                    .fillMaxWidth(0.82f)
                    .height(110.dp)
                    .border(2.dp, Color.White.copy(alpha = 0.85f), RoundedCornerShape(12.dp))
            )
            Hud(lastVote, Modifier.align(Alignment.TopStart))
        }
        Row(
            Modifier.fillMaxWidth().padding(horizontal = 12.dp, vertical = 8.dp),
            horizontalArrangement = Arrangement.SpaceBetween,
        ) {
            Text(
                "Enquadre a placa na moldura. Só placa confirmada pela " +
                    "votação entra no histórico.",
                Modifier.weight(1f),
            )
            TextButton(onClick = onDemo) { Text("Demo (SIMULADO)") }
        }
    }
}

@Composable
private fun Hud(lastVote: VoteResult?, modifier: Modifier = Modifier) {
    val text = when {
        lastVote == null -> "Aguardando leitura…"
        lastVote.status == VoteStatus.CONFIRMED ->
            "CONFIRMADA ${lastVote.plate} (${lastVote.votes} votos)"
        else -> "Lendo… ${lastVote.votes} voto(s), confiança média " +
            "%.2f".format(lastVote.meanConfidence)
    }
    Text(
        text = text,
        color = Color.White,
        maxLines = 2,
        modifier = modifier
            .padding(12.dp)
            .fillMaxWidth(0.68f)
            .background(Color.Black.copy(alpha = 0.55f), RoundedCornerShape(8.dp))
            .padding(horizontal = 10.dp, vertical = 6.dp),
    )
}

@Composable
private fun CameraPreview(onReadings: (List<RawReading>, String) -> Unit) {
    val context = LocalContext.current
    val lifecycleOwner = LocalLifecycleOwner.current
    var fps by remember { mutableDoubleStateOf(0.0) }
    val reader = remember { MlKitPlateReader() }
    val analysisExecutor = remember { Executors.newSingleThreadExecutor() }

    DisposableEffect(Unit) {
        onDispose {
            reader.close()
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
                            // OCR no máximo ~1,4x/s para não saturar o aparelho.
                            if (now - lastOcrAt > 700_000_000L) {
                                lastOcrAt = now
                                val bitmap = image.toBitmapCompat()
                                if (bitmap != null) {
                                    val readings = reader.read(
                                        bitmap, image.imageInfo.rotationDegrees
                                    )
                                    if (readings.isNotEmpty()) {
                                        onReadings(readings, "camera")
                                    }
                                }
                            }
                        } catch (_: Exception) {
                            // Quadro ruim não derruba a câmera; próximo quadro tenta de novo.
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
        Text(
            text = "%.0f FPS".format(fps),
            color = Color.White,
            modifier = Modifier
                .align(Alignment.TopEnd)
                .padding(12.dp)
                .background(Color.Black.copy(alpha = 0.55f), RoundedCornerShape(8.dp))
                .padding(horizontal = 10.dp, vertical = 6.dp),
        )
    }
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
