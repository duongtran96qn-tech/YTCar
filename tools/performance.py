"""Small, fail-closed edits to the verified disassembly and its web player."""
from pathlib import Path

def once(text, old, new):
    if text.count(old)!=1:
        raise ValueError("Expected one match for " + old[:80])
    return text.replace(old,new)

def optimize(root,c,src):
    # Delay expensive WebView setup until the user opens the player. Resume
    # and external intents still go through openLiveScreen on both paths.
    main = c["MainActivity"]
    init = "".join(src["MainActivity"].splitlines(True)[5970:6007])
    main = once(main,init,"")
    main += """
.method private ensurePlayer()V
    .locals 4
""" + init + """
    return-void
.end method
"""
    start = ".method private openLiveScreen()V"
    i = main.index("    invoke-direct {p0}",main.index(start))
    main = main[:i]+"    invoke-direct {p0}, Lcom/otonoj1301/ytcar/MainActivity;->ensurePlayer()V\n"+main[i:]
    c["MainActivity"]=main

    # Promote the selected tab to the end of the existing LinkedHashMap.
    # All earlier tabs have already left full view, been paused and hidden.
    name="ui/PlayerScreen"
    s=c[name]
    ready="    iput-object p1, p0, Lcom/otonoj1301/ytcar/ui/PlayerScreen;->tab:Lcom/otonoj1301/ytcar/ui/PlayerScreen$BrowserTab;"
    s=once(s,ready,ready+"""
    invoke-direct {p0, p1}, Lcom/otonoj1301/ytcar/ui/PlayerScreen;->limitTabs(Lcom/otonoj1301/ytcar/ui/PlayerScreen$BrowserTab;)V
""")
    # Share the original destroy sequence between eviction and shutdown.
    release="".join(src[name].splitlines(True)[7957:8010])
    s=once(s,release,"    invoke-direct {p0, v1}, Lcom/otonoj1301/ytcar/ui/PlayerScreen;->disposeTab(Lcom/otonoj1301/ytcar/ui/PlayerScreen$BrowserTab;)V\n")
    s+="""
.method private limitTabs(Lcom/otonoj1301/ytcar/ui/PlayerScreen$BrowserTab;)V
    .locals 3
    iget-object v0, p0, Lcom/otonoj1301/ytcar/ui/PlayerScreen;->tabs:Ljava/util/Map;
    iget-object v1, p1, Lcom/otonoj1301/ytcar/ui/PlayerScreen$BrowserTab;->key:Ljava/lang/String;
    invoke-interface {v0, v1}, Ljava/util/Map;->remove(Ljava/lang/Object;)Ljava/lang/Object;
    invoke-interface {v0, v1, p1}, Ljava/util/Map;->put(Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;
    invoke-interface {v0}, Ljava/util/Map;->size()I
    move-result v1
    const/4 v2, 0x3
    if-le v1, v2, :done
    invoke-interface {v0}, Ljava/util/Map;->values()Ljava/util/Collection;
    move-result-object v0
    invoke-interface {v0}, Ljava/util/Collection;->iterator()Ljava/util/Iterator;
    move-result-object v0
    invoke-interface {v0}, Ljava/util/Iterator;->next()Ljava/lang/Object;
    move-result-object v1
    check-cast v1, Lcom/otonoj1301/ytcar/ui/PlayerScreen$BrowserTab;
    invoke-interface {v0}, Ljava/util/Iterator;->remove()V
    invoke-direct {p0, v1}, Lcom/otonoj1301/ytcar/ui/PlayerScreen;->disposeTab(Lcom/otonoj1301/ytcar/ui/PlayerScreen$BrowserTab;)V
    :done
    return-void
.end method

.method private disposeTab(Lcom/otonoj1301/ytcar/ui/PlayerScreen$BrowserTab;)V
    .locals 5
    move-object v1, p1
    const/4 v0, 0x0
    iput-object v0, v1, Lcom/otonoj1301/ytcar/ui/PlayerScreen$BrowserTab;->pageToken:Ljava/lang/String;
""" + release + """
    return-void
.end method
"""
    s=once(s,"->loadUrl(Ljava/lang/String;)V","->scheduleLoad(Ljava/lang/String;)V")
    wake="    invoke-virtual {p1, v3}, Lcom/otonoj1301/ytcar/ui/PlaybackWebView;->setVisibility(I)V"
    s=once(s,wake,wake+"\n    invoke-virtual {p1}, Lcom/otonoj1301/ytcar/ui/PlaybackWebView;->run()V")
    # Send the phone/car sync event only for a visible selection, not stale reports.
    pos=s.rindex("    iget-object v7, v0,",0,s.index("->saveSyncUrl("))
    s=s[:pos]+"""    iget-object v7, v0, Lcom/otonoj1301/ytcar/ui/PlayerScreen;->tab:Lcom/otonoj1301/ytcar/ui/PlayerScreen$BrowserTab;
    if-ne v1, v7, :cond_7
"""+s[pos:]
    c[name]=s
    # Let WebView persist cookies automatically without a blocking disk flush on every navigation.
    client=name+"$BrowserClient"
    q=c[client]
    start=q.index("    invoke-static {}, Landroid/webkit/CookieManager;->getInstance()")
    end=q.index("->flush()V",start)+len("->flush()V")
    c[client]=q[:start]+q[end:]
    dns(root,c)
    bridge(root)

