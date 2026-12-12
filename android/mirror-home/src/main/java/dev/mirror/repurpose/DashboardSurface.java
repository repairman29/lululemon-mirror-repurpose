package dev.mirror.repurpose;

import org.json.JSONException;
import org.json.JSONObject;

/**
 * What became of the dashboard's drawing surface while the display slept, and
 * what to do about it.
 *
 * <p>When Android turns the display off it takes the window's surface away, and
 * gives a new one when the display comes back. The Mirror's panel is landscape
 * and shown turned to portrait, so the first surface can briefly be the wrong
 * shape. A WebView that is not told to draw again can then show tiles from
 * before (text cut off, bands across it, or a page that looks a size too big or
 * small) until something on the page changes by itself. Here the dashboard is
 * asked to lay itself out again after each such return, and if the page then
 * still measures a viewport other than the view it is in, the built-in page is
 * loaded again, at most once every ten minutes.
 *
 * <p>Plain Java, so that the decisions are tested without a device; the counts
 * appear in {@code health.dashboard.surface}.
 */
final class DashboardSurface {
    enum Action {
        NONE,
        /** Draw again and let the page lay itself out on the surface it has now. */
        REPAINT,
        /** The page did not come back to its view's size: load it again. */
        RELOAD
    }

    /** How long after a repaint the page's own viewport is measured. */
    static final long PROBE_DELAY_MS = 1_500L;
    /** The least time between two reloads, so a page that cannot fit cannot reload forever. */
    static final long RELOAD_INTERVAL_MS = 10 * 60_000L;
    /** CSS pixels the page's viewport may differ from its view's by: rounding, scroll bars. */
    static final float CSS_PIXEL_TOLERANCE = 2f;
    static final float PIXEL_RATIO_TOLERANCE = 0.05f;

    private static boolean surfaceGone;
    private static boolean recoveryPending;
    private static String recoveryReason = "";
    private static int surfaceLosses;
    private static int repaints;
    private static int reloads;
    private static int sizeChanges;
    private static int viewportMismatches;
    private static int renderersGone;
    private static int rendererCrashes;
    private static int widthPixels;
    private static int heightPixels;
    private static float density;
    private static boolean hardwareAccelerated;
    private static int layerType;
    private static int textZoom;
    private static String viewport = "";
    private static boolean viewportMatched = true;
    private static long lastRecoveryElapsed = -1L;
    private static long lastReloadElapsed = -1L;

    private DashboardSurface() {
    }

    /** A new dashboard WebView: its size is learned afresh, and nothing is owed to the old one. */
    static synchronized void created(int nextTextZoom) {
        widthPixels = 0;
        heightPixels = 0;
        density = 0f;
        recoveryPending = false;
        textZoom = nextTextZoom;
        viewport = "";
        viewportMatched = true;
    }

    /** The window's surface went away: the activity stopped, or the display went off. */
    static synchronized void surfaceLost() {
        if (!surfaceGone) {
            surfaceGone = true;
            surfaceLosses++;
        }
    }

    /**
     * The dashboard is in front again.
     *
     * @param webDashboard whether a WebView shows the dashboard; the native one redraws itself
     */
    static synchronized Action resumed(boolean webDashboard, long elapsedRealtime) {
        if (!surfaceGone) {
            return Action.NONE;
        }
        surfaceGone = false;
        return webDashboard ? beginRecovery("surface", elapsedRealtime) : Action.NONE;
    }

    /**
     * The WebView was laid out. A size or density other than the last one, once
     * it has had one, means the page should lay itself out again.
     */
    static synchronized Action laidOut(
            int width,
            int height,
            float nextDensity,
            boolean accelerated,
            int nextLayerType,
            long elapsedRealtime) {
        if (width <= 0 || height <= 0) {
            // Hidden or not yet measured: nothing to draw into.
            return Action.NONE;
        }
        hardwareAccelerated = accelerated;
        layerType = nextLayerType;
        boolean first = widthPixels == 0 || heightPixels == 0;
        boolean same = width == widthPixels
                && height == heightPixels
                && Float.compare(nextDensity, density) == 0;
        widthPixels = width;
        heightPixels = height;
        density = nextDensity;
        if (first || same) {
            return Action.NONE;
        }
        sizeChanges++;
        return beginRecovery("resize", elapsedRealtime);
    }

