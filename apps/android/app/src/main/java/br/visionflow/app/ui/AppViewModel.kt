package br.visionflow.app.ui

import android.app.Application
import android.content.Context
import android.os.Build
import android.os.VibrationEffect
import android.os.Vibrator
import android.os.VibratorManager
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import br.visionflow.app.core.PlateFormats
import br.visionflow.app.core.PlateVoter
import br.visionflow.app.core.VoteResult
import br.visionflow.app.core.VoteStatus
import br.visionflow.app.data.HistoryEntry
import br.visionflow.app.data.ListKind
import br.visionflow.app.data.LookupQueueEntry
import br.visionflow.app.data.PlateListEntry
import br.visionflow.app.data.Settings
import br.visionflow.app.data.VisionFlowDatabase
import br.visionflow.app.provider.LookupClient
import br.visionflow.app.provider.LookupQueueProcessor
import br.visionflow.app.provider.RawReading
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.SharingStarted
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.stateIn
import kotlinx.coroutines.launch

class AppViewModel(app: Application) : AndroidViewModel(app) {
    private val db = VisionFlowDatabase.get(app)
    val settings = Settings(app)

    val history: StateFlow<List<HistoryEntry>> = db.history().observeAll()
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), emptyList())
    val plateLists: StateFlow<List<PlateListEntry>> = db.plateLists().observeAll()
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), emptyList())
    val queue: StateFlow<List<LookupQueueEntry>> = db.lookupQueue().observeAll()
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5_000), emptyList())

    // Detector de veículo ainda é spike: um único track da sessão de câmera.
    private val voter = PlateVoter(minVotes = 3, minMeanConfidence = 0.60)
    private val sessionTrackId = 1

    val lastVote = MutableStateFlow<VoteResult?>(null)
    val watchAlert = MutableStateFlow<String?>(null)
    val message = MutableStateFlow<String?>(null)

    fun onReadings(readings: List<RawReading>, source: String) {
        for (reading in readings) {
            val result = voter.observe(sessionTrackId, reading.text, reading.confidence)
            lastVote.value = result
            if (result.status == VoteStatus.CONFIRMED && result.newlyConfirmed) {
                onConfirmed(result, source)
            }
        }
    }

    private fun onConfirmed(result: VoteResult, source: String) {
        val plate = result.plate ?: return
        viewModelScope.launch {
            db.history().insert(
                HistoryEntry(
                    plate = plate,
                    format = PlateFormats.classify(plate)?.name ?: "?",
                    votes = result.votes,
                    meanConfidence = result.meanConfidence,
                    confirmedAtMillis = System.currentTimeMillis(),
                    source = source,
                )
            )
            val listed = db.plateLists().find(plate)
            if (listed != null && listed.kind == ListKind.WATCH.name) {
                watchAlert.value = plate
                vibrate()
            }
        }
    }

    /** Modo demo rotulado: injeta leituras de exemplo, sem câmera. */
    fun runDemo() {
        val demo = listOf(
            RawReading("ABC1D23", 0.9),
            RawReading("ABC1D23", 0.88),
            RawReading("A8C1D23", 0.8), // correção B
            RawReading("XYZ9K87", 0.9),
        )
        onReadings(demo, source = "demo-simulado")
        message.value = "SIMULADO: leituras de exemplo injetadas para testar votação/histórico."
    }

    fun clearHistory() = viewModelScope.launch { db.history().deleteAll() }

    fun addToList(rawPlate: String, kind: ListKind, note: String) {
        val candidate = PlateFormats.correct(rawPlate)
        if (candidate == null) {
            message.value = "Placa inválida: $rawPlate"
            return
        }
        viewModelScope.launch {
            db.plateLists().upsert(
                PlateListEntry(candidate.plate, kind.name, note.trim())
            )
        }
    }

    fun removeFromList(plate: String) =
        viewModelScope.launch { db.plateLists().delete(plate) }

    /** Só chamado após confirmação do usuário (custo exibido antes). */
    fun enqueueLookup(plate: String) {
        viewModelScope.launch {
            db.lookupQueue().insert(LookupQueueEntry(plate = plate))
            LookupQueueProcessor.enqueueWork(getApplication())
            val done = LookupQueueProcessor.processPending(getApplication())
            message.value = if (done > 0) {
                "Consulta de $plate concluída."
            } else {
                "Consulta de $plate na fila (offline, sem provedor ou teto diário atingido)."
            }
        }
    }

    fun processQueueNow() {
        viewModelScope.launch {
            val done = LookupQueueProcessor.processPending(getApplication())
            message.value = "$done consulta(s) processada(s)."
        }
    }

    fun clearFinishedQueue() =
        viewModelScope.launch { db.lookupQueue().clearFinished() }

    fun testConnection() {
        viewModelScope.launch {
            message.value = try {
                val profile = br.visionflow.app.provider.ProviderDetect.byId(settings.providerId)
                "Teste de conexão: " + LookupClient.testConnection(
                    profile, settings.providerBaseUrl, settings.providerApiKey
                )
            } catch (e: Exception) {
                "Teste de conexão falhou: ${e.message}"
            }
        }
    }

    /**
     * Colou a chave: reconhece o provedor pelo formato, configura URL base,
     * modelo e autenticação, salva no cofre (com leitura de volta) e já
     * testa a conexão. Retorna o perfil reconhecido, ou null se o formato
     * é desconhecido (modo personalizado continua disponível).
     */
    fun autoConfigureFromKey(rawKey: String): br.visionflow.app.provider.ProviderProfile? {
        val key = rawKey.trim()
        val profile = br.visionflow.app.provider.ProviderDetect.detect(key) ?: return null
        settings.providerId = profile.id
        settings.providerBaseUrl = profile.baseUrl
        settings.providerModel = profile.defaultModel
        settings.providerApiKey = key
        if (settings.providerApiKey != key) {
            message.value = "Não consegui guardar a chave no cofre do aparelho."
            return profile
        }
        message.value = "Chave reconhecida: ${profile.displayName} (${profile.keyFormatLabel}). " +
            "Configurado automaticamente; testando conexão…"
        testConnection()
        return profile
    }

    fun exportCsv(): String = buildString {
        appendLine("placa,formato,votos,confianca_media,confirmada_em,fonte")
        history.value.forEach {
            appendLine(
                "${it.plate},${it.format},${it.votes}," +
                    "${"%.3f".format(it.meanConfidence)},${it.confirmedAtMillis},${it.source}"
            )
        }
    }

    fun exportJson(): String = history.value.joinToString(
        prefix = "[\n", postfix = "\n]", separator = ",\n"
    ) {
        """{"plate":"${it.plate}","format":"${it.format}","votes":${it.votes},""" +
            """"meanConfidence":${it.meanConfidence},"confirmedAtMillis":${it.confirmedAtMillis},""" +
            """"source":"${it.source}"}"""
    }

    private fun vibrate() {
        val context = getApplication<Application>()
        val vibrator: Vibrator? = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {
            (context.getSystemService(Context.VIBRATOR_MANAGER_SERVICE) as? VibratorManager)
                ?.defaultVibrator
        } else {
            @Suppress("DEPRECATION")
            context.getSystemService(Context.VIBRATOR_SERVICE) as? Vibrator
        }
        vibrator?.vibrate(VibrationEffect.createOneShot(400, VibrationEffect.DEFAULT_AMPLITUDE))
    }
}