def dns(root,c):
    # Preserve the existing DNS deadline. Let the UI start immediately, and
    # hold just the initial navigation while the proxy callback is pending.
    p=root/"smali_classes4/com/otonoj1301/ytcar/dns/DnsLifecycleApplication.smali"
    a=p.read_text()
    a=once(a,"# static fields","""# static fields
.field private static startup:Ljava/util/concurrent/CountDownLatch;
.field private static deadline:J""")
    assert "->await(" in a and a[a.index("    .line 33"):].count(".end method")==1
    p.write_text(a[:a.index("    .line 33")]+"""
    sput-object v1, Lcom/otonoj1301/ytcar/dns/DnsLifecycleApplication;->startup:Ljava/util/concurrent/CountDownLatch;
    invoke-static {}, Landroid/os/SystemClock;->uptimeMillis()J
    move-result-wide v0
    const-wide/16 v2, 0x9c4
    add-long/2addr v0, v2
    sput-wide v0, Lcom/otonoj1301/ytcar/dns/DnsLifecycleApplication;->deadline:J
    return-void
.end method

.method public static pending()Z
    .locals 4
    sget-object v0, Lcom/otonoj1301/ytcar/dns/DnsLifecycleApplication;->startup:Ljava/util/concurrent/CountDownLatch;
    if-eqz v0, :ready
    invoke-virtual {v0}, Ljava/util/concurrent/CountDownLatch;->getCount()J
    move-result-wide v0
    const-wide/16 v2, 0x0
    cmp-long v0, v0, v2
    if-eqz v0, :ready
    invoke-static {}, Landroid/os/SystemClock;->uptimeMillis()J
    move-result-wide v0
    sget-wide v2, Lcom/otonoj1301/ytcar/dns/DnsLifecycleApplication;->deadline:J
    cmp-long v0, v0, v2
    if-gez v0, :ready
    const/4 v0, 0x1
    return v0
    :ready
    const/4 v0, 0x0
    return v0
.end method
""")
    name="ui/PlaybackWebView"
    w=once(c[name],"# annotations",".implements Ljava/lang/Runnable;\n\n# annotations")
    w=once(w,"# instance fields","# instance fields\n.field private pendingUrl:Ljava/lang/String;")
    c[name]=w+"""
.method public scheduleLoad(Ljava/lang/String;)V
    .locals 0
    iput-object p1, p0, Lcom/otonoj1301/ytcar/ui/PlaybackWebView;->pendingUrl:Ljava/lang/String;
    invoke-virtual {p0, p0}, Landroid/view/View;->removeCallbacks(Ljava/lang/Runnable;)Z
    invoke-virtual {p0}, Lcom/otonoj1301/ytcar/ui/PlaybackWebView;->run()V
    return-void
.end method

.method public run()V
    .locals 2
    iget-object v0, p0, Lcom/otonoj1301/ytcar/ui/PlaybackWebView;->pendingUrl:Ljava/lang/String;
    if-eqz v0, :done
    invoke-virtual {p0}, Landroid/view/View;->getVisibility()I
    move-result v1
    if-nez v1, :done
    invoke-static {}, Lcom/otonoj1301/ytcar/dns/DnsLifecycleApplication;->pending()Z
    move-result v1
    if-eqz v1, :load
    const-wide/16 v0, 0x20
    invoke-virtual {p0, p0, v0, v1}, Landroid/view/View;->postDelayed(Ljava/lang/Runnable;J)Z
    goto :done
    :load
    const/4 v1, 0x0
    iput-object v1, p0, Lcom/otonoj1301/ytcar/ui/PlaybackWebView;->pendingUrl:Ljava/lang/String;
    invoke-super {p0, v0}, Landroid/webkit/WebView;->loadUrl(Ljava/lang/String;)V
    :done
    return-void
.end method

.method public destroy()V
    .locals 1
    invoke-virtual {p0, p0}, Landroid/view/View;->removeCallbacks(Ljava/lang/Runnable;)Z
    const/4 v0, 0x0
    iput-object v0, p0, Lcom/otonoj1301/ytcar/ui/PlaybackWebView;->pendingUrl:Ljava/lang/String;
    invoke-super {p0}, Landroid/webkit/WebView;->destroy()V
    return-void
.end method
"""
    # Use adaptive streaming by default. Keep every explicit saved choice.
    name="ui/PlaybackPreferences"
    pref=c[name]
    assert pref.count('"hd720"')==5
    c[name]=once(pref.replace('"hd720"', '"auto"'),'const-string v3, "auto"','const-string v3, "hd720"')

