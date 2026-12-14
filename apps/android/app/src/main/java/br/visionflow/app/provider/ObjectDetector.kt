package br.visionflow.app.provider

import android.content.Context
import android.graphics.Bitmap
import org.tensorflow.lite.Interpreter
import java.io.FileInputStream
import java.nio.ByteBuffer
import java.nio.ByteOrder
import java.nio.channels.FileChannel

/** Objeto detectado no aparelho; coordenadas normalizadas 0..1. */
data class DetectedObject(
    val label: String,
    val labelPt: String,
    val score: Float,
    val left: Float,
    val top: Float,
    val right: Float,
    val bottom: Float,
)

/**
 * Detector de objetos COCO (SSD MobileNet v1 quantizado, TensorFlow,
 * Apache-2.0 — ver models/REGISTRY.md) rodando 100% no aparelho.
 * Classes relevantes: pessoa, bicicleta, carro, moto, ônibus, caminhão,
 * semáforo, placa de pare, cadeira, mesa de jantar etc.
 */
class ObjectDetector(context: Context) {
    private val interpreter: Interpreter
    private val labels: List<String>

    init {
        val fd = context.assets.openFd("detect.tflite")
        val channel = FileInputStream(fd.fileDescriptor).channel
        val model = channel.map(
            FileChannel.MapMode.READ_ONLY, fd.startOffset, fd.declaredLength
        )
        interpreter = Interpreter(model, Interpreter.Options().setNumThreads(4))
        labels = context.assets.open("labelmap.txt").bufferedReader().readLines()
    }

    fun detect(bitmap: Bitmap, minScore: Float = 0.45f): List<DetectedObject> {
        val size = 300
        val scaled = Bitmap.createScaledBitmap(bitmap, size, size, true)
        val input = ByteBuffer.allocateDirect(size * size * 3)
            .order(ByteOrder.nativeOrder())
        val pixels = IntArray(size * size)
        scaled.getPixels(pixels, 0, size, 0, 0, size, size)
        for (px in pixels) {
            input.put(((px shr 16) and 0xFF).toByte())
            input.put(((px shr 8) and 0xFF).toByte())
            input.put((px and 0xFF).toByte())
        }
        input.rewind()
        val boxes = Array(1) { Array(10) { FloatArray(4) } }
        val classes = Array(1) { FloatArray(10) }
        val scores = Array(1) { FloatArray(10) }
        val count = FloatArray(1)
        interpreter.runForMultipleInputsOutputs(
            arrayOf<Any>(input),
            mapOf(0 to boxes, 1 to classes, 2 to scores, 3 to count),
        )
        val out = mutableListOf<DetectedObject>()
        for (i in 0 until count[0].toInt().coerceAtMost(10)) {
            val score = scores[0][i]
            if (score < minScore) continue
            // Saída COCO é 0-based; labelmap começa com o fundo (???), logo +1.
            val label = labels.getOrNull(classes[0][i].toInt() + 1) ?: continue
            if (label == "???") continue
            val b = boxes[0][i] // top, left, bottom, right
            out += DetectedObject(
                label = label,
                labelPt = LABEL_PT[label] ?: label,
                score = score,
                left = b[1].coerceIn(0f, 1f),
                top = b[0].coerceIn(0f, 1f),
                right = b[3].coerceIn(0f, 1f),
                bottom = b[2].coerceIn(0f, 1f),
            )
        }
        return out
    }

    fun close() = interpreter.close()

    companion object {
        val LABEL_PT = mapOf(
            "person" to "pessoa", "bicycle" to "bicicleta", "car" to "carro",
            "motorcycle" to "moto", "bus" to "ônibus", "truck" to "caminhão",
            "traffic light" to "semáforo", "stop sign" to "pare",
            "chair" to "cadeira", "dining table" to "mesa",
            "bench" to "banco", "parking meter" to "parquímetro",
            "dog" to "cachorro", "cat" to "gato",
        )
        val VEHICLES = setOf("car", "motorcycle", "bus", "truck", "bicycle")
    }
}
