#!/usr/bin/env python3
"""Add Atomi branding, the supplied logo and disable the optional self-updater."""
from pathlib import Path
import base64
import re

ROOT = Path(__file__).resolve().parent


def replace_once(path: str, old: str, new: str) -> None:
    p = ROOT / path
    if not p.is_file():
        raise SystemExit(f"Missing expected file: {path}")
    data = p.read_text(encoding="utf-8")
    count = data.count(old)
    if count != 1:
        raise SystemExit(f"Safe stop: expected one match in {path}, found {count}")
    p.write_text(data.replace(old, new, 1), encoding="utf-8")


# Use Atomi throughout all localized, user-facing strings. Preserve legal attribution.
for p in (ROOT / "shared/src/commonMain/composeResources").glob("values*/strings.xml"):
    data = p.read_text(encoding="utf-8")
    data = data.replace("Creator of Metrolist", "Original project creator")
    data = data.replace(
        "Metrolist is licensed under GPL-3.0",
        "Atomi is based on __ATOMI_UPSTREAM__ and is licensed under GPL-3.0",
    )
    data = data.replace("like Metrolist 13", "like the classic recommendation flow")
    data = re.sub(r"\bMetrolist\b", "Atomi", data)
    data = data.replace("__ATOMI_UPSTREAM__", "Metrolist")
    p.write_text(data, encoding="utf-8")


# Decode the exact picture supplied by the user for the launcher and About screen.
asset = ROOT / "atomi-logo.jpg.b64"
if not asset.is_file():
    raise SystemExit("Missing builder asset: atomi-logo.jpg.b64")
try:
    logo = base64.b64decode(asset.read_text(encoding="ascii").strip(), validate=True)
except Exception as exc:
    raise SystemExit(f"Invalid Atomi logo data: {exc}")
if not (logo.startswith(bytes((0xFF, 0xD8, 0xFF))) or (logo.startswith(b"RIFF") and logo[8:12] == b"WEBP")):
    raise SystemExit("Atomi logo is not a supported JPEG or WebP image.")

# Preserve the supplied image format so Android can decode it correctly.
ext = "webp" if logo.startswith(b"RIFF") else "jpg"
launcher = ROOT / f"androidApp/src/main/res/drawable-nodpi/atomi_logo.{ext}"
launcher.parent.mkdir(parents=True, exist_ok=True)
launcher.write_bytes(logo)

shared_drawable = ROOT / "shared/src/commonMain/composeResources/drawable"
old_logo = shared_drawable / "logo.png"
new_logo = shared_drawable / f"logo.{ext}"
if not shared_drawable.is_dir() or not old_logo.is_file():
    raise SystemExit("Could not locate the shared About-screen logo.")
old_logo.unlink()
new_logo.write_bytes(logo)

# Point the default adaptive and legacy launcher icons to the new picture.
foreground = ROOT / "androidApp/src/main/res/drawable/ic_launcher_foreground.xml"
existing = foreground.read_text(encoding="utf-8")
if "ic_launcher_glyph" not in existing or "<vector" not in existing:
    raise SystemExit("Unexpected launcher foreground; stopped instead of overwriting it.")
foreground.write_text(
    '<bitmap xmlns:android="http://schemas.android.com/apk/res/android"\n'
    '    android:src="@drawable/atomi_logo"\n'
    '    android:gravity="fill" />\n',
    encoding="utf-8",
)

# Do not leave the old monochrome Metrolist mark on supported launchers or Android Auto.
replace_once(
    "androidApp/src/main/res/mipmap-anydpi-v26/ic_launcher.xml",
    '    <monochrome android:drawable="@drawable/ic_launcher_monochrome" />\n',
    "",
)
replace_once(
    "androidApp/src/main/AndroidManifest.xml",
    '            android:resource="@drawable/ic_launcher_monochrome" />',
    '            android:resource="@drawable/atomi_logo" />',
)

# Disable the app's own updater and remove only its package-install permissions.
replace_once(
    "androidApp/build.gradle.kts",
    'buildConfigField("Boolean", "UPDATER_ENABLED", "true")',
    'buildConfigField("Boolean", "UPDATER_ENABLED", "false")',
)
replace_once(
    "androidApp/src/main/AndroidManifest.xml",
    '    <!-- Required by the user-initiated updater in direct-distribution builds. -->\n'
    '    <uses-permission\n'
    '        android:name="android.permission.REQUEST_INSTALL_PACKAGES"\n'
    '        tools:ignore="RequestInstallPackagesPolicy" />\n'
    '    <!-- Lets updates install without a prompt once Metrolist is its own installer (Android 12+). -->\n'
    '    <uses-permission android:name="android.permission.UPDATE_PACKAGES_WITHOUT_USER_ACTION" />\n',
    "",
)

# The source zip should contain the actual logo resource, not its temporary base64 transport file.
asset.unlink()

changelog = ROOT / "ATOMI-CHANGES.md"
if changelog.is_file():
    with changelog.open("a", encoding="utf-8") as f:
        f.write(
            "\nAdditional customizations:\n"
            "- Atomi replaces the old product name throughout localized UI strings.\n"
            "- The supplied picture is used as the launcher icon and About-screen logo.\n"
            "- In-app self-updating and its special installer permissions are disabled.\n"
            "- Permissions required by optional music features remain.\n"
        )

print("Atomi brand, logo, login-menu, and updater changes applied.")
