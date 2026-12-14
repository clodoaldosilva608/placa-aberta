package br.visionflow.app.core

import kotlin.math.pow

/**
 * Porte fiel de packages/plate-core (Python) — formatos, correção e votação.
 * Sem dependência de Android: testável em JVM puro.
 */

enum class PlateFormat { OLD, MERCOSUL }

data class PlateCandidate(
    val plate: String,
    val format: PlateFormat,
    val corrections: Int,
    val confidence: Double,
)

object PlateFormats {
    private val patterns = mapOf(
        PlateFormat.OLD to "LLLNNNN",
        PlateFormat.MERCOSUL to "LLLNLNN",
    )
    private val digitToLetter = mapOf(
        '0' to 'O', '1' to 'I', '2' to 'Z', '4' to 'A',
        '5' to 'S', '6' to 'G', '7' to 'T', '8' to 'B',
    )
    private val letterToDigit = mapOf(
        'O' to '0', 'Q' to '0', 'D' to '0', 'I' to '1', 'Z' to '2',
        'A' to '4', 'S' to '5', 'G' to '6', 'T' to '7', 'B' to '8',
    )

    fun normalize(raw: String): String =
        raw.uppercase().filter { it in 'A'..'Z' || it in '0'..'9' }

    fun classify(plate: String): PlateFormat? {
        if (plate.length != 7) return null
        for ((format, pattern) in patterns) {
            val ok = plate.indices.all { i ->
                if (pattern[i] == 'L') plate[i].isLetter() else plate[i].isDigit()
            }
            if (ok) return format
        }
        return null
    }

    fun isValid(plate: String): Boolean = classify(normalize(plate)) != null

    private fun fit(text: String, format: PlateFormat): Pair<String, Int>? {
        val pattern = patterns.getValue(format)
        val out = StringBuilder()
        var corrections = 0
        for (i in text.indices) {
            val ch = text[i]
            when {
                pattern[i] == 'L' && ch.isLetter() -> out.append(ch)
                pattern[i] == 'N' && ch.isDigit() -> out.append(ch)
                pattern[i] == 'L' && digitToLetter.containsKey(ch) -> {
                    out.append(digitToLetter.getValue(ch)); corrections++
                }
                pattern[i] == 'N' && letterToDigit.containsKey(ch) -> {
                    out.append(letterToDigit.getValue(ch)); corrections++
                }
                else -> return null
            }
        }
        return out.toString() to corrections
    }

    /** Melhor candidato para uma leitura bruta de OCR, ou null. */
    fun correct(raw: String, ocrConfidence: Double = 1.0): PlateCandidate? {
        val text = normalize(raw)
        if (text.length != 7) return null
        var best: PlateCandidate? = null
        for (format in PlateFormat.entries) {
            val fitted = fit(text, format) ?: continue
            val (plate, corrections) = fitted
            val confidence = ocrConfidence.coerceIn(0.0, 1.0) * 0.9.pow(corrections)
            val candidate = PlateCandidate(plate, format, corrections, confidence)
            if (best == null || corrections < best.corrections) best = candidate
        }
        return best
    }
}

enum class VoteStatus { CONFIRMED, UNCERTAIN }

data class VoteResult(
    val status: VoteStatus,
    val trackId: Int,
    val plate: String?,
    val votes: Int,
    val meanConfidence: Double,
    val newlyConfirmed: Boolean = false,
)

/**
 * Votação temporal por veículo rastreado (ADR 0002): placa só confirma após
 * [minVotes] leituras consistentes com confiança média mínima.
 */
class PlateVoter(
    private val minVotes: Int = 3,
    private val minMeanConfidence: Double = 0.60,
    private val trackTtlSeconds: Double = 30.0,
) {
    init { require(minVotes >= 1) { "minVotes deve ser >= 1" } }

    private class TrackVotes {
        // placa -> [votos, soma de confiança]
        val tally = mutableMapOf<String, DoubleArray>()
        val confirmedPlates = mutableSetOf<String>()
        var lastSeen: Double = 0.0
    }

    private val tracks = mutableMapOf<Int, TrackVotes>()

    fun observe(
        trackId: Int,
        rawReading: String,
        ocrConfidence: Double = 1.0,
        nowSeconds: Double = System.nanoTime() / 1e9,
    ): VoteResult {
        prune(nowSeconds)
        val track = tracks.getOrPut(trackId) { TrackVotes() }
        track.lastSeen = nowSeconds

        val candidate = PlateFormats.correct(rawReading, ocrConfidence)
        if (candidate != null) {
            val entry = track.tally.getOrPut(candidate.plate) { doubleArrayOf(0.0, 0.0) }
            entry[0] += 1.0
            entry[1] += candidate.confidence
        }

        var leaderPlate: String? = null
        var leaderVotes = 0
        var leaderMean = 0.0
        for ((plate, entry) in track.tally) {
            val votes = entry[0].toInt()
            val mean = if (entry[0] > 0) entry[1] / entry[0] else 0.0
            if (votes > leaderVotes || (votes == leaderVotes && mean > leaderMean)) {
                leaderPlate = plate; leaderVotes = votes; leaderMean = mean
            }
        }

        // Confirma a placa observada agora pelos votos dela: no para-brisa
        // vários veículos passam pelo mesmo track de sessão e cada placa
        // confirma uma vez, sem a primeira bloquear as seguintes.
        var confirmed = false
        var newly = false
        if (candidate != null) {
            val entry = track.tally[candidate.plate]
            if (entry != null) {
                val cVotes = entry[0].toInt()
                val cMean = if (entry[0] > 0) entry[1] / entry[0] else 0.0
                if (cVotes >= minVotes && cMean >= minMeanConfidence) {
                    leaderPlate = candidate.plate
                    leaderVotes = cVotes
                    leaderMean = cMean
                    confirmed = true
                    if (track.confirmedPlates.add(candidate.plate)) newly = true
                }
            }
        }
        return VoteResult(
            status = if (confirmed) VoteStatus.CONFIRMED else VoteStatus.UNCERTAIN,
            trackId = trackId,
            plate = if (confirmed) leaderPlate else null,
            votes = leaderVotes,
            meanConfidence = leaderMean,
            newlyConfirmed = newly,
        )
    }

    fun forget(trackId: Int) { tracks.remove(trackId) }

    private fun prune(now: Double) {
        val expired = tracks.filterValues { now - it.lastSeen > trackTtlSeconds }.keys
        expired.forEach { tracks.remove(it) }
    }
}
