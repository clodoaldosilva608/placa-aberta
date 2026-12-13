package br.visionflow.app.data

import android.content.Context
import android.content.SharedPreferences
import androidx.security.crypto.EncryptedSharedPreferences
import androidx.security.crypto.MasterKey
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale

/**
 * Ajustes BYOK. A chave do provedor fica em EncryptedSharedPreferences
 * (Android Keystore) — nunca em texto puro, nunca embutida no APK.
 */
class Settings(context: Context) {
    private val prefs: SharedPreferences = run {
        val masterKey = MasterKey.Builder(context)
            .setKeyScheme(MasterKey.KeyScheme.AES256_GCM)
            .build()
        EncryptedSharedPreferences.create(
            context,
            "visionflow-secure-settings",
            masterKey,
            EncryptedSharedPreferences.PrefKeyEncryptionScheme.AES256_SIV,
            EncryptedSharedPreferences.PrefValueEncryptionScheme.AES256_GCM,
        )
    }

    var providerBaseUrl: String
        get() = prefs.getString(KEY_BASE_URL, "") ?: ""
        set(value) = prefs.edit().putString(KEY_BASE_URL, value.trim()).apply()

    var providerId: String
        get() = prefs.getString(KEY_PROVIDER_ID, "custom") ?: "custom"
        set(value) = prefs.edit().putString(KEY_PROVIDER_ID, value).apply()

    var providerModel: String
        get() = prefs.getString(KEY_MODEL, "") ?: ""
        set(value) = prefs.edit().putString(KEY_MODEL, value.trim()).apply()

    var providerApiKey: String
        get() = prefs.getString(KEY_API_KEY, "") ?: ""
        set(value) = prefs.edit().putString(KEY_API_KEY, value.trim()).apply()

    /** Teto de consultas pagas por dia (0 = consultas desativadas). */
    var dailyLookupCap: Int
        get() = prefs.getInt(KEY_DAILY_CAP, 0)
        set(value) = prefs.edit().putInt(KEY_DAILY_CAP, value.coerceAtLeast(0)).apply()

    /** Custo estimado por consulta, em centavos, só para exibição/confirmação. */
    var estimatedCostCents: Int
        get() = prefs.getInt(KEY_COST_CENTS, 0)
        set(value) = prefs.edit().putInt(KEY_COST_CENTS, value.coerceAtLeast(0)).apply()

    fun lookupsUsedToday(): Int {
        val today = SimpleDateFormat("yyyy-MM-dd", Locale.US).format(Date())
        return if (prefs.getString(KEY_USAGE_DAY, "") == today) {
            prefs.getInt(KEY_USAGE_COUNT, 0)
        } else 0
    }

    fun registerLookupUse() {
        val today = SimpleDateFormat("yyyy-MM-dd", Locale.US).format(Date())
        val count = lookupsUsedToday() + 1
        prefs.edit().putString(KEY_USAGE_DAY, today).putInt(KEY_USAGE_COUNT, count).apply()
    }

    fun canLookupToday(): Boolean =
        providerBaseUrl.isNotBlank() && providerApiKey.isNotBlank() &&
            dailyLookupCap > 0 && lookupsUsedToday() < dailyLookupCap

    private companion object {
        const val KEY_BASE_URL = "provider_base_url"
        const val KEY_PROVIDER_ID = "provider_id"
        const val KEY_MODEL = "provider_model"
        const val KEY_API_KEY = "provider_api_key"
        const val KEY_DAILY_CAP = "daily_lookup_cap"
        const val KEY_COST_CENTS = "estimated_cost_cents"
        const val KEY_USAGE_DAY = "usage_day"
        const val KEY_USAGE_COUNT = "usage_count"
    }
}
