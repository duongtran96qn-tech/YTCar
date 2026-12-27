#!/usr/bin/env bash
set -euo pipefail
export PATH="$ANDROID_HOME/platform-tools:$ANDROID_HOME/emulator:$ANDROID_HOME/cmdline-tools/latest/bin:$PATH"
test -c /dev/kvm
sudo chown "$(id -u)" /dev/kvm
image="system-images;android-34;google_apis;x86_64"
sdkmanager --install "emulator" "platform-tools" "$image" > "$RUNNER_TEMP/sdk.log"
export ANDROID_USER_HOME="$HOME/.android" ANDROID_AVD_HOME="$HOME/.android/avd"
mkdir -p "$ANDROID_AVD_HOME"
echo no | avdmanager create avd -f -n ytcar -k "$image" -d pixel_6 -p "$ANDROID_AVD_HOME/ytcar.avd"
test -s "$ANDROID_AVD_HOME/ytcar.avd/config.ini"
printf 'avd.ini.encoding=UTF-8\npath=%s\ntarget=android-34\n' "$ANDROID_AVD_HOME/ytcar.avd" > "$ANDROID_AVD_HOME/ytcar.ini"
emulator -list-avds
adb start-server
emulator -avd ytcar -no-window -no-audio -no-snapshot -no-boot-anim -gpu swiftshader -cores 2 -memory 3072 -no-metrics > "$RUNNER_TEMP/avd.log" 2>&1 &
pid=$!
finish() {
  if [[ "$?" != 0 ]]; then
    tail -30 "$RUNNER_TEMP/avd.log"
    timeout 10 adb logcat -b crash -d | tail -70 || true
  fi
  kill "$pid" 2>/dev/null || true
}
trap finish EXIT
for i in {1..120}; do
  kill -0 "$pid" || exit 1
  if adb shell getprop sys.boot_completed 2>/dev/null | grep -q 1; then break; fi
  sleep 2
done
adb shell getprop sys.boot_completed | grep -q 1
sleep 5
cp "$(find input -type f -print -quit)" /tmp/test.apk
"$ANDROID_HOME/build-tools/36.0.0/apksigner" verify /tmp/test.apk
python3 -u tools/phone_smoke.py /tmp/test.apk
bash tools/focus_probe.sh
