#!/usr/bin/env bash
set -euo pipefail
export PATH="$ANDROID_HOME/platform-tools:$ANDROID_HOME/emulator:$ANDROID_HOME/cmdline-tools/latest/bin:$PATH"
test -c /dev/kvm
sudo chown "$(id -u)" /dev/kvm
image="system-images;android-34;google_apis;x86_64"
sdkmanager --install "emulator" "platform-tools" "$image" > "$RUNNER_TEMP/sdk.log"
echo no | avdmanager create avd -f -n ytcar -k "$image" -d pixel_6
emulator -avd ytcar -no-window -no-audio -no-snapshot -no-boot-anim -gpu swiftshader_indirect -cores 2 -memory 3072 -no-metrics > "$RUNNER_TEMP/avd.log" 2>&1 &
pid=$!
finish() {
  if [[ "$?" != 0 ]]; then
    tail -30 "$RUNNER_TEMP/avd.log"
    timeout 10 adb logcat -b crash -d | tail -70 || true
  fi
  kill "$pid" 2>/dev/null || true
}
trap finish EXIT
timeout 210 adb wait-for-device
timeout 210 bash -c 'until adb shell getprop sys.boot_completed | grep -q 1; do sleep 2; done'
sleep 5
cp "$(find input -type f -print -quit)" /tmp/test.apk
"$ANDROID_HOME/build-tools/36.0.0/apksigner" verify /tmp/test.apk
python3 -u tools/phone_smoke.py /tmp/test.apk
