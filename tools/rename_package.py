"""Assign the rebuilt YTCar a separate Android application ID."""
import re
import sys
from pathlib import Path
from xml.etree import ElementTree as ET

SOURCE = "com.ltdat.ytcar"
TARGET = "com.duongtran.ytcar"
CODE = "com.otonoj1301.ytcar"
ANDROID = "http://schemas.android.com/apk/res/android"


def rename_manifest(path):
    data = path.read_text(encoding="utf-8")
    manifest = ET.fromstring(data)
    if manifest.get("package") not in (SOURCE, TARGET):
        raise ValueError("Unexpected input application ID")

    # Change only identifiers owned by this app. Component names still point
    # to the original classes, which are fully qualified in the manifest.
    for suffix in ("", ".artwork", ".androidx-startup",
                   ".DYNAMIC_RECEIVER_NOT_EXPORTED_PERMISSION"):
        data = data.replace(f'"{SOURCE}{suffix}"', f'"{TARGET}{suffix}"')
    updated = ET.fromstring(data)
    authorities = {p.get(f"{{{ANDROID}}}authorities")
                   for p in updated.findall("application/provider")}
    if not {TARGET + ".artwork", TARGET + ".androidx-startup"} <= authorities:
        raise ValueError("Missing renamed provider authority")
    for tag in ("permission", "uses-permission"):
        names = {n.get(f"{{{ANDROID}}}name") for n in updated.findall(tag)}
        if TARGET + ".DYNAMIC_RECEIVER_NOT_EXPORTED_PERMISSION" not in names:
            raise ValueError("Missing renamed receiver permission in " + tag)
    if updated.get("package") != TARGET or SOURCE in data:
        raise ValueError("Incomplete package change")
    path.write_text(data, encoding="utf-8")


def rename_intents(root):
    # Older car and phone components used different prefixes for voice events.
    # Match complete string constants, never Smali class descriptors.
    prefix = rf"(?:{re.escape(SOURCE)}|{re.escape(CODE)})"
    suffix = r"(CONNECT_PLAYER|PROMOTE|SHOW_PLAYER|REQUEST_VOICE_PERMISSION|VOICE_PERMISSION_GRANTED)"
    event = re.compile(rf'"{prefix}\.{suffix}"')
    count = 0
    for path in root.glob("smali*/" + CODE.replace(".", "/") + "/**/*.smali"):
        before = path.read_text(encoding="utf-8")
        after, changes = event.subn(rf'"{TARGET}.\1"', before)
        if SOURCE in after:
            raise ValueError(f"Unhandled application ID in {path}")
        if changes:
            path.write_text(after, encoding="utf-8")
            count += changes
    print(f"Updated {count} internal intent strings for {TARGET}")


if __name__ == "__main__":
    decoded = Path(sys.argv[1])
    rename_manifest(decoded / "AndroidManifest.xml")
    rename_intents(decoded)
