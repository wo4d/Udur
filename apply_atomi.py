#!/usr/bin/env python3
"""Apply the Atomi Android-only customizations to a Metrolist checkout."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def replace_once(path: str, old: str, new: str) -> None:
    file_path = ROOT / path
    if not file_path.is_file():
        raise SystemExit(f"Missing expected source file: {path}")
    source = file_path.read_text(encoding="utf-8")
    count = source.count(old)
    if count != 1:
        raise SystemExit(
            f"Patch stopped safely: expected exactly 1 match in {path}, found {count}. "
            "The upstream source may have changed; no build was attempted."
        )
    file_path.write_text(source.replace(old, new, 1), encoding="utf-8")


# Launcher name: keep the existing app id, icon, theme, and all other branding.
replace_once(
    "androidApp/build.gradle.kts",
    'manifestPlaceholders["appLabel"] = "Metrolist"',
    'manifestPlaceholders["appLabel"] = "Atomi"',
)
replace_once(
    "androidApp/build.gradle.kts",
    'manifestPlaceholders["appLabel"] = "Metrolist KMP Debug"',
    'manifestPlaceholders["appLabel"] = "Atomi"',
)

# Add an opt-out flag for authentication controls in the shared account menu.
replace_once(
    "shared/src/commonMain/kotlin/com/metrolist/shared/ui/components/AccountPopupDialog.kt",
    "    showStatistics: Boolean = true,\n    showIntegrations: Boolean = true,\n    initialFocusRequester: FocusRequester? = null,",
    "    showStatistics: Boolean = true,\n    showIntegrations: Boolean = true,\n    showAuthenticationOptions: Boolean = true,\n    initialFocusRequester: FocusRequester? = null,",
)
replace_once(
    "shared/src/commonMain/kotlin/com/metrolist/shared/ui/components/AccountPopupDialog.kt",
    "            showStatistics = showStatistics,\n            showIntegrations = showIntegrations,\n            initialFocusRequester = initialFocusRequester,",
    "            showStatistics = showStatistics,\n            showIntegrations = showIntegrations,\n            showAuthenticationOptions = showAuthenticationOptions,\n            initialFocusRequester = initialFocusRequester,",
)
replace_once(
    "shared/src/commonMain/kotlin/com/metrolist/shared/ui/components/AccountPopupDialog.kt",
    "                                showStatistics = showStatistics,\n                                showIntegrations = showIntegrations,\n                                modifier = Modifier.padding(14.dp),",
    "                                showStatistics = showStatistics,\n                                showIntegrations = showIntegrations,\n                                showAuthenticationOptions = showAuthenticationOptions,\n                                modifier = Modifier.padding(14.dp),",
)

account_menu_path = "shared/src/commonMain/kotlin/com/metrolist/shared/ui/components/AccountMenu.kt"
replace_once(
    account_menu_path,
    "    showStatistics: Boolean = true,\n    showIntegrations: Boolean = true,\n    alignToAnchorEnd: Boolean = false,",
    "    showStatistics: Boolean = true,\n    showIntegrations: Boolean = true,\n    showAuthenticationOptions: Boolean = true,\n    alignToAnchorEnd: Boolean = false,",
)
replace_once(
    account_menu_path,
    "                showStatistics = showStatistics,\n                showIntegrations = showIntegrations,\n                modifier = Modifier.padding(14.dp),",
    "                showStatistics = showStatistics,\n                showIntegrations = showIntegrations,\n                showAuthenticationOptions = showAuthenticationOptions,\n                modifier = Modifier.padding(14.dp),",
)
replace_once(
    account_menu_path,
    "    showStatistics: Boolean = true,\n    showIntegrations: Boolean = true,\n    modifier: Modifier = Modifier,",
    "    showStatistics: Boolean = true,\n    showIntegrations: Boolean = true,\n    showAuthenticationOptions: Boolean = true,\n    modifier: Modifier = Modifier,",
)

# Hide the account hero, sign-in/token-login controls, channel switching, and logout
# for the Android app while preserving Statistics, Integrations, Settings, and About.
file_path = ROOT / account_menu_path
source = file_path.read_text(encoding="utf-8")
start_marker = "        AccountMenuGroup(Modifier.expressiveEntrance(0)) {\n            AccountMenuHero("
end_marker = "\n\n        if (showHistory || statisticsVisible) {"
start = source.find(start_marker)
if start < 0:
    raise SystemExit("Patch stopped safely: AccountMenu authentication section was not found.")
end = source.find(end_marker, start)
if end < 0:
    raise SystemExit("Patch stopped safely: end of AccountMenu authentication section was not found.")
auth_section = source[start:end]
if "onTokenLogin" not in auth_section or "onSwitchChannel" not in auth_section or "onLogout" not in auth_section:
    raise SystemExit("Patch stopped safely: authentication section did not match expected content.")
indented = "\n".join("    " + line for line in auth_section.splitlines())
source = source[:start] + "        if (showAuthenticationOptions) {\n" + indented + "\n        }" + source[end:]
file_path.write_text(source, encoding="utf-8")

# Android-only wrapper disables authentication choices; the desktop app remains unchanged.
replace_once(
    "androidApp/src/main/kotlin/com/metrolist/android/ui/components/AccountMenu.kt",
    "        },\n        initialFocusRequester = initialFocusRequester,",
    "        },\n        showAuthenticationOptions = false,\n        initialFocusRequester = initialFocusRequester,",
)

changes = ROOT / "ATOMI-CHANGES.md"
changes.write_text(
    "# Atomi Android build\n\n"
    "Based on the public Metrolist source: https://github.com/MetrolistGroup/Metrolist\n\n"
    "Changes in this custom Android build:\n"
    "- Android launcher label changed to **Atomi** (the original icon, package namespace, app ID, and visual design are retained).\n"
    "- YouTube account sign-in, token-login, channel-switch, and logout controls are hidden from the Android account menu.\n"
    "- Playback, library, player UI, settings, statistics, and integrations are otherwise retained.\n"
    "- The underlying shared authentication implementation is left in place to avoid breaking unrelated code paths.\n\n"
    "The upstream project is licensed under GNU GPL v3. The original LICENSE and copyright notices must be kept with redistributed source.\n",
    encoding="utf-8",
)

print("Atomi customizations applied successfully.")
