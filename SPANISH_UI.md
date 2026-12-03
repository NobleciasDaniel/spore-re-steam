# Spanish port interface

The Java frontend now selects Spanish when the phone's language is `es`, including `es-MX`, `es-ES` and other regional variants. This is independent of the game's `locale` setting; the existing game language picker still selects installed `es-es` game resources. No translation files or game assets are supplied by the port.

## Coverage

- Setup: missing-game and missing-file diagnostics, destination instructions, storage permission actions, retry/exit/support buttons.
- Settings: all thirteen setting labels, textual values, graphics/controls headings, restart notice and close action.
- Touch interface: all stage-specific hints, order/select/held-left-button labels, undo/redo, stages and cheats buttons, jump label.
- Layout editor: title, stick/jump labels, reset/done buttons and settings entry.

`PortText.java` centralizes language selection while retaining the upstream inline string pattern. Existing Russian/Ukrainian selection and English fallback are preserved. English-only setup text remains the fallback outside Spanish. Author credit literals remain unchanged because native startup validates them. Stage-button active-state comparisons include the localized labels, so translation does not remove their highlighted state.

The port follows the phone language at creation; restart the app after changing system language. Changing the game's language setting does not change the port UI. The language list retains language endonyms and technical names remain recognizable (GPU, FPS, WASD, GitHub, Patreon).

## Executed validation

2026-12-03: compiled all port Java and the actual SDL2 Android Java sources using Android Studio's bundled JBR `javac --release 11 -encoding UTF-8` against Android SDK platform 35. Compilation passed; existing deprecated-API notes were emitted. This compiles the real Android source, not interfaces fabricated for this check.

A plain-JVM test of `PortText` passed seven locale cases: es-MX, es-ES, es-AR, en-US, ru-RU, uk-UA and pt-BR. It checked both three-language selection and setup's two-language fallback. The private compiled classes/test harness are under `spore-private/build-inputs/java-spanish-check`.

## Remaining verification

No APK installation, screenshots or physical-device UI test has been performed for this change. Check long help lines, landscape buttons and settings columns at the target phone's font/display scales. The existing frontend draws some hints directly on a Canvas and uses fixed-size control areas, so text fit needs device inspection.

Native C++ diagnostics and third-party SDL dialogs are still English. This work does not translate proprietary game content, verify Steam compatibility, or establish working gameplay. A supported executable, complete game resources, native build and device tests remain necessary.
