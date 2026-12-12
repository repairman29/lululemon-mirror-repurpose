package dev.mirror.repurpose;

import static org.junit.Assert.assertArrayEquals;
import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertNull;
import static org.junit.Assert.assertTrue;

import org.json.JSONObject;
import org.junit.Before;
import org.junit.Test;

public final class DashboardSurfaceTest {
    /** The Mirror's portrait view: 1080 x 1920 pixels at density 2.625 is 411 x 731 CSS pixels. */
    private static final int WIDTH = 1080;
    private static final int HEIGHT = 1920;
    private static final float DENSITY = 2.625f;
    private static final String FITTING = "\"411.42856|731.4286|2.625\"";
    /** What a page measures when its layout was made for the landscape surface before rotation. */
    private static final String LANDSCAPE = "\"731|411|2.625\"";

    @Before
    public void startFresh() {
        DashboardSurface.reset();
        DashboardSurface.created(100);
        assertEquals(
                DashboardSurface.Action.NONE,
                DashboardSurface.laidOut(WIDTH, HEIGHT, DENSITY, true, 0, 1_000));
    }

    @Test
    public void nothingIsOwedWhileTheSurfaceStays() throws Exception {
        assertEquals(DashboardSurface.Action.NONE, DashboardSurface.resumed(true, 2_000));
        assertEquals(
                DashboardSurface.Action.NONE,
                DashboardSurface.laidOut(WIDTH, HEIGHT, DENSITY, true, 0, 2_000));
        assertEquals(DashboardSurface.Action.NONE, DashboardSurface.probed(FITTING, true, 3_000));
        JSONObject snapshot = DashboardSurface.snapshot();
        assertEquals(0, snapshot.getInt("repaints"));
        assertEquals(0, snapshot.getInt("surfaceLosses"));
        assertTrue(snapshot.getBoolean("viewportMatched"));
    }

    @Test
    public void aDisplayThatSleptAndWokeIsDrawnAgainOnce() throws Exception {
        DashboardSurface.surfaceLost();
        // The screen going off and the activity stopping are one loss, not two.
        DashboardSurface.surfaceLost();

        assertEquals(DashboardSurface.Action.REPAINT, DashboardSurface.resumed(true, 60_000));
        assertEquals(DashboardSurface.Action.NONE, DashboardSurface.resumed(true, 60_100));

        JSONObject snapshot = DashboardSurface.snapshot();
        assertEquals(1, snapshot.getInt("surfaceLosses"));
        assertEquals(1, snapshot.getInt("repaints"));
        assertEquals("surface", snapshot.getString("lastRecoveryReason"));
        assertEquals(60_000L, snapshot.getLong("lastRecoveryElapsedMs"));
    }

    @Test
    public void theNativeDashboardNeedsNoRepaint() throws Exception {
        DashboardSurface.surfaceLost();
        assertEquals(DashboardSurface.Action.NONE, DashboardSurface.resumed(false, 60_000));
        // And the loss is settled: a web dashboard shown later owes nothing for it.
        assertEquals(DashboardSurface.Action.NONE, DashboardSurface.resumed(true, 61_000));
    }

    @Test
    public void aNewSizeOrDensityAsksThePageToLayItselfOutAgain() throws Exception {
        assertEquals(
                DashboardSurface.Action.REPAINT,
                DashboardSurface.laidOut(HEIGHT, WIDTH, DENSITY, true, 0, 2_000));
        assertEquals(
                DashboardSurface.Action.REPAINT,
                DashboardSurface.laidOut(HEIGHT, WIDTH, 2f, true, 0, 3_000));
        JSONObject snapshot = DashboardSurface.snapshot();
        assertEquals(2, snapshot.getInt("sizeChanges"));
        assertEquals("resize", snapshot.getString("lastRecoveryReason"));
        assertEquals(WIDTH, snapshot.getInt("heightPixels"));
        assertEquals(2.0, snapshot.getDouble("density"), 0.0);
    }