def bridge(root):
    p=root/"assets/player-bridge.js"
    s=p.read_text().replace(": 'hd1080';",": 'auto';")
    s=once(s,"    background = !!enabled;", """    if (background === !!enabled) return;
    background = !!enabled;""")
    s=once(s,"    report();\n    schedulePoll();\n  }\n  function setHostVisible", """    if (!background) { scan(); report(); }
    schedulePoll();
  }
  function setHostVisible""")
    s=once(s,"    if (background) document.querySelectorAll('video,audio').forEach(function (media) { if (!media.paused) media.pause(); });","    if (background) return;")
    s=once(s,"  function youtubeTarget(direction) {\n    var links = youtubeLinks();","  function youtubeTarget(direction, links) {\n    links = links || youtubeLinks();")
    s=once(s,"    var nextTarget = youtubeTarget('next')","    var candidates = youtubeLinks();\n    var nextTarget = youtubeTarget('next', candidates)")
    s=once(s,"    var previousTarget = youtubeTarget('previous')","    var previousTarget = youtubeTarget('previous', candidates)")
    s=once(s,"    var links = navigation(v);","    var links = v ? navigation(v) : {next:false, previous:false};")
    s=once(s,"    if (scanTimer !== null) return;", "    if (background || scanTimer !== null) return;")
    s=once(s,"  function scan() {","  function scan() {\n    if (background) return;")
    s=once(s,"  function schedulePoll() {","  var ticks = 0;\n  function schedulePoll() {")
    s=once(s,"    pollTimer = window.setTimeout(function () {\n      pollTimer = null;\n      scan();","""    pollTimer = null;
    if (background) return;
    pollTimer = window.setTimeout(function () {
      pollTimer = null;
      if (++ticks % 5 === 0) scan();""")
    s=once(s,"    }, background || !hostVisible ? 5000 : 1000);","    }, !hostVisible ? 5000 : activeVideo && !activeVideo.paused ? 1000 : 2500);")
    s=once(s,"  function requestYoutubeQuality(v) {","""  var resetQuality = false;
  function requestYoutubeQuality(v) {
    if (background || (preferredQuality === 'auto' && !resetQuality)) return;""")
    s=once(s,"      qualityAttempts++;","      resetQuality = false;\n      qualityAttempts++;")
    s=once(s,"    setQuality: function (quality) {","""    setQuality: function (quality) {
      if (quality === preferredQuality) return;
      resetQuality = quality === 'auto';""")
    p.write_text(s)
