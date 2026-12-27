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
      if (next) { webField = next; reserveIME(next); }
      else dismissInput();
    }, 240);
  }
  function stopWaiting() {
    ytSettling = false;
    waiting = false;
    if (searchTimer !== null) window.clearTimeout(searchTimer);
    searchTimer = null;
  }
  // Keep the web field editable, but leave the soft keyboard to the AA host.
  var reserved = null, oldMode = null, badge = null, badgeTimer = null;
  function releaseIME() {
    if (reserved && reserved.getAttribute('inputmode') === 'none') {
      if (oldMode === null) reserved.removeAttribute('inputmode');
      else reserved.setAttribute('inputmode',oldMode);
    }
    reserved = null;
  }
  function reserveIME(e) {
    if (!window.__YTCarCarMode || !needsSearchFocus(e) || !e.setAttribute || reserved === e) return;
    releaseIME();
    oldMode = e.getAttribute('inputmode');
    reserved = e;
    e.setAttribute('inputmode','none');
  }
  // Local, short-lived status only. Never place a query, URL or typed text here.
  var ackTimer = null, armTimer = null;
  function cancelAck() {
    if (ackTimer !== null) window.clearTimeout(ackTimer);
    ackTimer = null;
  }
  function cancelArm() {
    if (armTimer !== null) window.clearTimeout(armTimer);
    armTimer = null;
  }
  function keyboardState(code) {
    if (/^K[345678]$/.test(code)) cancelAck();
    if (!window.__YTCarCarMode || !document.createElement || !document.body ||
        !/^K[0-9]$/.test(code) || !specialSite()) return;
    if (!badge || !badge.isConnected) {
      badge = document.createElement('span');
      badge.style.cssText = 'position:fixed!important;top:54px!important;right:8px!important;z-index:2147483647!important;background:#15243c!important;color:white!important;font:600 15px sans-serif!important;padding:4px 9px!important;border-radius:6px!important;pointer-events:none!important';
      document.body.appendChild(badge);
    }
    badge.textContent = code;
    window.clearTimeout(badgeTimer);
    badgeTimer = window.setTimeout(function(){ if (badge) badge.remove(); badge=null; },4200);
  }
  function resetSearch(blur) {
    cancelAck();
    cancelArm();
    releaseIME();
    stopWaiting();
    down = null;
    ytEditing = false;
    if (ytCheck !== null) window.clearTimeout(ytCheck);
    ytCheck = null;
    var old = webField;
    webField = null;
    if (blur && old) keyboardState('K0');
    if (blur && old && document.activeElement === old) old.blur();
  }
  function dismissInput() {
    var hadEditor = !!webField;
    resetSearch(false);
    if (hadEditor) keyboardState('K0');
    if (hadEditor) emit({kind:'input', dismissInput:true});
  }
  function specialSite() {
    return (youtube() || /(^|\.)google\.(com|com\.vn|[a-z]{2}|co\.[a-z]{2}|com\.[a-z]{2})$/i.test(location.hostname));
  }
  function needsSearchFocus(e) {
    return specialSite() && editable(e) && !!fieldHint(e);
  }
  // Android acknowledges receipt before scheduling the car input manager.
  // A page transition may drop the first post. Retry only the same live search,
  // without saving text or relaxing the native page and origin checks.
  function sendEditor(e, retry) {
    var special = needsSearchFocus(e);
    cancelAck();
    if (special) keyboardState(retry ? 'K9' : 'K2');
    if (special && !retry) {
      ackTimer = window.setTimeout(function() {
        ackTimer = null;
        if (!webField || !hostVisible || background || document.hidden) return;
        var live = webField;
        if (!visibleField(live)) {
          live = candidates().find(needsSearchFocus);
          if (!live) return;
        }
        if (!needsSearchFocus(live)) return;
        var active = document.activeElement;
        if (active && active !== live && (editable(active) || active.type === 'password')) return;
        webField = live;
        reserveIME(live);
        if (active !== live) live.focus({preventScroll:true});
        if (webField === live && editable(live)) sendEditor(live,true);
      }, 560);
    }
    emit({kind:'input', checkSearchFocus:special, text:e.isContentEditable ? e.textContent : e.value});
  }
  function openInput(e) {
    cancelArm();
    if (!editable(e) || background || !hostVisible) return;
    stopWaiting();
    reserveIME(e);
    if (document.activeElement !== e) e.focus({preventScroll:true});
    if (youtube() && !editable(e)) e = currentYTField(null);
    if (!editable(e)) return;
    ytEditing = youtube() && !!ytSearchField(e);
    webField = e;
    reserveIME(e);
    sendEditor(e,false);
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
    if (!editable(e) || e.closest('[hidden],[inert]')) return false;
    if (e.closest('[aria-hidden=true]') && !(specialSite() && fieldHint(e))) return false;
    var r = e.getBoundingClientRect(), css = getComputedStyle(e);
    return r.width > 1 && r.height > 1 && r.bottom > 0 && r.top < innerHeight &&
      r.right > 0 && r.left < innerWidth && css.visibility === 'visible' && css.opacity !== '0' &&
      (!e.checkVisibility || e.checkVisibility({opacityProperty:true,visibilityProperty:true}));
  }
  function candidates() {
    var list = Array.from(document.querySelectorAll(textFields));
    if (specialSite()) {
      var active = document.activeElement;
      while (active && active.shadowRoot && active.shadowRoot.activeElement) active=active.shadowRoot.activeElement;
      if (editable(active) && list.indexOf(active)<0) list.push(active);
      document.querySelectorAll('ytm-searchbox,yt-searchbox,ytm-searchbox-component,ytd-searchbox,ytm-mobile-topbar-renderer,search').forEach(function(host) {
        if (host.shadowRoot) host.shadowRoot.querySelectorAll(textFields).forEach(function(f){list.push(f);});
      });
    }
    return list.filter(visibleField);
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
    var explicitYT = youtube() && intent.kind === 2 && !intent.hadField;
    if (explicitYT) ytSettling = true;
    function check() {
      if (!waiting || background || !hostVisible || Date.now() > deadline) return stopWaiting();
      var best = null, score = 0;
      candidates().forEach(function(e) {
        var fresh = intent.before.indexOf(e) < 0, named = !!fieldHint(e);
        var focused = document.activeElement === e;
        if (intent.kind === 1 && !(fresh && (named || (intent.icon && focused) || (intent.icon && e.tagName === 'INPUT' && e.type === 'text' && !e.autocomplete)))) return;
        if (!fresh && (!named || intent.hadField || intent.inForm) && !((explicitYT || intent.activated) && ytSearchField(e))) return;
        if (fresh && !named && !focused && !/^(text|search)$/.test(e.type)) return;
        var rank = (fresh ? 8 : 0) + (named ? 4 : 0) + (focused ? 2 : 0) + 1;
        if (rank > score) { best = e; score = rank; }
      });
      if (!best && explicitYT && document.querySelector) {
        var placeholder = document.querySelector('input[readonly][type=search],input[readonly][name=search_query],ytm-searchbox input[readonly]');
        if (placeholder && !intent.pressed && !placeholder.disabled && placeholder.getBoundingClientRect().width>1) {
          intent.pressed=true;
          placeholder.click();
        }
      }
      if (best) reserveIME(best);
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
      cancelArm();
      var cancelled = waiting;
      stopWaiting();
      var e = ev.target;
      var nextTap = inspectTap(e);
      if (specialSite() && e.readOnly && fieldHint(e) && (e.tagName === 'INPUT' || e.tagName === 'TEXTAREA')) {
        nextTap.kind = 2;
        nextTap.before = candidates();
      }
      if (specialSite() && (nextTap.kind === 2 || needsSearchFocus(e))) keyboardState('K1');
      if (reserved && reserved !== e && !webField) releaseIME();
      reserveIME(e);
      nextTap.at = Date.now();
      nextTap.direct = needsSearchFocus(e) ? e : null;
      if (cancelled && nextTap.kind === 1) nextTap.kind = 0;
      if (webField && !webField.contains(e) && !editable(e)) dismissInput();
      down = nextTap;
      // A site may swallow both pointerup and click. Recover only if this
      // particular magnifier interaction actually reveals a search box.
      if (youtube() && nextTap.kind === 2 && !nextTap.hadField && !nextTap.direct) {
        var until = Date.now()+1600;
        function look() {
          armTimer = null;
          if (webField || background || !hostVisible || document.hidden || Date.now()>until) return;
          var field = currentYTField(null);
          if (field && (nextTap.before.indexOf(field)<0 || document.activeElement === field)) {
            nextTap.sent = field;
            openInput(field);
            return;
          }
          armTimer = window.setTimeout(look,75);
        }
        armTimer = window.setTimeout(look,240);
      }
    }
    function activate(ev) {
      if (!ev.isTrusted || background || !hostVisible) return;
      var e = ev.target, intent = down || inspectTap(e);
      down = null;
      if ((intent.sent && webField === intent.sent) || (intent.started && (waiting || webField))) return;
      if (editable(e)) return openInput(e);
      if (specialSite() && intent.direct && !intent.hadField && !intent.direct.isConnected) {
        intent.kind = 2;
        intent.before = [];
      }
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
    // Search sites can focus a replacement editor, or consume the click
    // entirely after a touch. Watch the actual target of this one gesture.
    function followGesture(tap) {
      if (!tap || tap.sent || tap !== down || background || !hostVisible || webField || waiting ||
          Date.now()-tap.at > 750) return;
      var e = document.activeElement;
      if (needsSearchFocus(e) && visibleField(e) &&
          (tap.direct || tap.kind === 2 || tap.before.indexOf(e) < 0)) {
        tap.sent = e;
        openInput(e);
      } else if (tap.kind && !tap.hadField && !tap.direct) {
        tap.started = true;
        awaitSearch(tap);
      }
    }
    window.addEventListener('focusin', function (ev) {
      if (ev.isTrusted && specialSite() && down && down.released && !down.direct && down.kind) {
        var pending = down;
        window.setTimeout(function(){ followGesture(pending); },40);
      }
      if (ev.isTrusted && down && down.released) confirmTap();
    }, true);
    window.addEventListener('pointerup', function (ev) {
      if (!ev.isTrusted || !down) return;
      if (!down.direct) {
        if (specialSite() && down.kind && !down.hadField) {
          var pending = down;
          pending.released = true;
          window.setTimeout(function(){ followGesture(pending); },85);
        }
        return;
      }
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
    window.addEventListener('pointercancel', function () { cancelArm(); down = null; stopWaiting(); if (!webField) releaseIME(); }, true);
    document.addEventListener('keydown', function (ev) {
      if (ev.key === 'Escape' || ev.key === 'BrowserBack') dismissInput();
    },true);
    window.addEventListener('popstate',function () {
      if (ytSettling || (youtube() && (armTimer !== null || waiting) && !webField)) return;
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
