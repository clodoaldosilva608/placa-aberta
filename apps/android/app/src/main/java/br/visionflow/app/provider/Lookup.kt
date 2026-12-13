package br.visionflow.app.provider

import android.content.Context
import androidx.work.Constraints
import androidx.work.CoroutineWorker
import androidx.work.ExistingWorkPolicy
import androidx.work.NetworkType
import androidx.work.OneTimeWorkRequestBuilder
import androidx.work.WorkManager
import androidx.work.WorkerParameters
import br.visionflow.app.data.QueueState
import br.visionflow.app.data.Settings
import br.visionflow.app.data.VisionFlowDatabase
import java.net.HttpURLConnection
import java.net.URL
import java.net.URLEncoder
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext

/**
 * Consulta externa BYOK: o usuário contrata o provedor, cola a própria
 * chave (cofre do aparelho) e define URL base e teto diário. Contrato
 * genérico e declarado: GET {baseUrl}/lookup?plate=ABC1D23 com header
 * Authorization: Bearer <chave>. Sem scraping, sem chave embutida.
 */
object LookupClient {

    /** Testa a conexão do provedor reconhecido, com a autenticação certa. */
    suspend fun testConnection(profile: ProviderProfile, baseUrl: String, apiKey: String): String =
        withContext(Dispatchers.IO) {
            val url = baseUrl.trimEnd('/') + profile.testPath
            val (code, body) = get(url, apiKey, profile.auth)
            when {
                code in 200..299 -> "HTTP $code · ${profile.displayName} respondeu"
                code == 401 || code == 403 -> "HTTP $code · chave recusada pelo ${profile.displayName}"
                else -> "HTTP $code · ${body.take(160)}"
            }
        }

    suspend fun testConnection(baseUrl: String, apiKey: String): String =
        testConnection(ProviderDetect.CUSTOM, baseUrl, apiKey)

    suspend fun lookup(baseUrl: String, apiKey: String, plate: String): String =
        withContext(Dispatchers.IO) {
            val encoded = URLEncoder.encode(plate, "UTF-8")
            val (code, body) = get(
                baseUrl.trimEnd('/') + "/lookup?plate=" + encoded, apiKey, AuthKind.BEARER
            )
            if (code !in 200..299) error("HTTP $code")
            body.take(500)
        }

    private fun get(url: String, apiKey: String, auth: AuthKind): Pair<Int, String> {
        val conn = URL(url).openConnection() as HttpURLConnection
        conn.connectTimeout = 10_000
        conn.readTimeout = 15_000
        conn.requestMethod = "GET"
        if (apiKey.isNotBlank()) {
            when (auth) {
                // Gemini (chave AQ. ou AIza): header próprio, SEM Bearer.
                AuthKind.GEMINI_HEADER -> conn.setRequestProperty("x-goog-api-key", apiKey)
                AuthKind.ANTHROPIC_HEADER -> {
                    conn.setRequestProperty("x-api-key", apiKey)
                    conn.setRequestProperty("anthropic-version", "2023-06-01")
                }
                AuthKind.BEARER -> conn.setRequestProperty("Authorization", "Bearer $apiKey")
            }
        }
        return try {
            val code = conn.responseCode
            val stream = if (code in 200..299) conn.inputStream else conn.errorStream
            code to (stream?.bufferedReader()?.readText() ?: "")
        } finally {
            conn.disconnect()
        }
    }
}

/** Processa a fila offline respeitando teto diário e configuração BYOK. */
object LookupQueueProcessor {
    suspend fun processPending(context: Context): Int {
        val db = VisionFlowDatabase.get(context)
        val settings = Settings(context)
        var done = 0
        for (entry in db.lookupQueue().pending()) {
            if (!settings.canLookupToday()) break
            try {
                val summary = LookupClient.lookup(
                    settings.providerBaseUrl, settings.providerApiKey, entry.plate
                )
                settings.registerLookupUse()
                db.lookupQueue().mark(
                    entry.id, QueueState.DONE.name,
                    System.currentTimeMillis(), summary,
                )
                done++
            } catch (e: Exception) {
                db.lookupQueue().mark(
                    entry.id, QueueState.FAILED.name,
                    System.currentTimeMillis(), e.message ?: "erro de rede",
                )
            }
        }
        return done
    }

    fun enqueueWork(context: Context) {
        val request = OneTimeWorkRequestBuilder<LookupWorker>()
            .setConstraints(
                Constraints.Builder().setRequiredNetworkType(NetworkType.CONNECTED).build()
            )
            .build()
        WorkManager.getInstance(context).enqueueUniqueWork(
            "lookup-queue", ExistingWorkPolicy.KEEP, request
        )
    }
}

class LookupWorker(context: Context, params: WorkerParameters) :
    CoroutineWorker(context, params) {
    override suspend fun doWork(): Result {
        LookupQueueProcessor.processPending(applicationContext)
        return Result.success()
    }
}
