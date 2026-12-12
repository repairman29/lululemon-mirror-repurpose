package dev.mirror.repurpose;

/**
 * Turns the numbers a caster sends (FCast or the control API) into values the
 * player accepts. Both paths read them with {@code optDouble}, which yields
 * NaN for the text "NaN", and Media3's {@code PlaybackParameters} rejects a
 * speed that is not above zero by throwing on the main thread, which ends the
 * whole process. So a number that is not finite never reaches the player.
 */
final class PlaybackValues {
    static final float MIN_SPEED = 0.25f;
    static final float MAX_SPEED = 4f;

    private PlaybackValues() {
    }

    /** A playback speed within what the player supports, or {@code fallback} when not a number. */
    static float speed(double requested, float fallback) {
        return clamp(requested, MIN_SPEED, MAX_SPEED, fallback);
    }

    /** A volume from 0 to 1, or {@code fallback} when not a number. */
    static float volume(double requested, float fallback) {
        return clamp(requested, 0f, 1f, fallback);
    }

    /** A start or seek position in milliseconds: zero for anything before the start or not finite. */
    static long positionMillis(double seconds) {
        if (!usable(seconds) || seconds <= 0) {
            return 0L;
        }
        double millis = seconds * 1000.0;
        return millis >= Long.MAX_VALUE ? Long.MAX_VALUE : (long) millis;
    }

    /** Whether a number asked for may be acted on at all. */
    static boolean usable(double value) {
        return !Double.isNaN(value) && !Double.isInfinite(value);
    }

    private static float clamp(double value, float minimum, float maximum, float fallback) {
        if (Double.isNaN(value)) {
            return fallback;
        }
        if (value < minimum) {
            return minimum;
        }
        if (value > maximum) {
            return maximum;
        }
        return (float) value;
    }
}
