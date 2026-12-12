package dev.mirror.repurpose;

import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertTrue;

import org.junit.Test;

public final class WriteWatchTest {
    private static final long LIMIT = 15_000_000_000L;

    @Test
    public void idleConnectionIsNeverStalled() {
        WriteWatch watch = new WriteWatch();
        assertFalse(watch.stalled(Long.MAX_VALUE, LIMIT));
    }

    @Test
    public void writeThatOutlastsTheLimitIsStalled() {
        WriteWatch watch = new WriteWatch();
        watch.begin(1_000L);
        assertFalse(watch.stalled(1_000L + LIMIT, LIMIT));
        assertTrue(watch.stalled(1_000L + LIMIT + 1, LIMIT));
    }

    @Test
    public void finishedWriteIsNotStalled() {
        WriteWatch watch = new WriteWatch();
        watch.begin(0L);
        watch.end();
        assertFalse(watch.stalled(10 * LIMIT, LIMIT));
    }

    @Test
    public void nanoTimeMayBeNegative() {
        // System.nanoTime() has an arbitrary origin and can be negative.
        WriteWatch watch = new WriteWatch();
        watch.begin(-LIMIT);
        assertFalse(watch.stalled(-1L, LIMIT));
        assertTrue(watch.stalled(1L, LIMIT));
    }
}
