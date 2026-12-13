package br.visionflow.app.provider

import android.graphics.Bitmap
import br.visionflow.app.core.PlateFormats
import com.google.android.gms.tasks.Tasks
import com.google.mlkit.vision.common.InputImage
import com.google.mlkit.vision.text.TextRecognition
import com.google.mlkit.vision.text.latin.TextRecognizerOptions

/** Uma leitura bruta proposta por um OCR; quem decide é a votação. */
data class RawReading(val text: String, val confidence: Double)

/**
 * Adaptador de OCR. A implementação atual usa ML Kit (proprietário, termos
 * do Google) como opção documentada; um OCR aberto pode substituí-la sem
 * tocar no restante do app. Não há detector de veículo/placa ainda (spike
 * da Fase 1): o OCR lê o quadro inteiro e os candidatos a placa são
 * extraídos do texto — isso é declarado na UI.
 */
interface PlateReader {
    /** Bloqueante; chamar fora da thread principal. */
    fun read(bitmap: Bitmap, rotationDegrees: Int): List<RawReading>
    fun close()
}

class MlKitPlateReader : PlateReader {
    private val recognizer =
        TextRecognition.getClient(TextRecognizerOptions.DEFAULT_OPTIONS)

    override fun read(bitmap: Bitmap, rotationDegrees: Int): List<RawReading> {
        val image = InputImage.fromBitmap(bitmap, rotationDegrees)
        val result = Tasks.await(recognizer.process(image))
        return extractCandidates(result.text)
    }

    override fun close() = recognizer.close()

    companion object {
        private val tokenRegex = Regex("[A-Za-z0-9-]{5,10}")

        /**
         * Extrai candidatos a placa do texto reconhecido: tokens que, após
         * normalização, têm 7 caracteres e encaixam em um formato (com
         * correção de confusões). Confiança fixa conservadora porque o
         * ML Kit não expõe confiança por bloco nesta API.
         */
        fun extractCandidates(text: String): List<RawReading> =
            tokenRegex.findAll(text)
                .map { PlateFormats.normalize(it.value) }
                .filter { it.length == 7 && PlateFormats.correct(it) != null }
                .distinct()
                .map { RawReading(it, 0.75) }
                .toList()
    }
}
