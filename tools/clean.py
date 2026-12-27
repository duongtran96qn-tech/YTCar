"""Trim the pinned 0.1.1 Apktool project after package migration, before assembly.

Ranges refer to original Apktool 3.0.3 output, never an intermediate edit.
Only use on the repository's disposable decoded directory. Fail on input drift.
"""
import hashlib
import re
import shutil
import sys
from pathlib import Path
from xml.etree import ElementTree as ET
from collections import Counter

root = Path(sys.argv[1])
res = root / "res"
pkg = "com/otonoj1301/ytcar/"
app = root / "smali" / pkg
prefix = "L" + pkg
android = "{http://schemas.android.com/apk/res/android}"
method = re.compile(r"^\.method ((?:\S+ )*)(\S+\(\S+)\n.*?^\.end method\n?", re.M | re.S)
original = {p.relative_to(app).with_suffix("").as_posix(): p.read_text()
            for p in app.rglob("*.smali")}
classes = original.copy()
manifest = root / "AndroidManifest.xml"
assert ET.parse(manifest).getroot().get("package") == "com.duongtran.ytcar"
assert len(classes) == 270, "Unexpected base app"
assert '->verifyCurrentActivation()V' in classes["MainActivity"]

def edit(name, digest, remove, replace=None):
    data = classes[name] if name in classes else (res/name).read_text()
    if hashlib.sha256(data.encode()).hexdigest() != digest:
        raise ValueError("Input changed, inspect before editing " + name)
    lines = data.splitlines(keepends=True)
    for pair in remove:
        a, b = (pair, pair) if isinstance(pair, int) else pair
        assert 1 <= a <= b <= len(lines)
        for i in range(a-1, b):
            lines[i] = ""
    for n, (old, new) in (replace or {}).items():
        assert lines[n-1].count(old) == 1, (name, n)
        lines[n-1] = lines[n-1].replace(old, new)
    output = "".join(lines)
    if name in classes:
        classes[name] = output
    else:
        ET.fromstring(output)
        (res/name).write_text(output)

def drop_methods(name, *names):
    removed = set()
    def sub(m):
        sig = m[2]
        for item in names:
            if sig == item or sig.split("(")[0] == item:
                removed.add(item)
                return ""
        return m[0]
    classes[name] = method.sub(sub, classes[name])
    assert removed == set(names), (name, set(names)-removed)

# H01-H09, W04-W05. Keep the two live pages and all their dynamic rows.
edit("layout/phone_home.xml", "26d60a465557f41bb9230c8ece1be0d8bc7c05e797c8fe4aea10a6403bbccfd2",
     [7, 9, (12,41), (45,58), 60, (91,104), (107,167), (194,204), (212,215)],
     {6: ("@string/phone_home", "@string/phone_screen"),
      42: (' android:visibility="gone"', '')})
# Keep the independent saved-image viewer and the full-view touch surface.
edit("layout/player.xml", "d29eaff0674998da9a4765c70d5957a6a0372e3f60f77e2726aab8f19e4e2fc9",
     [(12,14), (44,48)])
edit("MainActivity", "632657414ea6287b018a7765140c982b0e1c65fc723a5d1e71e23a33aaafe4f6", [
    # Unused fields + launchers, including the update registration and callbacks.
    16, 18, 24, (30,36), 46, (50,62), (66,78), (88,114), (631,703),
    (7605,7615),
    # Permission summary in the voice callback, tab indicator fallback.
    2452, (3184,3194),
    # showOnly and updateTabs now index two panels instead of three.
    (5774,5779), 6008, 6124, 6146, (7001,7008), (7014,7024),
    (7086,7094), (7107,7147),
    # onCreate listeners for the deleted views only.
    (7630,7641), (7695,7800), (7815,7839), (7907,8029), (8077,8080),
    # Release references, time broadcasts, obsolete permission and settings refreshes.
    (8113,8131), (8140,8147), (8321,8329), (8405,8410), (8435,8490), (8518,8529)
], {5794: ("{v0, v1, v2}","{v1, v2}"),
    5807: ("0x3","0x2")})
edit("ui/PlayerScreen", "107e52659248097386d543418a8bc7ed5ff168447702debb3fe76ce2a0d83541",
     [144,146,(1217,1284), (1665,1712), (1736,1738), (6001,6014), (6022,6075),
      (6285,6288), (7437,7449), (7894,7902),
      # Phone state reports must not mark the active tab as a background tab.
      (4507,4511)])
edit("ui/PlayerLayout","e4af8db0bbbbfb39c4186d8266384deb6fd15e2ecea668fada911e0e02f2d797",
     [43,(1171,1175),(1404,1408)])