    @Test
    public void aHiddenViewIsNotASizeChange() {
        assertEquals(
                DashboardSurface.Action.NONE,
                DashboardSurface.laidOut(0, 0, DENSITY, true, 0, 2_000));
        assertEquals(
                DashboardSurface.Action.NONE,
                DashboardSurface.laidOut(WIDTH, HEIGHT, DENSITY, true, 0, 3_000));
    }

    @Test
    public void aNewWebViewLearnsItsSizeAfresh() {
        DashboardSurface.created(100);
        assertEquals(
                DashboardSurface.Action.NONE,
                DashboardSurface.laidOut(HEIGHT, WIDTH, DENSITY, true, 0, 2_000));
    }

    @Test
    public void aPageThatStillDoesNotFitAfterARepaintIsReloaded() throws Exception {
        DashboardSurface.surfaceLost();
        assertEquals(DashboardSurface.Action.REPAINT, DashboardSurface.resumed(true, 60_000));

        assertEquals(DashboardSurface.Action.RELOAD, DashboardSurface.probed(LANDSCAPE, true, 61_500));

        JSONObject snapshot = DashboardSurface.snapshot();
        assertEquals(1, snapshot.getInt("reloads"));
        assertEquals(1, snapshot.getInt("viewportMismatches"));
        assertFalse(snapshot.getBoolean("viewportMatched"));
        assertEquals("731|411|2.625", snapshot.getString("viewport"));
    }

    @Test
    public void aPageThatFitsAfterARepaintIsLeftAlone() throws Exception {
        DashboardSurface.surfaceLost();
        DashboardSurface.resumed(true, 60_000);

        assertEquals(DashboardSurface.Action.NONE, DashboardSurface.probed(FITTING, true, 61_500));
        assertEquals(0, DashboardSurface.snapshot().getInt("reloads"));
    }

    @Test
    public void aMismatchWithNoRecoveryOwedIsOnlyReported() throws Exception {
        assertEquals(DashboardSurface.Action.NONE, DashboardSurface.probed(LANDSCAPE, true, 2_000));
        JSONObject snapshot = DashboardSurface.snapshot();
        assertEquals(1, snapshot.getInt("viewportMismatches"));
        assertEquals(0, snapshot.getInt("reloads"));
    }

    @Test
    public void someonesOwnDashboardIsNeverReloaded() throws Exception {
        // Without a viewport tag a page lays out 980 CSS pixels wide, as it chose.
        DashboardSurface.surfaceLost();
        DashboardSurface.resumed(true, 60_000);
        assertEquals(
                DashboardSurface.Action.NONE,
                DashboardSurface.probed("\"980|1742|2.625\"", false, 61_500));
        assertEquals(0, DashboardSurface.snapshot().getInt("reloads"));
    }

    @Test
    public void reloadsAreAtMostOneInTenMinutes() {
        DashboardSurface.surfaceLost();
        DashboardSurface.resumed(true, 60_000);
        assertEquals(DashboardSurface.Action.RELOAD, DashboardSurface.probed(LANDSCAPE, true, 61_500));

        DashboardSurface.surfaceLost();
        DashboardSurface.resumed(true, 120_000);
        assertEquals(DashboardSurface.Action.NONE, DashboardSurface.probed(LANDSCAPE, true, 121_500));

        long later = 61_500 + DashboardSurface.RELOAD_INTERVAL_MS;
        DashboardSurface.surfaceLost();
        DashboardSurface.resumed(true, later - 1_500);
        assertEquals(DashboardSurface.Action.RELOAD, DashboardSurface.probed(LANDSCAPE, true, later));
    }

    @Test
    public void aRecoveryIsSettledByOneProbeOnly() {
        DashboardSurface.surfaceLost();
        DashboardSurface.resumed(true, 60_000);
        assertEquals(DashboardSurface.Action.NONE, DashboardSurface.probed(FITTING, true, 61_500));
        // A later mismatch belongs to no recovery.
        assertEquals(DashboardSurface.Action.NONE, DashboardSurface.probed(LANDSCAPE, true, 62_000));
    }

