package br.visionflow.app.provider

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

class ProviderDetectTest {

    @Test
    fun geminiNewAndOldFormats() {
        assertEquals("gemini", ProviderDetect.detect("AQ.Ab8RN6exemploDeChaveNova123")?.id)
        assertEquals("gemini", ProviderDetect.detect("AIzaSyExemploDeChaveAntiga123456")?.id)
        // Gemini nunca usa Bearer (chave AQ. é rejeitada assim)
        assertEquals(AuthKind.GEMINI_HEADER, ProviderDetect.GEMINI.auth)
    }

    @Test
    fun otherProvidersByPrefix() {
        assertEquals("anthropic", ProviderDetect.detect("sk-ant-api03-exemplo123456")?.id)
        assertEquals("openrouter", ProviderDetect.detect("sk-or-v1-exemplo123456789")?.id)
        assertEquals("groq", ProviderDetect.detect("gsk_exemplo1234567890123")?.id)
        assertEquals("openai", ProviderDetect.detect("sk-proj-exemplo123456789")?.id)
    }

    @Test
    fun trimsPastedWhitespace() {
        assertEquals("gemini", ProviderDetect.detect("  AQ.Ab8RN6exemplo123456 \n")?.id)
    }

    @Test
    fun unknownOrShortIsNull() {
        assertNull(ProviderDetect.detect(""))
        assertNull(ProviderDetect.detect("abc"))
        assertNull(ProviderDetect.detect("chave-de-consulta-veicular-123"))
    }
}