drop_methods("ui/PlayerLayout","insideFullscreenGestureExclusion","setFullscreenGestureExclusion")
edit("mod/MediaButtonHelper", "cd69b37afa0f9f330228bcff203670f7c4ce7918b98ba5c3c26dffbe831f8457",
     [(901,934)])
# No live account flow exists in this input. The car created an unused store
# immediately before checking TermsAcceptance. Keep all access decisions unmodified.
edit("car/YTCarActivity", "7182bbef4a8429a2704322e369cd7e39896d1642a78bceaa9597ac62be7d9b26",
     [10, 12, (309,311), (346,359)])
# R03. Cue start() and finish() are empty in this build. Inline the real
# constructor and keep all speech recognition, mic routing and UI callbacks.
edit("voice/VoiceController", "cb3105019552ea260ef73a3cdcd95b170fe7ab85854debd2ddd733277859b764",
     [28, (97,122), 164, (318,321), (684,687), (1043,1046)],
     {83: (".locals 1",".locals 2")})
drop_methods("ui/PlayerLayout", "setMultiFingerGestures", "setVoiceSearchGesture")
drop_methods("ui/PlayerScreen", "dp(I)I", "receive(Ljava/lang/String;)V")
drop_methods("mod/MediaButtonHelper", "cropSquareArtwork",
             "saveSyncUrl(Landroid/content/Context;Ljava/lang/String;)V")
drop_methods("ui/ViewStateStore", "write(Ljava/lang/String;J)V")
drop_methods("ui/PlaybackWebView", "keepsPlayback")
drop_methods("ui/PlaybackPreferences", "setFirstQrImage")
from performance import optimize
optimize(root, classes, original)
from keyboard import patch_keyboard
patch_keyboard(root, classes)
# Fixed-point reachability for the changed activity and its compiler-generated
# callbacks. Treat non-private framework entry points and UI callbacks as roots.
# Follow private and synthetic methods by complete descriptor, not Java name.
owners = {"MainActivity","car/YTCarActivity","ui/PlayerScreen"}
nested = re.compile(r"^(MainActivity|ui/PlayerScreen|car/YTCarActivity)\$")
ref = re.compile(prefix + r"([\w$/-]+);")
call = re.compile(prefix + r"([\w$/-]+);->([\w$<>-]+\([^)]*\)[\w$/;\[]+)")
def prune():
    blocks = {}
    pending = []
    for name in classes:
        if name in owners:
            body = classes[name]
            for m in method.finditer(body):
                key = (name, m[2])
                if "private" in m[1] or "synthetic" in m[1]:
                    blocks[key] = m[0]
                else:
                    pending.append(m[0])
            pending.append(method.sub("", body))
        elif nested.match(name):
            blocks[name] = classes[name]
        else:
            pending.append(classes[name])
    while pending:
        chunk = pending.pop()
        for key in ref.findall(chunk) + call.findall(chunk):
            if key in blocks:
                pending.append(blocks.pop(key))
    for name in list(classes):
        if name in blocks:
            del classes[name]
        elif name in owners:
            classes[name] = method.sub(lambda m: "" if (name, m[2]) in blocks else m[0], classes[name])

for name in list(classes):
    if re.match(r"^(?:account/|AccountActivity(?:\$|$)|ui/(?:PhoneGreeting|ControlFade|DonationQr|DonationImageStore)(?:\$|$)|mod/MediaButtonHelper\$2(?:\$|$)|voice/VoiceCue|waze/)", name):
        del classes[name]
prune()
for name in classes:
    if original[name] != classes[name]:
        classes[name] = re.sub(r"\n{4,}", "\n\n\n", classes[name])
for name in original:
    path = app / (name + ".smali")
    if name not in classes:
        path.unlink()
    elif original[name] != classes[name]:
        path.write_text(classes[name])

# Only the removed donation dialog used ZXing. No other classes may link it.
zx = root / "smali/com/google/zxing"
for rel in ("com/wazemod","com/google/android/play","com/google/android/gms/tasks"):
    shutil.rmtree(root/"smali"/rel)
(app/"waze").rmdir()
for fn in ("app-update.properties","core-common.properties","play-services-tasks.properties"):
    (root/"unknown"/fn).unlink()
external = []
for p in root.glob("smali*/**/*.smali"):
    if zx not in p.parents and app not in p.parents:
        external.append(p.read_text())
other = "\n".join(external)
allcode = other + "\n" + "\n".join(classes.values())
assert not re.search(r"(?i)com/wazemod/|ytcar/waze/|com/google/android/(play/|gms/tasks/)|app-update",allcode)
assert "Lcom/google/zxing/" not in allcode and "com.google.zxing." not in allcode
n_zx = len(list(zx.rglob("*.smali")))
shutil.rmtree(zx)
print("Removed", len(original)-len(classes), "app classes and", n_zx, "QR library classes")

