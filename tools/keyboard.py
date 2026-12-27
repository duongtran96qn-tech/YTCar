"""AA test: retain CarEditable for the host, leave search UI to the page."""
from pathlib import Path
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
    s=s[:start]+Path(__file__).with_name("search.js").read_text()+s[end:]
    s=once(s,"""      var e = document.activeElement;
      if (!e || e.type === 'password') return;""","""      cancelAck();
      if (ytEditing) webField = currentYTField(webField);
      var e = webField;
      if (!editable(e) || background || !hostVisible) { dismissInput(); return; }
      var active = document.activeElement;
      if (active && e.getRootNode && e.getRootNode().activeElement === e) active = e;
      if (active && active !== e && active !== document.body && active !== document.documentElement) {
        if (!ytEditing || /^(INPUT|TEXTAREA)$/.test(active.tagName) || active.isContentEditable) { dismissInput(); return; }
        e.focus({preventScroll:true});
      }""")
    s=once(s,"""        e.dispatchEvent(new KeyboardEvent('keydown', {key: 'Enter', code: 'Enter', keyCode: 13, bubbles: true}));""","""        resetSearch(false);
        var proceed = e.dispatchEvent(new KeyboardEvent('keydown', {key: 'Enter', code: 'Enter', keyCode: 13, bubbles: true, cancelable: true}));""")
    s=once(s,"if (e.form && e.form.requestSubmit)","if (proceed && e.isConnected && e.form && e.form.requestSubmit)")
    # Expose car mode before the bridge runs. v4 is scratch here.
    client="ui/PlayerScreen$BrowserClient"
    marker=r'    const-string v4, "\nwindow.__YTCarQuality = "'
    c[client]=once(c[client],marker,r"""    const-string v4, "\nwindow.__YTCarCarMode = "
    invoke-virtual {v3, v4}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;
    iget-object v4, p0, Lcom/otonoj1301/ytcar/ui/PlayerScreen$BrowserClient;->this$0:Lcom/otonoj1301/ytcar/ui/PlayerScreen;
    invoke-static {v4}, Lcom/otonoj1301/ytcar/ui/PlayerScreen;->-$$Nest$fgethost(Lcom/otonoj1301/ytcar/ui/PlayerScreen;)Lcom/otonoj1301/ytcar/ui/UiHost;
    move-result-object v4
    invoke-interface {v4}, Lcom/otonoj1301/ytcar/ui/UiHost;->isCar()Z
    move-result v4
    invoke-virtual {v3, v4}, Ljava/lang/StringBuilder;->append(Z)Ljava/lang/StringBuilder;
    const-string v4, ";"
    invoke-virtual {v3, v4}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;
"""+marker)
    # Android Auto Back closes the editor and clears the web selection too.
    marker="""    if-nez v0, :cond_3

    invoke-direct {p0}, Lcom/otonoj1301/ytcar/ui/PlayerScreen;->closePageInput()V

    return v1"""
    c["ui/PlayerScreen"]=once(c["ui/PlayerScreen"],marker,marker.replace("    invoke-direct", """    const-string v0, "window.YTCarPlayer && window.YTCarPlayer.cancelSearch()"
    invoke-direct {p0, v0}, Lcom/otonoj1301/ytcar/ui/PlayerScreen;->javascript(Ljava/lang/String;)V
    invoke-direct"""))
    s=once(s,"    setBackground: setBackground,", """    keyboardState: keyboardState,
    cancelSearch: function () { resetSearch(true); },
    setBackground: setBackground,""")
    s=once(s,"    background = !!enabled;", "    if (enabled) dismissInput();\n    background = !!enabled;")
    s=once(s,"    hostVisible = !!enabled;", "    if (!enabled) dismissInput();\n    hostVisible = !!enabled;")
    path.write_text(s)

    # Only the validated car web-input path can schedule this operation.
    key="ui/PlayerScreen"
    call="    invoke-interface {v1, v0}, Lcom/otonoj1301/ytcar/ui/UiHost;->startInput(Landroid/widget/EditText;)V"
    grab="    iget-object v0, v0, Lcom/otonoj1301/ytcar/ui/PlayerScreen;->webInput:Landroid/widget/EditText;"
    c[key]=once(c[key],grab,"    iget-object v3, v0, Lcom/otonoj1301/ytcar/ui/PlayerScreen;->web:Lcom/otonoj1301/ytcar/ui/PlaybackWebView;\n"+grab)
    c[key]=once(c[key],call,"""    const-string v2, "checkSearchFocus"
    invoke-virtual {v5, v2}, Lorg/json/JSONObject;->optBoolean(Ljava/lang/String;)Z
    move-result v2
    if-eqz v2, :ordinary_editor
    instance-of v2, v1, Lcom/otonoj1301/ytcar/car/YTCarActivity;
    if-eqz v2, :ordinary_editor
    const-string v2, "window.YTCarPlayer && window.YTCarPlayer.keyboardState('K7')"
    const/4 v4, 0x0
    invoke-virtual {v3, v2, v4}, Landroid/webkit/WebView;->evaluateJavascript(Ljava/lang/String;Landroid/webkit/ValueCallback;)V
    check-cast v1, Lcom/otonoj1301/ytcar/car/YTCarActivity;
    invoke-virtual {v1, v0, v3}, Lcom/otonoj1301/ytcar/car/YTCarActivity;->startSearchInput(Landroid/widget/EditText;Landroid/webkit/WebView;)V
    return-void
    :ordinary_editor
"""+call)
    mark=".method private closePageInput()V\n    .locals 2"
    c[key]=once(c[key],mark,mark+"""
    iget-object v0, p0, Lcom/otonoj1301/ytcar/ui/PlayerScreen;->webInput:Landroid/widget/EditText;
    instance-of v1, v0, Lcom/otonoj1301/ytcar/car/CarTextInput;
    if-eqz v1, :hide_editor
    check-cast v0, Lcom/otonoj1301/ytcar/car/CarTextInput;
    invoke-virtual {v0}, Lcom/otonoj1301/ytcar/car/CarTextInput;->cancelPendingInput()V
    :hide_editor
""")
    c["car/YTCarActivity"]+="""
.method public startSearchInput(Landroid/widget/EditText;Landroid/webkit/WebView;)V
    .locals 1
    invoke-virtual {p0}, Lcom/otonoj1301/ytcar/car/YTCarActivity;->a()Lcom/google/android/gms/car/input/InputManager;
    move-result-object v0
    check-cast p1, Lcom/otonoj1301/ytcar/car/CarTextInput;
    invoke-virtual {p1, v0}, Lcom/otonoj1301/ytcar/car/CarTextInput;->queueSearchInput(Lcom/google/android/gms/car/input/InputManager;)V
    iput-object p2, p1, Lcom/otonoj1301/ytcar/car/CarTextInput;->statusWeb:Landroid/webkit/WebView;
    return-void
.end method
"""
    key="car/CarTextInput"
    c[key]=once(c[key],"# direct methods",""".implements Ljava/lang/Runnable;
.field private pendingManager:Lcom/google/android/gms/car/input/InputManager;
.field private verifyAgain:Z\n.field public statusWeb:Landroid/webkit/WebView;

# direct methods""")
    # Wait for WebView to finish the tap and for the previously GONE editor
    # to be laid out. A single follow-up checks AA ownership, not just focus.
    c[key]+="""
.method public cancelPendingInput()V
    .locals 1
    const/4 v0, 0x0
    iput-object v0, p0, Lcom/otonoj1301/ytcar/car/CarTextInput;->statusWeb:Landroid/webkit/WebView;
    iput-object v0, p0, Lcom/otonoj1301/ytcar/car/CarTextInput;->pendingManager:Lcom/google/android/gms/car/input/InputManager;
    invoke-virtual {p0, p0}, Landroid/view/View;->removeCallbacks(Ljava/lang/Runnable;)Z
    return-void
.end method

.method public queueSearchInput(Lcom/google/android/gms/car/input/InputManager;)V
    .locals 2
    invoke-virtual {p0}, Lcom/otonoj1301/ytcar/car/CarTextInput;->cancelPendingInput()V
    iput-object p1, p0, Lcom/otonoj1301/ytcar/car/CarTextInput;->pendingManager:Lcom/google/android/gms/car/input/InputManager;
    const/4 v0, 0x0
    iput-boolean v0, p0, Lcom/otonoj1301/ytcar/car/CarTextInput;->verifyAgain:Z
    const-wide/16 v0, 0x40
    invoke-virtual {p0, p0, v0, v1}, Landroid/view/View;->postDelayed(Ljava/lang/Runnable;J)Z
    return-void
.end method

.method private showStage(Ljava/lang/String;)V
    .locals 2
    iget-object v0, p0, Lcom/otonoj1301/ytcar/car/CarTextInput;->statusWeb:Landroid/webkit/WebView;
    if-eqz v0, :done
    invoke-virtual {v0}, Landroid/view/View;->isAttachedToWindow()Z
    move-result v1
    if-eqz v1, :done
    const/4 v1, 0x0
    invoke-virtual {v0, p1, v1}, Landroid/webkit/WebView;->evaluateJavascript(Ljava/lang/String;Landroid/webkit/ValueCallback;)V
    :done
    return-void
.end method

.method public run()V
    .locals 4
    iget-object v0, p0, Lcom/otonoj1301/ytcar/car/CarTextInput;->pendingManager:Lcom/google/android/gms/car/input/InputManager;
    if-eqz v0, :done
    invoke-virtual {p0}, Landroid/view/View;->isShown()Z
    move-result v1
    if-eqz v1, :done
    invoke-virtual {p0}, Landroid/view/View;->isAttachedToWindow()Z
    move-result v1
    if-eqz v1, :done
    :try_start
    invoke-interface {v0}, Lcom/google/android/gms/car/input/InputManager;->isValid()Z
    move-result v1
    if-nez v1, :valid_manager
    const-string v1, "window.YTCarPlayer && window.YTCarPlayer.keyboardState('K8')"
    invoke-direct {p0, v1}, Lcom/otonoj1301/ytcar/car/CarTextInput;->showStage(Ljava/lang/String;)V
    goto :retry
    :valid_manager
    invoke-virtual {p0}, Landroid/view/View;->isFocused()Z
    move-result v1
    if-eqz v1, :focus
    invoke-interface {v0}, Lcom/google/android/gms/car/input/InputManager;->isInputActive()Z
    move-result v1
    if-eqz v1, :focus
    invoke-interface {v0, p0}, Lcom/google/android/gms/car/input/InputManager;->isCurrentCarEditable(Lcom/google/android/gms/car/input/CarEditable;)Z
    move-result v1
    if-eqz v1, :focus
    const-string v1, "window.YTCarPlayer && window.YTCarPlayer.keyboardState('K4')"
    invoke-direct {p0, v1}, Lcom/otonoj1301/ytcar/car/CarTextInput;->showStage(Ljava/lang/String;)V
    goto :done
    :focus
    const-string v1, "window.YTCarPlayer && window.YTCarPlayer.keyboardState('K3')"
    invoke-direct {p0, v1}, Lcom/otonoj1301/ytcar/car/CarTextInput;->showStage(Ljava/lang/String;)V
    invoke-virtual {p0}, Landroid/view/View;->requestFocus()Z
    move-result v1
    if-eqz v1, :retry
    invoke-virtual {p0}, Landroid/view/View;->isFocused()Z
    move-result v1
    if-eqz v1, :retry
    invoke-interface {v0, p0}, Lcom/google/android/gms/car/input/InputManager;->startInput(Lcom/google/android/gms/car/input/CarEditable;)V
    const-string v1, "window.YTCarPlayer && window.YTCarPlayer.keyboardState('K5')"
    invoke-direct {p0, v1}, Lcom/otonoj1301/ytcar/car/CarTextInput;->showStage(Ljava/lang/String;)V
    :try_end
    .catch Ljava/lang/IllegalStateException; {:try_start .. :try_end} :transient
    goto :retry
    :transient
    move-exception v1
    const-string v1, "window.YTCarPlayer && window.YTCarPlayer.keyboardState('K6')"
    invoke-direct {p0, v1}, Lcom/otonoj1301/ytcar/car/CarTextInput;->showStage(Ljava/lang/String;)V
    :retry
    iget-boolean v1, p0, Lcom/otonoj1301/ytcar/car/CarTextInput;->verifyAgain:Z
    if-nez v1, :done
    iget-object v1, p0, Lcom/otonoj1301/ytcar/car/CarTextInput;->pendingManager:Lcom/google/android/gms/car/input/InputManager;
    if-ne v1, v0, :done
    const/4 v1, 0x1
    iput-boolean v1, p0, Lcom/otonoj1301/ytcar/car/CarTextInput;->verifyAgain:Z
    const-wide/16 v2, 0xdc
    invoke-virtual {p0, p0, v2, v3}, Landroid/view/View;->postDelayed(Ljava/lang/Runnable;J)Z
    return-void
    :done
    invoke-virtual {p0}, Lcom/otonoj1301/ytcar/car/CarTextInput;->cancelPendingInput()V
    return-void
.end method
"""
    # Once typing starts, a retry would only interrupt composition.
    key="ui/PlayerScreen"
    mark=".method private setPageInput(Ljava/lang/String;Z)V\n    .locals 2"
    c[key]=once(c[key],mark,mark+"""
    iget-object v0, p0, Lcom/otonoj1301/ytcar/ui/PlayerScreen;->webInput:Landroid/widget/EditText;
    instance-of v1, v0, Lcom/otonoj1301/ytcar/car/CarTextInput;
    if-eqz v1, :write_text
    check-cast v0, Lcom/otonoj1301/ytcar/car/CarTextInput;
    invoke-virtual {v0}, Lcom/otonoj1301/ytcar/car/CarTextInput;->cancelPendingInput()V
    :write_text
""")
