package br.visionflow.app.provider

/**
 * Reconhecimento automático do provedor pelo formato da chave colada.
 *
 * Colou a chave, o app configura tudo: provedor, URL base, modelo padrão,
 * forma de autenticação e endpoint de teste — e já testa a conexão.
 * Formato desconhecido não bloqueia: cai no provedor personalizado com o
 * contrato genérico de consulta (Bearer), editável manualmente.
 *
 * Atenção ao Gemini: as chaves novas do AI Studio têm formato `AQ.…` e são
 * rejeitadas como `Authorization: Bearer` no endpoint compatível com
 * OpenAI. A autenticação correta é o header `x-goog-api-key`, sem Bearer,
 * na API nativa (`/v1beta`). Chaves antigas `AIza…` funcionam do mesmo jeito.
 */
data class ProviderProfile(
    val id: String,
    val displayName: String,
    val baseUrl: String,
    val defaultModel: String,
    /** Caminho do teste de conexão (GET) relativo à base. */
    val testPath: String,
    val auth: AuthKind,
    val keyFormatLabel: String,
)

enum class AuthKind { BEARER, GEMINI_HEADER, ANTHROPIC_HEADER }

object ProviderDetect {

    val GEMINI = ProviderProfile(
        id = "gemini",
        displayName = "Google Gemini",
        baseUrl = "https://generativelanguage.googleapis.com/v1beta",
        defaultModel = "gemini-3.5-flash-lite",
        testPath = "/models",
        auth = AuthKind.GEMINI_HEADER,
        keyFormatLabel = "AQ.… ou AIza…",
    )
    val OPENAI = ProviderProfile(
        id = "openai",
        displayName = "OpenAI",
        baseUrl = "https://api.openai.com/v1",
        defaultModel = "gpt-4o-mini",
        testPath = "/models",
        auth = AuthKind.BEARER,
        keyFormatLabel = "sk-…",
    )
    val ANTHROPIC = ProviderProfile(
        id = "anthropic",
        displayName = "Anthropic Claude",
        baseUrl = "https://api.anthropic.com/v1",
        defaultModel = "claude-sonnet-4-5",
        testPath = "/models",
        auth = AuthKind.ANTHROPIC_HEADER,
        keyFormatLabel = "sk-ant-…",
    )
    val OPENROUTER = ProviderProfile(
        id = "openrouter",
        displayName = "OpenRouter",
        baseUrl = "https://openrouter.ai/api/v1",
        defaultModel = "openrouter/auto",
        testPath = "/auth/key",
        auth = AuthKind.BEARER,
        keyFormatLabel = "sk-or-…",
    )
    val GROQ = ProviderProfile(
        id = "groq",
        displayName = "Groq",
        baseUrl = "https://api.groq.com/openai/v1",
        defaultModel = "llama-3.3-70b-versatile",
        testPath = "/models",
        auth = AuthKind.BEARER,
        keyFormatLabel = "gsk_…",
    )
    val CUSTOM = ProviderProfile(
        id = "custom",
        displayName = "Personalizado (consulta veicular)",
        baseUrl = "",
        defaultModel = "",
        testPath = "/",
        auth = AuthKind.BEARER,
        keyFormatLabel = "formato livre",
    )

    val ALL = listOf(GEMINI, OPENAI, ANTHROPIC, OPENROUTER, GROQ, CUSTOM)

    fun byId(id: String): ProviderProfile = ALL.firstOrNull { it.id == id } ?: CUSTOM

    /**
     * Detecta o provedor pelo prefixo/formato da chave (com trim de espaços
     * e quebras da colagem). Retorna null para chave curta demais ou formato
     * desconhecido — nesse caso a UI mantém o modo personalizado.
     */
    fun detect(rawKey: String): ProviderProfile? {
        val key = rawKey.trim()
        if (key.length < 12) return null
        return when {
            key.startsWith("AQ.") || key.startsWith("AIza") -> GEMINI
            key.startsWith("sk-ant-") -> ANTHROPIC
            key.startsWith("sk-or-") -> OPENROUTER
            key.startsWith("gsk_") -> GROQ
            key.startsWith("sk-") -> OPENAI
            else -> null
        }
    }
}
