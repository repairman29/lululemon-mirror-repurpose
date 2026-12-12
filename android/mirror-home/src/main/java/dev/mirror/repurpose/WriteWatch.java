package dev.mirror.repurpose;

/**
 * Notices a socket write that has not finished. Java sockets have no write
 * timeout: a peer that keeps its connection open but stops reading (a phone
 * that suspended the casting app, say) blocks the writer once the send buffer
 * fills, and the FCast server writes every client's updates from one thread,
 * so one such peer would stop updates to all of them for good. A watchdog
 * asks {@link #stalled} and closes the socket, which ends the blocked write.
 */
final class WriteWatch {
    private final Object lock = new Object();
    private boolean writing;
    private long startedAtNanos;

    /** A write is starting at {@code nowNanos} (from {@link System#nanoTime()}). */
    void begin(long nowNanos) {
        synchronized (lock) {
            writing = true;
            startedAtNanos = nowNanos;
        }
    }

    /** The write finished, or failed. */
    void end() {
        synchronized (lock) {
            writing = false;
        }
    }

    /** Whether a write has been under way for longer than {@code limitNanos}. */
    boolean stalled(long nowNanos, long limitNanos) {
        synchronized (lock) {
            return writing && nowNanos - startedAtNanos > limitNanos;
        }
    }
}
