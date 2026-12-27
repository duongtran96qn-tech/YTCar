#!/usr/bin/env bash
set -euo pipefail
src="$PWD/tools/FocusProbe.java"
work=$(mktemp -d)
cd "$work"
export PATH="$ANDROID_HOME/build-tools/36.0.0:$ANDROID_HOME/platform-tools:$PATH"
android="$ANDROID_HOME/platforms/android-36/android.jar"
test -f "$android" || android="$(find "$ANDROID_HOME/platforms" -name android.jar | sort -V | tail -1)"
cat > AndroidManifest.xml <<'XML'
<manifest xmlns:android="http://schemas.android.com/apk/res/android" package="test.ytcar.focus">
<uses-sdk android:minSdkVersion="28" android:targetSdkVersion="34"/>
<application android:theme="@android:style/Theme.Material.Light.NoActionBar">
<activity android:name=".FocusProbe" android:exported="true"/>
</application></manifest>
XML
javac -source 8 -target 8 -classpath "$android" -d . "$src"
d8 --lib "$android" --min-api 28 --output . test/ytcar/focus/*.class
aapt2 link -I "$android" --manifest AndroidManifest.xml -o probe.apk
python3 - <<'PY'
import zipfile,re
with zipfile.ZipFile('/tmp/test.apk') as source,zipfile.ZipFile('probe.apk','a') as out:
 out.write('classes.dex')
 for i,name in enumerate(sorted(n for n in source.namelist() if re.fullmatch(r'classes[0-9]*\.dex',n)),2):
  out.writestr('classes%d.dex'%i,source.read(name))
PY
zipalign -f 4 probe.apk test.apk
keytool -genkeypair -alias probe -keyalg RSA -keystore debug.p12 -storepass android -keypass android -dname CN=Probe -validity 2
apksigner sign --ks debug.p12 --ks-pass pass:android test.apk
adb install test.apk
adb shell am start -W test.ytcar.focus/.FocusProbe
for n in {1..20};do
  adb logcat -d -s FocusProbe:I > probe.log
  if grep -q 'ALL PASS' probe.log; then cat probe.log; exit 0; fi
  sleep 1
done
cat probe.log
exit 1