    /**
     * What the page measured of itself, as {@code innerWidth|innerHeight|devicePixelRatio}.
     *
     * @param builtIn whether the page is Mirror Home's own, which may be reloaded;
     *                a dashboard of someone's own is only reported on
     */
    static synchronized Action probed(String probe, boolean builtIn, long elapsedRealtime) {
        float[] measured = parseProbe(probe);
        boolean owed = recoveryPending;
        recoveryPending = false;
        if (measured == null) {
            viewport = "";
            return Action.NONE;
        }
        viewport = unquote(probe);
        viewportMatched = viewportMatches(
                widthPixels, heightPixels, density, measured[0], measured[1], measured[2]);
        if (viewportMatched) {
            return Action.NONE;
        }
        viewportMismatches++;
        if (!owed || !builtIn) {
            return Action.NONE;
        }
        if (lastReloadElapsed >= 0 && elapsedRealtime - lastReloadElapsed < RELOAD_INTERVAL_MS) {
            return Action.NONE;
        }
        lastReloadElapsed = elapsedRealtime;
        reloads++;
        return Action.RELOAD;
    }

    /** The WebView's renderer ended; the caller builds the dashboard again. */
    static synchronized void rendererGone(boolean crashed) {
        renderersGone++;
        if (crashed) {
            rendererCrashes++;
        }
    }

    /**
     * Whether a page's viewport fills its view at the view's density. Unknown
     * sizes match, since there is nothing to compare.
     */
    static boolean viewportMatches(
            int viewWidthPixels,
            int viewHeightPixels,
            float viewDensity,
            float cssWidth,
            float cssHeight,
            float pixelRatio) {
        if (viewWidthPixels <= 0 || viewHeightPixels <= 0 || viewDensity <= 0f) {
            return true;
        }
        if (Math.abs(pixelRatio - viewDensity) > PIXEL_RATIO_TOLERANCE) {
            return false;
        }
        return Math.abs(cssWidth - viewWidthPixels / viewDensity) <= CSS_PIXEL_TOLERANCE
                && Math.abs(cssHeight - viewHeightPixels / viewDensity) <= CSS_PIXEL_TOLERANCE;
    }

    /** The probe's three numbers, or null for anything else, quoted as evaluateJavascript returns it or not. */
    static float[] parseProbe(String probe) {
        String value = unquote(probe);
        String[] parts = value.split("\\|", -1);
        if (parts.length != 3) {
            return null;
        }
        float[] numbers = new float[3];
        for (int index = 0; index < 3; index++) {
            try {
                numbers[index] = Float.parseFloat(parts[index].trim());
            } catch (NumberFormatException notANumber) {
                return null;
            }
            if (Float.isNaN(numbers[index])
                    || Float.isInfinite(numbers[index])
                    || numbers[index] <= 0f) {
                return null;
            }
        }
        return numbers;
    }

    static synchronized JSONObject snapshot() throws JSONException {
        return new JSONObject()
                .put("surfaceLosses", surfaceLosses)
                .put("repaints", repaints)
                .put("reloads", reloads)
                .put("sizeChanges", sizeChanges)
                .put("viewportMismatches", viewportMismatches)
                .put("viewportMatched", viewportMatched)
                .put("viewport", viewport)
                .put("lastRecoveryReason", recoveryReason)
                .put("lastRecoveryElapsedMs", lastRecoveryElapsed < 0 ? JSONObject.NULL : lastRecoveryElapsed)
                .put("widthPixels", widthPixels)
                .put("heightPixels", heightPixels)
                .put("density", (double) density)
                .put("hardwareAccelerated", hardwareAccelerated)
                .put("layerType", layerTypeName(layerType))
                .put("textZoom", textZoom)
                .put("renderersGone", renderersGone)
                .put("rendererCrashes", rendererCrashes);
    }

    /** Forgets everything; for tests. */
    static synchronized void reset() {
        created(0);
        surfaceGone = false;
        recoveryReason = "";
        surfaceLosses = 0;
        repaints = 0;
        reloads = 0;
        sizeChanges = 0;
        viewportMismatches = 0;
        renderersGone = 0;
        rendererCrashes = 0;
        hardwareAccelerated = false;
        layerType = 0;
        lastRecoveryElapsed = -1L;
        lastReloadElapsed = -1L;
    }

    private static Action beginRecovery(String reason, long elapsedRealtime) {
        recoveryPending = true;
        recoveryReason = reason;
        lastRecoveryElapsed = elapsedRealtime;
        repaints++;
        return Action.REPAINT;
    }

    private static String layerTypeName(int type) {
        // View.LAYER_TYPE_NONE, LAYER_TYPE_SOFTWARE, LAYER_TYPE_HARDWARE.
        switch (type) {
            case 1:
                return "software";
            case 2:
                return "hardware";
            default:
                return "none";
        }
    }

    private static String unquote(String value) {
        if (value == null) {
            return "";
        }
        String trimmed = value.trim();
        if (trimmed.length() >= 2 && trimmed.startsWith("\"") && trimmed.endsWith("\"")) {
            return trimmed.substring(1, trimmed.length() - 1);
        }
        return trimmed;
    }
}