# Restrict manifest changes to removed UI and now-unused permissions.
s = manifest.read_text()
for permission in ("READ_PHONE_STATE", "READ_EXTERNAL_STORAGE", "WRITE_EXTERNAL_STORAGE"):
    token = "android.permission." + permission
    assert token not in allcode
    s, count = re.subn(r'(?m)^ +<uses-permission [^\n]*"' + re.escape(token) + r'"[^\n]*\n', "", s)
    assert count == 1
s, n = re.subn(r'(?m)^ +<activity [^\n]*"com\.otonoj1301\.ytcar\.AccountActivity"[^\n]*\n', "", s)
assert n == 1
s, n = re.subn(r'(?m)^ +<intent>\s*<action android:name="com\.wazemod\.api\.action\.REQUEST_ACCESS"/>\s*</intent>\n', "", s)
assert n == 1
s, n = re.subn(r'(?m)^ +<intent>\s*<action android:name="com\.wazemod\.api\.action\.BIND"/>\s*</intent>\n', "", s)
assert n == 1
s,n = re.subn(r'(?m)^ +<activity [^\n]*"com\.google\.android\.play\.core\.common\.PlayCoreDialogWrapperActivity"[^\n]*\n',"",s)
assert n==1
ET.fromstring(s)
manifest.write_text(s)
strings=res/"values/strings.xml"
strings.write_text(strings.read_text().replace("Google, Waze, VTV","Google, VTV"))
yml = root/"apktool.yml"
version = yml.read_text()
assert "versionCode: 1\n" in version and "versionName: 0.1.1\n" in version
yml.write_text(version.replace("versionCode: 1\n","versionCode: 10\n").replace("versionName: 0.1.1\n","versionName: 0.1.10\n"))

# Verify classes, method calls and field reads against the pre-edit symbol table.
def symbols(src):
    result = set()
    for cls, data in src.items():
        result.update((cls, m[2]) for m in method.finditer(data))
        result.update((cls, field) for field in re.findall(r"^\.field [^\n]*? (\S+:\S+)",data,re.M))
    return result
def check_symbols():
    text = other + "\n" + "\n".join(classes.values())
    deleted = original.keys() - classes.keys()
    missing = set(ref.findall(text)) & deleted
    assert not missing, sorted(missing)
    used = set(call.findall(text))
    used.update(re.findall(prefix + r"([\w$/-]+);->([\w$-]+:[\w$/;\[]+)", text))
    bad = (symbols(original)-symbols(classes)) & used
    assert not bad, sorted(bad)
    for cls in owners:
        before = {m[2]:m[0] for m in method.finditer(original[cls])}
        after = {m[2]:m[0] for m in method.finditer(classes[cls])}
        for sig in ("showTermsIfNeeded()V","redirectForAccessIfNeeded()Z","verifyCurrentActivation()V",
                    "requestInitialPermissions()V","startCarUi()V","toggleFullView()V","showFirstQrImage()Z"):
            if sig in before:
                assert before[sig] == after[sig]
    for name in ("core/TermsAcceptance", "media/PlaybackService", "ui/GesturePreferences",
                 "core/VoiceCommandParser"):
        assert original[name] == classes[name]
check_symbols()

# Keep stable numeric IDs. Remove an app resource only when no remaining
# reference exists by ID, R field, literal name or XML reference. Repeat for
# leaf assets of removed layouts/styles. Do not include AndroidX resources.
public = res/"values/public.xml"
def resources():
    return {(t.get("type"),t.get("name")):t.get("id") for t in ET.parse(public).getroot()}
initial = resources()
r_field = re.compile(r"^\.field public static (?:final )?(\S+):I = (0x[0-9a-f]+)\n",re.M)
owned = {v for name,data in classes.items() if name.startswith("R$")
         for key,v in r_field.findall(data)}
extras = {("drawable","author_donate_qr"),("id","author_qr_thumb"),("style","Theme.PlayCore.Transparent")}
eligible = {(t,n) for (t,n),v in initial.items() if (v in owned or (t,n) in extras)
            and t in {"id","drawable","color","layout","string","style"}
            and ("." not in n or n in ("Theme.YTCar.Donate","Theme.PlayCore.Transparent"))}
# Resource constants declared in generated R classes are not consumers.
non_r = "\n".join(p.read_text() for p in root.glob("smali*/**/*.smali")
                  if not re.fullmatch(r"R(\$.*)?",p.stem))
