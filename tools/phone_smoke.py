"""Offline navigation regression test for the isolated, disposable CI phone."""
import re
import subprocess
import sys
import time
import xml.etree.ElementTree as ET

pkg = "com.duongtran.ytcar"
main = pkg + "/com.otonoj1301.ytcar.MainActivity"

def adb(*args):
    return subprocess.check_output(["adb",*args], timeout=45, text=True).strip()

def shell(*args):
    return adb("shell",*args)

def ui():
    for _ in range(3):
        try:
            shell("uiautomator","dump","/sdcard/window.xml")
            return list(ET.fromstring(adb("exec-out","cat","/sdcard/window.xml")).iter("node"))
        except (subprocess.CalledProcessError, ET.ParseError):
            time.sleep(1)
    raise RuntimeError("Could not read Android UI")

def find(name, scroll=False):
    for attempt in range(4):
        nodes = ui()
        for e in nodes:
            if e.get("resource-id")==pkg+":id/"+name or name==e.get("text"):
                print("Found", name, flush=True)
                return e
        if scroll and attempt < 3:
            shell("input","swipe","480","1730","480","625","380")
        time.sleep(.7)
    print("Visible ids", [e.get("resource-id") for e in nodes if e.get("resource-id")])
    raise AssertionError("View not found " + name)

def tap(name, scroll=False):
    node = find(name,scroll)
    assert node.get("enabled")=="true"
    x1,y1,x2,y2=map(int,re.findall(r"\d+",node.get("bounds")))
    shell("input","tap",str((x1+x2)//2),str((y1+y2)//2))
    time.sleep(.75)

def back():
    shell("input","keyevent","KEYCODE_BACK")
    time.sleep(.75)

assert shell("getprop","ro.kernel.qemu")=="1", "Emulator only"
shell("cmd","connectivity","airplane-mode","enable")
shell("svc","wifi","disable")
shell("wm","size","1080x2400")
shell("wm","density","300")
for setting in ["window_animation_scale","transition_animation_scale","animator_duration_scale"]:
    shell("settings","put","global",setting,"0")
shell("input","keyevent","KEYCODE_WAKEUP")
shell("wm","dismiss-keyguard")
assert "Success" in adb("install","-g",sys.argv[1])
adb("logcat","-c")
print(shell("am","start","-W","-n",main))
time.sleep(2)
assert find("terms_accept").get("enabled")=="false"
tap("terms_agreement")
tap("terms_accept")
find("phone_service_youtube")
tap("phone_settings_tab")
tap("gesture_settings_open")
tap("gesture_settings_back")
tap("media_button_settings_open")
tap("media_button_settings_back")
find("car_mic_settings_open")
tap("nextdns_settings_open",True)
find("Custom DNS")
back()
find("video_quality",True)
tap("phone_screen_tab")
tap("phone_launch_player",True)
find("microphone")
tap("bookmarks")
tap("close_bookmarks")
find("back")
shell("input","keyevent","KEYCODE_HOME")
time.sleep(1)
print(shell("am","start","-W","-n",main))
find("bookmarks")
assert shell("pidof",pkg)
assert "Process: "+pkg+"," not in adb("logcat","-b","crash","-d")
print("PASS: first run, settings, gestures, media buttons, DNS, quality, player, bookmarks, resume")
