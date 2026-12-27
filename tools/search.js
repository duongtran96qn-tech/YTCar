  // Car input opens from a deliberate tap, never from a page restoring focus.
  var webField = null, searchTimer = null, waiting = false;
  function editable(e) {
    if (!e || !e.isConnected || e.disabled || e.readOnly || e.type === 'password') return false;
    return e.isContentEditable || e.tagName === 'TEXTAREA' ||
      (e.tagName === 'INPUT' && ['text','search','email','url','tel','number'].includes(e.type));
  }
  // YouTube can rebuild the search box during focus and SPA transitions.
  // Keep the car editor tied to the visible search box, never a stale node.
  var ytEditing = false, ytCheck = null, ytSettling = false;
  function ytSearchField(e) {
    return e && e.tagName === 'INPUT' && (e.type === 'text' || e.type === 'search') &&
      visibleField(e) && fieldHint(e);
  }
  function currentYTField(previous) {
    if (ytSearchField(document.activeElement)) return document.activeElement;
    if (ytSearchField(previous)) return previous;
    return candidates().find(ytSearchField) || null;
  }
  function reviewYTEditor() {
    if (!ytEditing || ytCheck !== null) return;
    ytCheck = window.setTimeout(function () {
      ytCheck = null;
      if (!ytEditing) return;
      var next = currentYTField(webField);
      if (next) webField = next;
      else dismissInput();
    }, 240);
  }
  function stopWaiting() {
    ytSettling = false;
    waiting = false;
    if (searchTimer !== null) window.clearTimeout(searchTimer);
    searchTimer = null;
  }
  function resetSearch(blur) {
    stopWaiting();
    down = null;
    ytEditing = false;
    if (ytCheck !== null) window.clearTimeout(ytCheck);
    ytCheck = null;
    var old = webField;
    webField = null;
    if (blur && old && document.activeElement === old) old.blur();
  }
  function dismissInput() {
    var hadEditor = !!webField;
    resetSearch(false);
    if (hadEditor) emit({kind:'input', dismissInput:true});
  }
  function needsSearchFocus(e) {
    return (youtube() || /(^|\.)google\.(com|com\.vn|[a-z]{2}|co\.[a-z]{2}|com\.[a-z]{2})$/i.test(location.hostname)) &&
      editable(e) && !!fieldHint(e);
  }
  function openInput(e) {
    if (!editable(e) || background || !hostVisible) return;
    stopWaiting();
    if (document.activeElement !== e) e.focus({preventScroll:true});
    if (youtube() && !editable(e)) e = currentYTField(null);
    if (!editable(e)) return;
    ytEditing = youtube() && !!ytSearchField(e);
    webField = e;
    emit({kind:'input', checkSearchFocus:needsSearchFocus(e), text:e.isContentEditable ? e.textContent : e.value});
  }
  // A fresh tap, not a restored focus event, authorizes a single search.
  var textFields = 'input:not([type]),input[type=text],input[type=search],input[name="search_query"],textarea,[contenteditable=true],[role=searchbox]';
  var searchHint = /search|magnif|t[iì]m\s*(ki[eế]m|tr[eê]n)|tìm\b|tra c[uứ]u|từ khóa|từ khoá|keyword|query|recherche|buscar|suche|検索|搜索|검색/i;
  var rejectHint = /\bback\b|\bexit\b|trở lại|thoát|close|cancel|dismiss|delete|clear|go.back|quay lại|đóng|hủy|huỷ|xóa|xoá|voice|microphone|giọng nói|back.button|search.back|back.search/i;
  function attr(e,k) { return e && e.getAttribute ? e.getAttribute(k) || '' : ''; }
  function hints(e) {
    return ['aria-label','title','id','class','placeholder','name','alt','data-icon','data-testid','href','xlink:href','src'].map(function(k){ return attr(e,k); }).join(' ');
  }
  function fieldHint(e) {
    return e.type === 'search' || attr(e,'role') === 'searchbox' ||
      /^(q|s|kw|query)$/i.test(attr(e,'name')) || searchHint.test(hints(e)) ||
      e.closest('[role=search],ytm-searchbox,yt-searchbox,[class*="search" i],[id*="search" i]');
  }
  function visibleField(e) {
    if (!editable(e) || e.closest('[hidden],[inert],[aria-hidden=true]')) return false;
    var r = e.getBoundingClientRect(), css = getComputedStyle(e);
    return r.width > 1 && r.height > 1 && r.bottom > 0 && r.top < innerHeight &&
      r.right > 0 && r.left < innerWidth && css.visibility === 'visible' && css.opacity !== '0' &&
      (!e.checkVisibility || e.checkVisibility({opacityProperty:true,visibilityProperty:true}));
  }
  function candidates() {
    return Array.from(document.querySelectorAll(textFields)).filter(visibleField);
  }
  function classify(t) {
    var b = t.closest('button,[role=button],a,yt-icon-button,ytm-search-button-renderer,.mobile-topbar-header-search-button') || t;
    var desc = hints(b) + ' ' + hints(t) + ' ' + (b.textContent || '').trim().slice(0,70);
    var graphic = b.querySelector && b.querySelector('svg use,svg,img,i,[data-icon]');
    if (graphic) desc += ' ' + hints(graphic);
    if (rejectHint.test(desc) || b.type === 'submit' && b.form ||
        b.closest('form [type=submit],#search-icon-legacy,.searchbox-search-button')) return 0;
    if (searchHint.test(desc) || b.closest('ytm-search-button-renderer,.mobile-topbar-header-search-button,#search-button-narrow')) return 2;
    // Unlabelled magnifiers are accepted only when they reveal a search field.
    if (graphic || t.closest('svg,img,i,[role=img],button,[role=button],a') ||
        /icon|btn|button/i.test(desc) || getComputedStyle(b).cursor === 'pointer') return 1;
    return 0;
  }
  function awaitSearch(intent) {
    stopWaiting();
    waiting = true;
    var deadline = Date.now() + 1800;
    function check() {
      if (!waiting || background || !hostVisible || Date.now() > deadline) return stopWaiting();
      var best = null, score = 0;
      candidates().forEach(function(e) {
        var fresh = intent.before.indexOf(e) < 0, named = !!fieldHint(e);
        var focused = document.activeElement === e;
        if (intent.kind === 1 && !(fresh && (named || (intent.icon && focused) || (intent.icon && e.tagName === 'INPUT' && e.type === 'text' && !e.autocomplete)))) return;
        if (!fresh && (!named || intent.hadField || intent.inForm) && !(intent.activated && ytSearchField(e))) return;
        if (fresh && !named && !focused && !/^(text|search)$/.test(e.type)) return;
        var rank = (fresh ? 8 : 0) + (named ? 4 : 0) + (focused ? 2 : 0) + 1;
        if (rank > score) { best = e; score = rank; }
      });
      if (best && youtube() && ytSearchField(best)) {
        // A click may replace the field synchronously. Keep the request alive
        // until focus has settled, then explicitly request AA input once.
        if (!intent.activated) {
          intent.activated = true;
          ytSettling = true;
          if (document.activeElement !== best && best.click) best.click();
          if (!waiting) return;
          var live = currentYTField(best);
          if (live && document.activeElement !== live) live.focus({preventScroll:true});
          if (waiting) searchTimer = window.setTimeout(check, 65);
          return;
        }
        var target = currentYTField(best);
        if (target) return openInput(target);
      }
      if (best) {
        stopWaiting();
        if (document.activeElement !== best && best.click) best.click();
        if (visibleField(best)) openInput(best);
        return;
      }
      searchTimer = window.setTimeout(check, 55);
    }
    searchTimer = window.setTimeout(check, 0);
  }
  if (window.__YTCarCarMode) {
    var down = null;
    function inspectTap(t) {
      var kind = t && t.closest && !editable(t) ? classify(t) : 0;
      return {kind:kind, before:kind ? candidates() : [], hadField:!!webField,
              inForm:kind && !!t.closest('form,[role=search]'), icon:kind && !!t.closest('svg,img,i,[role=img]')};
    }
    function begin(ev) {
      if (!ev.isTrusted || background || !hostVisible) return;
      var cancelled = waiting;
      stopWaiting();
      var e = ev.target;
      var nextTap = inspectTap(e);
      nextTap.at = Date.now();
      nextTap.direct = needsSearchFocus(e) ? e : null;
      if (cancelled && nextTap.kind === 1) nextTap.kind = 0;
      if (webField && !webField.contains(e) && !editable(e)) dismissInput();
      down = nextTap;
    }
    function activate(ev) {
      if (!ev.isTrusted || background || !hostVisible) return;
      var e = ev.target, intent = down || inspectTap(e);
      down = null;
      if (intent.sent && webField === intent.sent) return;
      if (editable(e)) return openInput(e);
      if (intent.kind && !intent.hadField) awaitSearch(intent);
      else dismissInput();
    }
    // Window capture also sees sites that consume the click at document level.
    window.addEventListener('pointerdown', begin, true);
    // Some first taps focus an editor but never dispatch click. Only accept
    // focus from a recent, trusted tap; never re-open on passive refocus.
    function confirmTap() {
      var tap = down;
      if (!tap || tap.sent || !tap.direct || Date.now() - tap.at > 650) return;
      var e = document.activeElement;
      if (!needsSearchFocus(e) || !visibleField(e)) return;
      if (tap.direct !== e && tap.direct.isConnected && visibleField(tap.direct)) return;
      tap.sent = e;
      openInput(e);
    }
    window.addEventListener('focusin', function (ev) {
      if (ev.isTrusted && down && down.released) confirmTap();
    }, true);
    window.addEventListener('pointerup', function (ev) {
      if (!ev.isTrusted || !down || !down.direct) return;
      var tap = down;
      tap.released = true;
      window.setTimeout(function () {
        if (down !== tap || tap.sent || background || !hostVisible) return;
        confirmTap();
        if (!tap.sent && visibleField(tap.direct) && needsSearchFocus(tap.direct)) {
          tap.sent = tap.direct;
          openInput(tap.direct);
        }
      }, 48);
    }, true);
    window.addEventListener('click', activate, true);
    window.addEventListener('pointercancel', function () { down = null; stopWaiting(); }, true);
    document.addEventListener('keydown', function (ev) {
      if (ev.key === 'Escape' || ev.key === 'BrowserBack') dismissInput();
    },true);
    window.addEventListener('popstate',function () {
      if (ytSettling) return;
      if (ytEditing && /search|results/.test(location.pathname)) return reviewYTEditor();
      dismissInput();
    });
    window.addEventListener('pagehide',dismissInput);
    if (youtube()) document.addEventListener('yt-navigate-finish', reviewYTEditor);
    document.addEventListener('yt-navigate-start', function () {
      if (ytEditing) reviewYTEditor();
      else if (webField) dismissInput();
    });
  }
