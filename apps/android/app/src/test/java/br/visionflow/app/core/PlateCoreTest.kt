package br.visionflow.app.core

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

/** Equivalentes JVM dos testes Python de packages/plate-core. */
class PlateCoreTest {

    @Test fun normalize() {
        assertEquals("ABC1D23", PlateFormats.normalize("abc-1d23"))
        assertEquals("ABC1234", PlateFormats.normalize(" ABC 1234 "))
    }

    @Test fun classify() {
        assertEquals(PlateFormat.OLD, PlateFormats.classify("ABC1234"))
        assertEquals(PlateFormat.MERCOSUL, PlateFormats.classify("ABC1D23"))
        assertNull(PlateFormats.classify("AB12345"))
        assertNull(PlateFormats.classify("ABC123"))
        assertTrue(PlateFormats.isValid("abc1d23"))
        assertFalse(PlateFormats.isValid("1234567"))
    }

    @Test fun correctClean() {
        val c = PlateFormats.correct("ABC1D23", 0.95)!!
        assertEquals("ABC1D23", c.plate)
        assertEquals(0, c.corrections)
        assertEquals(0.95, c.confidence, 1e-9)
    }

    @Test fun correctConfusionsByPosition() {
        assertEquals("ABC1234", PlateFormats.correct("A8C1234")!!.plate)
        assertEquals("ABC1254", PlateFormats.correct("ABC12S4")!!.plate)
        assertEquals("ABC1D20", PlateFormats.correct("ABC1D2O")!!.plate)
        assertEquals("OBC1D23", PlateFormats.correct("0BC1D23")!!.plate)
    }

    @Test fun correctPrefersFewerCorrections() {
        assertEquals(PlateFormat.OLD, PlateFormats.correct("ABC1523")!!.format)
        assertEquals(PlateFormat.MERCOSUL, PlateFormats.correct("ABC1S23")!!.format)
    }

    @Test fun correctRejectsImpossible() {
        assertNull(PlateFormats.correct("ABC12"))
        assertNull(PlateFormats.correct("ABC12345"))
        assertNull(PlateFormats.correct("1234567"))
        assertNull(PlateFormats.correct(""))
    }

    @Test fun correctionPenalizesConfidence() {
        val clean = PlateFormats.correct("ABC1234", 1.0)!!
        val fixed = PlateFormats.correct("A8C1234", 1.0)!!
        assertTrue(fixed.confidence < clean.confidence)
    }

    @Test fun confirmsAfterMinVotes() {
        val voter = PlateVoter(minVotes = 3)
        val r1 = voter.observe(1, "ABC1D23", 0.9, 0.0)
        val r2 = voter.observe(1, "ABC1D23", 0.9, 0.1)
        val r3 = voter.observe(1, "ABC1D23", 0.9, 0.2)
        assertEquals(VoteStatus.UNCERTAIN, r1.status)
        assertEquals(VoteStatus.UNCERTAIN, r2.status)
        assertEquals(VoteStatus.CONFIRMED, r3.status)
        assertEquals("ABC1D23", r3.plate)
        assertTrue(r3.newlyConfirmed)
    }

    @Test fun newlyConfirmedOnlyOnce() {
        val voter = PlateVoter(minVotes = 2)
        voter.observe(1, "ABC1234", 0.9, 0.0)
        assertTrue(voter.observe(1, "ABC1234", 0.9, 0.1).newlyConfirmed)
        assertFalse(voter.observe(1, "ABC1234", 0.9, 0.2).newlyConfirmed)
    }

    @Test fun divergentReadingsDoNotConfirmWrongPlate() {
        val voter = PlateVoter(minVotes = 3)
        voter.observe(7, "EIR9A07", 0.8, 0.0)
        voter.observe(7, "EIR0A67", 0.8, 0.1)
        val r = voter.observe(7, "EIR9A07", 0.8, 0.2)
        assertEquals(VoteStatus.UNCERTAIN, r.status)
        assertNull(r.plate)
        val r2 = voter.observe(7, "EIR9A07", 0.8, 0.3)
        assertEquals(VoteStatus.CONFIRMED, r2.status)
        assertEquals("EIR9A07", r2.plate)
    }

    @Test fun lowConfidenceNeverConfirms() {
        val voter = PlateVoter(minVotes = 2, minMeanConfidence = 0.6)
        voter.observe(1, "ABC1234", 0.4, 0.0)
        val r = voter.observe(1, "ABC1234", 0.4, 0.1)
        assertEquals(VoteStatus.UNCERTAIN, r.status)
    }

    @Test fun invalidReadingCountsNothing() {
        val voter = PlateVoter(minVotes = 1)
        val r = voter.observe(1, "??", 0.99, 0.0)
        assertEquals(VoteStatus.UNCERTAIN, r.status)
        assertEquals(0, r.votes)
    }

    @Test fun tracksIndependentAndExpire() {
        val voter = PlateVoter(minVotes = 2, trackTtlSeconds = 10.0)
        voter.observe(1, "ABC1234", 0.9, 0.0)
        voter.observe(2, "XYZ9K87", 0.9, 0.0)
        val r = voter.observe(1, "ABC1234", 0.9, 100.0)
        assertEquals(VoteStatus.UNCERTAIN, r.status)
        assertEquals(1, r.votes)
    }

    @Test fun secondPlateConfirmsAfterFirstSameTrack() {
        val voter = PlateVoter(minVotes = 3, minMeanConfidence = 0.6)
        var r1 = voter.observe(1, "EIR9A07", 0.75, 0.0)
        repeat(2) { r1 = voter.observe(1, "EIR9A07", 0.75, 0.1) }
        assertEquals(true, r1.newlyConfirmed)
        var r2 = voter.observe(1, "ABC1D23", 0.75, 0.2)
        repeat(2) { r2 = voter.observe(1, "ABC1D23", 0.75, 0.3) }
        assertEquals("ABC1D23", r2.plate)
        assertEquals(true, r2.newlyConfirmed)
    }
}
