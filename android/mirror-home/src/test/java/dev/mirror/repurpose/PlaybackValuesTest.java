package dev.mirror.repurpose;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertTrue;

import org.junit.Test;

public final class PlaybackValuesTest {
    @Test
    public void notANumberSpeedFallsBackInsteadOfReachingThePlayer() {
        // Media3's PlaybackParameters throws for a speed that is not above
        // zero; a caster sending "NaN" must not end the process.
        float speed = PlaybackValues.speed(Double.NaN, 1f);
        assertEquals(1f, speed, 0f);
        assertTrue(speed > 0);
    }

    @Test
    public void speedStaysWithinWhatThePlayerSupports() {
        assertEquals(1.5f, PlaybackValues.speed(1.5, 1f), 0f);
        assertEquals(PlaybackValues.MIN_SPEED, PlaybackValues.speed(0, 1f), 0f);
        assertEquals(PlaybackValues.MIN_SPEED, PlaybackValues.speed(-3, 1f), 0f);
        assertEquals(PlaybackValues.MIN_SPEED, PlaybackValues.speed(Double.NEGATIVE_INFINITY, 1f), 0f);
        assertEquals(PlaybackValues.MAX_SPEED, PlaybackValues.speed(100, 1f), 0f);
        assertEquals(PlaybackValues.MAX_SPEED, PlaybackValues.speed(Double.POSITIVE_INFINITY, 1f), 0f);
    }

    @Test
    public void volumeIsBetweenZeroAndOne() {
        assertEquals(0.4f, PlaybackValues.volume(0.4, 1f), 1e-6f);
        assertEquals(0f, PlaybackValues.volume(-1, 1f), 0f);
        assertEquals(1f, PlaybackValues.volume(7, 1f), 0f);
        assertEquals(0.3f, PlaybackValues.volume(Double.NaN, 0.3f), 0f);
    }

    @Test
    public void positionsStartAtZeroAndNeverOverflow() {
        assertEquals(0L, PlaybackValues.positionMillis(Double.NaN));
        assertEquals(0L, PlaybackValues.positionMillis(-5));
        assertEquals(0L, PlaybackValues.positionMillis(Double.NEGATIVE_INFINITY));
        assertEquals(12_500L, PlaybackValues.positionMillis(12.5));
        assertEquals(0L, PlaybackValues.positionMillis(Double.POSITIVE_INFINITY));
        assertEquals(Long.MAX_VALUE, PlaybackValues.positionMillis(1e300));
    }

    @Test
    public void onlyFiniteNumbersAreActedOn() {
        assertTrue(PlaybackValues.usable(0));
        assertTrue(PlaybackValues.usable(-2.5));
        assertFalse(PlaybackValues.usable(Double.NaN));
        assertFalse(PlaybackValues.usable(Double.POSITIVE_INFINITY));
        assertFalse(PlaybackValues.usable(Double.NEGATIVE_INFINITY));
    }
}
