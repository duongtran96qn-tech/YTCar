"""AA test: retain CarEditable for the host, leave search UI to the page."""
from xml.etree import ElementTree as ET
from performance import once

def patch_keyboard(root,c):
    path=root/"res/layout/player.xml"
    tree=ET.parse(path)
    android="{http://schemas.android.com/apk/res/android}"
    def view(name):
        return tree.find(".//*[@"+android+"id='@id/"+name+"']")
    # A nonzero, transparent overlay can take focus without resizing the web
    # viewport. Keep GONE as the existing Back handler's session marker.
    row=view("web_input_row")
    view("content").remove(row)
    view("browser_container").insert(0,row)
    for key,value in dict(layout_width="1dp",layout_height="1dp",alpha="0",
                          importantForAccessibility="noHideDescendants").items():
        row.set(android+key,value)
    for key in ["close_input","submit_input"]:
        view(key).set(android+"visibility","gone")
    tree.write(path,encoding="utf-8",xml_declaration=True)

    # Reuse the validated input channel: same page, selected tab, visible,
    # active car session and no bookmark overlay. Never close another editor.
    key="ui/PlayerScreen"
    mark="    iput-boolean v9, v0, Lcom/otonoj1301/ytcar/ui/PlayerScreen;->changingInput:Z"
    c[key]=once(c[key],mark,"""    const-string v1, "dismissInput"
    invoke-virtual {v5, v1}, Lorg/json/JSONObject;->optBoolean(Ljava/lang/String;)Z
    move-result v1
    if-eqz v1, :open_web_editor
    iget-object v1, v0, Lcom/otonoj1301/ytcar/ui/PlayerScreen;->root:Landroid/view/View;
    sget v2, Lcom/otonoj1301/ytcar/R$id;->web_input_row:I
    invoke-virtual {v1, v2}, Landroid/view/View;->findViewById(I)Landroid/view/View;
    move-result-object v1
    invoke-virtual {v1}, Landroid/view/View;->getVisibility()I
    move-result v1
    if-nez v1, :cond_13
    invoke-direct {v0}, Lcom/otonoj1301/ytcar/ui/PlayerScreen;->closePageInput()V
    return-void
    :open_web_editor
"""+mark)
    # An active AA editor already owns the keyboard. Allow explicit taps to
    # reopen after a keyboard-only dismissal. Leave bookmark editors alone.
    key="car/YTCarActivity"
    mark=".method public startInput(Landroid/widget/EditText;)V\n    .locals 0"
    c[key]=once(c[key],mark,mark[:-1]+"""1
    invoke-virtual {p1}, Landroid/widget/EditText;->isFocused()Z
    move-result v0
    if-eqz v0, :begin_input
    invoke-virtual {p0}, Lcom/otonoj1301/ytcar/car/YTCarActivity;->a()Lcom/google/android/gms/car/input/InputManager;
    move-result-object v0
    invoke-interface {v0}, Lcom/google/android/gms/car/input/InputManager;->isInputActive()Z
    move-result v0
    if-eqz v0, :begin_input
    return-void
    :begin_input
""")
    path=root/"assets/player-bridge.js"
    s=path.read_text()
    start=s.index("  document.addEventListener('focusin'")
    end=s.index("  new MutationObserver(scheduleScan)",start)
    s=s[:start]+"""  var webField = null, openedAt = 0;
  function editable(e) {
    if (!e || e.disabled || e.readOnly || e.type === 'password' || e.isConnected === false) return false;
    return e.isContentEditable || e.tagName === 'TEXTAREA' ||
      (e.tagName === 'INPUT' && ['text','search','email','url','tel','number'].includes(e.type));
  }
  function dismissInput() {
    if (!webField) return;
    webField = null;
    emit({kind:'input', dismissInput:true});
  }
  function openInput(e) {
    if (!editable(e) || background || !hostVisible) return;
    var now = Date.now();
    if (webField === e && now - openedAt < 350) return;
    webField = e;
    openedAt = now;
    emit({kind:'input', text:e.isContentEditable ? e.textContent : e.value});
  }
  document.addEventListener('focusin', function (event) {
    openInput(event.target);
  }, true);
  document.addEventListener('click', function (event) {
    if (event.isTrusted && event.target === document.activeElement) openInput(event.target);
  }, true);
  document.addEventListener('pointerdown', function (event) {
    if (webField && !webField.contains(event.target) && !editable(event.target)) dismissInput();
  }, true);
  window.addEventListener('pagehide', dismissInput);
"""+s[end:]
    s=once(s,"""      var e = document.activeElement;
      if (!e || e.type === 'password') return;""","""      var e = webField;
      if (!editable(e) || background || !hostVisible) { dismissInput(); return; }
      var active = document.activeElement;
      if (active && active !== e && active !== document.body && active !== document.documentElement) { dismissInput(); return; }""")
    s=once(s,"""        e.dispatchEvent(new KeyboardEvent('keydown', {key: 'Enter', code: 'Enter', keyCode: 13, bubbles: true}));""","""        webField = null;
        var proceed = e.dispatchEvent(new KeyboardEvent('keydown', {key: 'Enter', code: 'Enter', keyCode: 13, bubbles: true, cancelable: true}));""")
    s=once(s,"if (e.form && e.form.requestSubmit)","if (proceed && e.isConnected && e.form && e.form.requestSubmit)")
    path.write_text(s)