    @Test
    public void anUnreadableProbeOwesNothingAndClearsTheViewport() throws Exception {
        DashboardSurface.surfaceLost();
        DashboardSurface.resumed(true, 60_000);
        assertEquals(DashboardSurface.Action.NONE, DashboardSurface.probed("null", true, 61_500));
        assertEquals("", DashboardSurface.snapshot().getString("viewport"));
        assertEquals(DashboardSurface.Action.NONE, DashboardSurface.probed(LANDSCAPE, true, 62_000));
    }

    @Test
    public void probesAreReadQuotedOrNot() {
        assertArrayEquals(new float[]{411f, 731f, 2.625f}, DashboardSurface.parseProbe("\"411|731|2.625\""), 0f);
        assertArrayEquals(new float[]{411f, 731f, 2.625f}, DashboardSurface.parseProbe(" 411|731|2.625 "), 0f);
        assertNull(DashboardSurface.parseProbe(null));
        assertNull(DashboardSurface.parseProbe(""));
        assertNull(DashboardSurface.parseProbe("null"));
        assertNull(DashboardSurface.parseProbe("411|731"));
        assertNull(DashboardSurface.parseProbe("411|731|2.625|1"));
        assertNull(DashboardSurface.parseProbe("411|tall|2.625"));
        assertNull(DashboardSurface.parseProbe("0|731|2.625"));
        assertNull(DashboardSurface.parseProbe("NaN|731|2.625"));
        assertNull(DashboardSurface.parseProbe("Infinity|731|2.625"));
    }

    @Test
    public void theViewportMatchesWithinRoundingOnly() {
        assertTrue(DashboardSurface.viewportMatches(WIDTH, HEIGHT, DENSITY, 411f, 731f, 2.625f));
        assertTrue(DashboardSurface.viewportMatches(WIDTH, HEIGHT, DENSITY, 413f, 733f, 2.6f));
        assertFalse(DashboardSurface.viewportMatches(WIDTH, HEIGHT, DENSITY, 414f, 731f, 2.625f));
        assertFalse(DashboardSurface.viewportMatches(WIDTH, HEIGHT, DENSITY, 411f, 731f, 2f));
        assertFalse(DashboardSurface.viewportMatches(WIDTH, HEIGHT, DENSITY, 731f, 411f, 2.625f));
        // Nothing measured yet: nothing to hold against the page.
        assertTrue(DashboardSurface.viewportMatches(0, 0, DENSITY, 980f, 1742f, 1f));
        assertTrue(DashboardSurface.viewportMatches(WIDTH, HEIGHT, 0f, 980f, 1742f, 1f));
    }

    @Test
    public void theRendererEndingIsCounted() throws Exception {
        DashboardSurface.rendererGone(false);
        DashboardSurface.rendererGone(true);
        JSONObject snapshot = DashboardSurface.snapshot();
        assertEquals(2, snapshot.getInt("renderersGone"));
        assertEquals(1, snapshot.getInt("rendererCrashes"));
    }

    @Test
    public void theSnapshotSaysHowTheDashboardIsDrawn() throws Exception {
        DashboardSurface.laidOut(WIDTH, HEIGHT, DENSITY, false, 1, 2_000);
        JSONObject snapshot = DashboardSurface.snapshot();
        assertFalse(snapshot.getBoolean("hardwareAccelerated"));
        assertEquals("software", snapshot.getString("layerType"));
        assertEquals(100, snapshot.getInt("textZoom"));
        assertEquals(WIDTH, snapshot.getInt("widthPixels"));
        assertTrue(snapshot.isNull("lastRecoveryElapsedMs"));

        DashboardSurface.laidOut(WIDTH, HEIGHT, DENSITY, true, 2, 3_000);
        assertEquals("hardware", DashboardSurface.snapshot().getString("layerType"));
    }
}
