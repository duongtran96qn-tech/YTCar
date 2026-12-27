  // Car input opens from a deliberate tap, never from a page restoring focus.
  var webField = null, searchTimer = null, waiting = false;
  function editable(e) {
    if (!e || !e.isConnected || e.disabled || e.readOnly || e.type === 'password') return false;
    return e.isContentEditable || e.tagName === 'TEXTAREA' ||
      (e.tagName === 'INPUT' && ['text','search','email','url','tel','number'].includes(e.type));
  }
  function stopWaiting() {
    waiting = false;
    if (searchTimer !== null) window.clearTimeout(searchTimer);
    searchTimer = null;
  }
  function resetSearch(blur) {
    stopWaiting();
    var old = webField;
    webField = null;
    if (blur && old && document.activeElement === old) old.blur();
  }
  function dismissInput() {
    var hadEditor = !!webField;
    resetSearch(false);
    if (hadEditor) emit({kind:'input', dismissInput:true});
  }
  function openInput(e) {
    if (!editable(e) || background || !hostVisible) return;
    stopWaiting();
    if (document.activeElement !== e) e.focus({preventScroll:true});
    if (!editable(e)) return;
    webField = e;
    emit({kind:'input', text:e.isContentEditable ? e.textContent : e.value});
  }
  var queryFields = 'input[type="search"],input[name="search_query"],input#search,' +
    'input.searchbox-input,input.ytSearchboxComponentInput,ytm-searchbox input,' +
    'yt-searchbox input,ytm-searchbox-component input,[role="search"] input,' +
    'input[placeholder*="Tìm kiếm"],input[placeholder*="Tìm trên YouTube"],input[placeholder*="Search"]';
  function searchButton(target) {
    var b = target.closest('button,[role="button"],yt-icon-button,a,#search-button,#search-button-narrow,.mobile-topbar-header-search-button,ytm-search-button-renderer');
    if (!b || b.closest('form,[role="search"],ytm-searchbox,yt-searchbox,#search-icon-legacy,.searchbox-search-button')) return false;
    if (b.closest('#search-button-narrow,.mobile-topbar-header-search-button,ytm-search-button-renderer')) return true;
    var name = b.getAttribute('aria-label') || b.title || b.textContent || '';
    return /^(search|search youtube|tìm kiếm|tìm trên youtube|tìm kiếm trên youtube)$/i.test(name.trim()) ||
      b.id === 'search-button' || b.getAttribute('href') === '/search';
  }
  function awaitSearch() {
    stopWaiting();
    waiting = true;
    var deadline = Date.now() + 1800;
    function check() {
      if (!waiting || background || !hostVisible || Date.now() > deadline) return stopWaiting();
      var fields = document.querySelectorAll(queryFields);
      for (var i=0; i<fields.length; i++) {
        var e = fields[i];
        if (!editable(e) || e.closest('[hidden],[aria-hidden="true"]')) continue;
        var r = e.getBoundingClientRect();
        if (r.width > 1 && r.height > 1 && r.bottom > 0 && r.top < innerHeight &&
            r.right > 0 && r.left < innerWidth && getComputedStyle(e).visibility === 'visible')
          return openInput(e);
      }
      searchTimer = window.setTimeout(check, 40);
    }
    // Let the site's button handler mount its search UI first.
    searchTimer = window.setTimeout(check, 0);
  }
  if (window.__YTCarCarMode) {
    document.addEventListener('pointerdown', function (ev) {
      if (!ev.isTrusted) return;
      stopWaiting();
      if (webField && !webField.contains(ev.target) && !editable(ev.target)) dismissInput();
    }, true);
    document.addEventListener('click', function (ev) {
      if (!ev.isTrusted || background || !hostVisible) return;
      var e = ev.target;
      if (editable(e)) return openInput(e);
      if (e.closest && searchButton(e) && youtube()) awaitSearch();
      else dismissInput();
    }, true);
    document.addEventListener('focusin', function (ev) {
      if (waiting && editable(ev.target) && ev.target.matches(queryFields)) openInput(ev.target);
    }, true);
    document.addEventListener('keydown', function (ev) {
      if (ev.key === 'Escape' || ev.key === 'BrowserBack') dismissInput();
    },true);
    window.addEventListener('popstate',dismissInput);
    window.addEventListener('pagehide',dismissInput);
    document.addEventListener('yt-navigate-start', function () {
      if (webField) dismissInput();
    });
  }
