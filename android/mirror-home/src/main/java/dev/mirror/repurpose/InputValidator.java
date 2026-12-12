package dev.mirror.repurpose;

import java.net.URI;
import java.nio.charset.StandardCharsets;
public final class InputValidator {
    private InputValidator() {
    }

    public static boolean validSsid(String ssid) {
        if (ssid == null) {
            return false;
        }
        int length = ssid.getBytes(StandardCharsets.UTF_8).length;
        return length >= 1 && length <= 32;
    }

    public static boolean validWpaPassphrase(String passphrase) {
        if (passphrase == null) {
            return false;
        }
        if (passphrase.matches("[0-9a-fA-F]{64}")) {
            return true;
        }
        // A passphrase is printable text (IEEE 802.11i). wpa_supplicant writes it
        // into its configuration file between quotes and unescaped, so a line
        // break or other control character would end that line early.
        for (int index = 0; index < passphrase.length(); index++) {
            char character = passphrase.charAt(index);
            if (character < 0x20 || character == 0x7f) {
                return false;
            }
        }
        int length = passphrase.getBytes(StandardCharsets.UTF_8).length;
        return length >= 8 && length <= 63;
    }

    /**
     * An SSID or passphrase as Android's {@code WifiConfiguration} wants it:
     * between double quotes, as it is. Android takes off the outer quotes and
     * uses what is between them byte for byte (the SSID hex-encoded, the
     * passphrase up to the last quote), and it hands SSIDs back the same way,
     * so escaping a backslash or quote here would change the network's name
     * or key and no longer match the network once saved.
     */
    public static String wifiQuoted(String value) {
        return "\"" + value + "\"";
    }

    public static boolean validDashboardUrl(String value) {
        if (value == null || value.isEmpty()) {
            return true;
        }
        try {
            URI uri = URI.create(value);
            String scheme = uri.getScheme();
            return uri.getHost() != null
                    && ("http".equalsIgnoreCase(scheme) || "https".equalsIgnoreCase(scheme));
        } catch (IllegalArgumentException ignored) {
            return false;
        }
    }

    public static boolean validMediaUrl(String value) {
        if (value == null || value.isEmpty()) {
            return false;
        }
        try {
            URI uri = URI.create(value);
            String scheme = uri.getScheme();
            return uri.getHost() != null
                    && ("http".equalsIgnoreCase(scheme)
                    || "https".equalsIgnoreCase(scheme)
                    || "rtsp".equalsIgnoreCase(scheme));
        } catch (IllegalArgumentException ignored) {
            return false;
        }
    }

    public static boolean validTimeZone(String value) {
        if (value == null || value.isEmpty() || value.length() > 64) {
            return false;
        }
        if ("UTC".equals(value) || "GMT".equals(value)) {
            return true;
        }
        int separator = value.indexOf('/');
        if (separator < 1 || separator == value.length() - 1) {
            return false;
        }
        for (int index = 0; index < value.length(); index++) {
            char character = value.charAt(index);
            if (!(Character.isLetterOrDigit(character)
                    || character == '/'
                    || character == '_'
                    || character == '+'
                    || character == '-'
                    || character == '.')) {
                return false;
            }
        }
        return true;
    }

    public static int parseTimeMinutes(String value) {
        if (value == null || !value.matches("(?:[01][0-9]|2[0-3]):[0-5][0-9]")) {
            return -1;
        }
        return Integer.parseInt(value.substring(0, 2)) * 60
                + Integer.parseInt(value.substring(3, 5));
    }
}