numbers = set(re.findall(r"\b0x7f[0-9a-f]{6}\b", non_r))
literals = set(re.findall(r'"([^"\n]{1,160})"',non_r))
# AndroidX service name and the saved playback preference are not resource lookups.
assert non_r.count('"account"') == 1 and non_r.count('"full_view"') == 2
literals -= {"account", "full_view"}
fields = set(re.findall(r"/R\$(\w+);->(\w+):",non_r))
ref_pattern = re.compile(r"@(?:\+)?(?:[\w.]+:)?(\w+)/([\w.]+)")
def xml_refs():
    source = [manifest.read_text()]
    source.extend(p.read_text() for p in res.rglob("*.xml") if p!=public)
    source.extend(p.read_text() for p in (root/"assets").glob("*.js"))
    return set(ref_pattern.findall("\n".join(source)))
def remove_entries(path, unwanted):
    text = path.read_text()
    def sub(match):
        tag, attrs = match[1], dict(re.findall(r'(\w+)="([^"]+)"',match[2]))
        return "" if (attrs.get("type",tag),attrs.get("name")) in unwanted else match[0]
    changed = re.sub(r'^    <(public|style|id|string|color|item|drawable)\b([^>\n]*?)(?:\s*/>|>.*?</\1>)\n',sub,text,flags=re.M|re.S)
    if changed != text:
        ET.fromstring(changed)
        path.write_text(changed)
removed = set()
while True:
    links = xml_refs()
    dead = {(t,n) for t,n in eligible-removed if initial[t,n] not in numbers and n not in literals
            and (t,n.replace(".","_")) not in fields and (t,n) not in links}
    if not dead:
        break
    removed |= dead
    for p in res.glob("values*/*.xml"):
        remove_entries(p,dead)
    for p in res.glob("*/*"):
        key = (p.parent.name.split("-")[0],p.name.split(".")[0])
        if key in dead:
            p.unlink()
    assert resources() == {k:v for k,v in initial.items() if k not in removed}

removed_ids = {initial[k] for k in removed}
for name,data in list(classes.items()):
    if name.startswith("R$"):
        out = r_field.sub(lambda m:"" if m[2] in removed_ids else m[0], data)
        if out != data:
            classes[name] = re.sub(r"\n{4,}", "\n\n\n", out)
            (app/(name+".smali")).write_text(classes[name])
check_symbols()
assert not (xml_refs() & removed)
print("Resource removal", len(removed), dict(Counter(t for t,n in removed)))
for t in sorted(set(t for t,n in removed)):
    print(t, " ".join(sorted(n for k,n in removed if t==k)))
assert {("layout",n) for n in ("account","dialog_donation","car_bookmark_item",
                                "dialog_donation_title","phone_monitor_preview")} <= removed
required = set("""phone_screen_tab phone_settings_tab phone_service_youtube phone_launch_player
phone_service_vtvgo phone_service_tv360 phone_bookmark_list phone_bookmark_add
gesture_settings_open media_button_settings_open car_mic_settings_open car_mic_settings_value
nextdns_settings_open video_quality phone_player_container
back microphone bookmarks bookmark_list full_view_touch full_view_playback
first_qr_image_panel voice_waveform voice_halo voice_action terms_agreement terms_accept""".split())
hidden = set("""phone_home_tab phone_home_panel phone_logout phone_version author_qr_thumb
phone_app_settings phone_check_update phone_update_status phone_donate_coffee
phone_tiktok_channel phone_messenger_support phone_notifications_shortcut
first_qr_image_choose bookmark_qr_panel full_view waze_connect waze_size waze_display_type""".split())
ids = {n.get(android+"id","").split("/")[-1] for p in res.glob("layout*/*.xml")
       for n in ET.parse(p).iter()}
assert required <= ids and not hidden & ids, (required-ids,hidden&ids)
assert not hidden & {n for t,n in resources() if t=="id"}
# EditText IDs assigned by showEditBookmark via setId rather than inflated XML.
ids |= {"phone_bookmark_edit_title", "phone_bookmark_edit_address"}
for name in ("MainActivity","ui/PlayerScreen"):
    used = {v for k,s in classes.items() if k==name or k.startswith(name+"$")
            for v in re.findall(prefix + r"R\$id;->(\w+):I",s)}
    assert not used-ids,(name, used-ids)
for name in ("->requestVoicePermission(",
             "->setSwipeGesture(","->syncFullViewPlayback(",
             "MediaButtonHelper;->bindCarMicSetting(","->showTermsIfNeeded()V"):
    assert name in allcode,name
print("Manifest, live controls, access checks, symbol and resource references verified")

assert "play/core" not in allcode and "->checkForUpdate(" not in allcode
# Exclude archived signatures and binary manifest belonging to the input APK.
shutil.rmtree(root/"original",ignore_errors=True)
for p in root.rglob("*"):
    if p.is_file() and p.suffix in (".xml",".js",".properties",".smali"):
        assert not re.search(rb"waze|playcore|bigpin_|app-update",p.read_bytes(),re.I), p
