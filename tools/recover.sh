#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
apk='YTCar-Custom-DNS (1).apk'
out=out
mkdir -p "$out/tools"
download() {
    local path=$1 url=$2 sha=$3
    if ! echo "$sha  $path" | sha256sum --check --status 2>/dev/null; then
        curl --fail --location --retry 3 --output "$path" "$url"
        echo "$sha  $path" | sha256sum --check
    fi
}
apktool() {
    download "$out/tools/apktool.jar" \
        https://github.com/iBotPeaches/Apktool/releases/download/v3.0.3/apktool_3.0.3.jar \
        dbf930b076c6b9be08d57c449cacefc3bdd6b71ebd59b3066fc0e1f5b14f9423
    java -Xmx4g -jar "$out/tools/apktool.jar" "$@"
}
case "${1:-}" in
    decode)
        sha256sum "$apk"
        apktool d "$apk" -o "$out/decoded"
        python3 tools/rename_package.py "$out/decoded"
        python3 tools/clean.py "$out/decoded"
        python3 - <<'PY'
from pathlib import Path
import xml.etree.ElementTree as ET
import zipfile, collections
root = Path("out/decoded")
manifest = ET.parse(root / "AndroidManifest.xml")
pkg = manifest.getroot().get("package")
print("Package:", pkg)
for node in manifest.findall("application/activity") + manifest.findall("application/activity-alias"):
    print("Activity:", node.get("{http://schemas.android.com/apk/res/android}name"))
files = list(root.glob("smali*/**/*.smali"))
print("Smali classes:",len(files))
print("App classes:", len(list(root.glob("smali*/com/otonoj1301/ytcar/**/*.smali"))))
with zipfile.ZipFile("YTCar-Custom-DNS (1).apk") as z:
    names=z.namelist()
print("DEX:",[f for f in names if f.endswith(".dex")])
print("Native libraries:",sorted({Path(f).name for f in names if f.startswith("lib/")}))
print("Assets:",collections.Counter(f.split("/")[1] for f in names if f.startswith("assets/")).most_common(40))
PY
        ;;
    build)
        apktool b "${2:-$out/decoded}" -o "$out/YTCar-unsigned.apk"
        unzip -tq "$out/YTCar-unsigned.apk"
        ;;
    java)
        download "$out/tools/jadx.zip" \
            https://github.com/skylot/jadx/releases/download/v1.5.7/jadx-1.5.7.zip \
            1755e4242ade71a077438723689f404079592ec7764a3a0572f98fef94ebcbf3
        unzip -qo "$out/tools/jadx.zip" -d "$out/tools/jadx"
        status=0
        bash "$out/tools/jadx/bin/jadx" -j 3 --no-res -d "$out/reference" "${2:-$apk}" > "$out/jadx.log" 2>&1 || status=$?
        tail -10 "$out/jadx.log"
        count=$(find "$out/reference/sources" -name '*.java' | wc -l)
        echo "$count Java files (JADX exit code $status)"
        test "$count" -gt 0
        if ((status != 0)); then
            echo "::warning::JADX reported errors. Some Java methods may be incomplete."
        fi
        ;;
    *) echo "Usage: bash tools/recover.sh {decode|build [directory]|java [apk]}" >&2; exit 2 ;;
esac
