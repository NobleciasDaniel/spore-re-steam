package com.sporere.game;

import java.util.Locale;

/** Port UI follows the phone language; the game's own locale is a separate setting. */
final class PortText {
    private PortText() {}

    static boolean spanish() {
        return "es".equals(Locale.getDefault().getLanguage());
    }

    static boolean russian() {
        String language = Locale.getDefault().getLanguage();
        return "ru".equals(language) || "uk".equals(language);
    }

    static String choose(String english, String russian, String spanish) {
        return spanish() ? spanish : russian() ? russian : english;
    }

    // Setup had English-only text upstream; preserve that fallback for other languages.
    static String choose(String english, String spanish) {
        return spanish() ? spanish : english;
    }
}
