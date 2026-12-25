(() => {
  const attrs = document.currentScript.dataset;
  const positions = ['sag-alt', 'sag-orta', 'sol-alt', 'sol-orta'];
  // Lists come from İŞYS's own tables, as the API returns them: table name → [id, name, order].
  const lists = {
    TalepTipis: ['TalepTipiID', 'TalepTipiAdi'],
    Birimlers: ['BirimID', 'BirimAdi'],
    Konus: ['KonuID', 'KonuAdi', 'KonuSiraNo'],
    KullaniciTipis: ['KullaniciTipiID', 'KullaniciTipiAdi'],
  };
  const storageKey = 'estu-isys-talep';
  const missing = {
    TalepTipiID: 'Bir talep türü seçin.',
    BirimID: 'Talebi ileteceğiniz birimi seçin.',
    KonuID: 'Bir konu seçin.',
    Aciklama: 'Talebinizi açıklayın.',
    KullaniciTipiID: 'Kullanıcı tipinizi seçin.',
    TalepKisiAdi: 'Adınızı yazın.',
    TalepKisiSoyadi: 'Soyadınızı yazın.',
    TalepKisiEposta: 'E-posta adresinizi yazın.',
    TalepKisiTelefon: 'Telefon numaranızı yazın.',
    TalepNo: 'Talep numaranızı yazın.',
  };

  // Only coarse families are sent; the raw user-agent string never leaves the page.
  function clientInfo() {
    const ua = navigator.userAgent;
    const pick = list => list.find(([pattern]) => pattern.test(ua))?.[1] ?? 'Bilinmiyor';
    const touch = matchMedia('(pointer: coarse)').matches;
    const iPad = /iPad/.test(ua) || (/Macintosh/.test(ua) && navigator.maxTouchPoints > 1);
    return {
      browser: pick([[/Edg/, 'Edge'], [/OPR\/|OPiOS/, 'Opera'], [/SamsungBrowser/, 'Samsung Internet'],
        [/Firefox|FxiOS/, 'Firefox'], [/Chrome|CriOS/, 'Chrome'], [/Safari/, 'Safari']]),
      operatingSystem: iPad ? 'iPadOS' : pick([[/iPhone|iPod/, 'iOS'], [/Android/, 'Android'],
        [/CrOS/, 'ChromeOS'], [/Windows/, 'Windows'], [/Macintosh/, 'macOS'], [/Linux/, 'Linux']]),
      deviceType: !touch ? 'Bilgisayar' : Math.min(screen.width, screen.height) < 600 ? 'Telefon' : 'Tablet',
    };
  }

  // Reads "0 532 123 45 67", "+90 532 1234567", "0090 532…" or "5321234567" as 05321234567.
  const international = value => /^\s*(\+|00)/.test(value);
  function phoneDigits(value) {
    let digits = value.replace(/\D/g, '');
    if (international(value)) digits = digits.replace(/^0*90/, '0');
    else if (/^90\d{10}$/.test(digits)) digits = '0' + digits.slice(2);
    // 90 without a plus is a country code being typed, not a number missing its 0.
    else if (digits && !/^[09]/.test(digits)) digits = '0' + digits;
    return digits;
  }
  // 0 532 123 45 67; extra digits stay visible instead of being dropped.
  const phoneText = digits => [digits.slice(0, 1), digits.slice(1, 4), digits.slice(4, 7),
    digits.slice(7, 9), digits.slice(9, 11), digits.slice(11)].filter(Boolean).join(' ');

  function pageUrl() {
    for (const href of [document.querySelector('link[rel=canonical]')?.href, location.href]) {
      try {
        const url = new URL(href);
        if (url.protocol === 'https:' || url.protocol === 'http:') return url.origin + url.pathname;
      } catch {
        // Fall through to the next candidate.
      }
    }
  }

  const remember = id => { try { localStorage.setItem(storageKey, id); } catch {} };
  const recall = () => { try { return localStorage.getItem(storageKey) || ''; } catch { return ''; } };

  // data-widget="KOD": the settings come from the unit's row in the Widgets table.
  async function start() {
    if (!attrs.endpoint) {
      console.error('estu-isys: data-endpoint tanımlı değil, widget yüklenmedi.');
      return;
    }
    if (!attrs.widget) return mount({...attrs});
    try {
      const response = await fetch(`${attrs.endpoint.replace(/\/$/, '')}/widget/${encodeURIComponent(attrs.widget)}`,
        {signal: AbortSignal.timeout(20000)});
      if (response.status === 404) {
        console.warn('estu-isys: widget kodu bulunamadı ya da pasif, widget yüklenmedi.');
        return;
      }
      if (!response.ok) throw Error();
      const row = await response.json();
      const saved = {site: row.SiteAdi, birim: row.BirimID, konum: row.Konum, gorunum: row.Gorunum,
        bottom: row.AltBosluk, kvkk: row.KvkkUrl};
      // The row sets the defaults; an attribute written on the page still wins.
      mount({...Object.fromEntries(Object.entries(saved).filter(([, value]) => value != null)
        .map(([key, value]) => [key, String(value)])), ...attrs});
    } catch {
      console.warn('estu-isys: widget ayarları okunamadı, widget yüklenmedi.');
    }
  }

  function mount(config) {
    if (document.querySelector('estu-isys')) return;
    const kvkkUrl = config.kvkk || 'https://www.eskisehir.edu.tr/tr/Icerik/Detay/kvkk';
    const konum = positions.includes(config.konum) ? config.konum : 'sag-alt';
    const endpoint = config.endpoint.replace(/\/$/, '');
    const host = document.createElement('estu-isys');
    const root = host.attachShadow({mode: 'open'});
    host.setAttribute('data-konum', konum);
    const site = config.site || location.hostname;
    const offset = Math.max(Number(config.bottom) || 24, 0);
    const star = '<span class="required" aria-hidden="true"> *</span>';
    // data-gorunum="sohbet": the same fields, asked one at a time as a short conversation.
    const chat = config.gorunum === 'sohbet';
    const loading = '<option value="">Yükleniyor…</option>';
    const types = '<p class="loading">Yükleniyor…</p>';
    const routing = `
            <label>Birim${star}<select name="BirimID" required>${loading}</select></label>
            <label>Konu${star}<select name="KonuID" required>${loading}</select></label>`;
    const message = `
            <label>Açıklama${star}<textarea name="Aciklama" maxlength="4000" required></textarea></label>
            <label>Dosya (isteğe bağlı, en fazla 5 MB)<input type="file" name="dosyaurl"></label>`;
    const contact = `
            <label>Kullanıcı tipi${star}<select name="KullaniciTipiID" required>${loading}</select></label>
            <div class="row"><label>Ad${star}<input name="TalepKisiAdi" autocomplete="given-name" required></label>
            <label>Soyad${star}<input name="TalepKisiSoyadi" autocomplete="family-name" required></label></div>
            <label>E-posta${star}<input type="email" name="TalepKisiEposta" autocomplete="email" required></label>
            <label>Telefon${star}<input type="tel" name="TalepKisiTelefon" autocomplete="tel" inputmode="tel" placeholder="0 532 123 45 67" required></label>
            <p>Kişisel verileriniz talebinizi yanıtlamak için işlenir. <a href="${kvkkUrl}" target="_blank" rel="noopener">KVKK aydınlatma metni</a></p>`;
    const questions = ['Ne iletmek istersiniz?', 'Talebiniz hangi birime ve konuya ilişkin?',
      'Talebinizi kısaca anlatır mısınız?', 'Size dönebilmemiz için iletişim bilgilerinizi ekleyin.'];
    const sections = chat ? `
          <div id="history"></div>
          <section><fieldset class="types"><legend class="bubble">${questions[0]}${star}</legend>${types}</fieldset></section>
          <section hidden><p class="bubble">${questions[1]}</p>${routing}</section>
          <section hidden><p class="bubble">${questions[2]}</p>${message}</section>
          <section hidden><p class="bubble">${questions[3]}</p>${contact}</section>` : `
          <section>
            <fieldset class="types"><legend>Talep türü${star}</legend>${types}</fieldset>${routing}${message}
          </section>
          <section hidden>
            <p id="summary"></p>${contact}
          </section>`;
    root.innerHTML = `
    <style>
    :host{all:initial;font:15px/1.45 system-ui,sans-serif;color:#192439;--accent:#a61938}
    *{box-sizing:border-box}
    [hidden]{display:none!important}
    button,input,select,textarea{font:inherit;color:inherit}
    button{cursor:pointer;border:0;background:transparent;border-radius:12px;font-weight:600;padding:11px 15px}
    button:hover{filter:brightness(.92)}
    :focus-visible{outline:3px solid #2973c3;outline-offset:2px}
    #title:focus{outline:none}
    a{color:var(--accent)}
    #open{position:fixed;z-index:2147483600;right:var(--right,max(20px,env(safe-area-inset-right)));bottom:var(--bottom,min(calc(${offset}px + env(safe-area-inset-bottom)),70dvh));width:var(--size,56px);height:var(--size,56px);display:grid;place-items:center;border-radius:50%;color:white;background:var(--accent);box-shadow:0 5px 19px #35132545;border:2px solid #fff;padding:0}
    :host([data-userway]) #open{background:var(--button);border:0;box-shadow:inset 0 0 0 4px var(--button),inset 0 0 0 6.5px #fff}
    :host([data-konum^=sol]) #open{right:auto;left:max(20px,env(safe-area-inset-left))}
    :host([data-konum$=orta]) #open{bottom:calc(50dvh - var(--size,56px) / 2)}
    :host([data-konum^=sol]) dialog{margin:auto auto 18px 18px}
    :host([data-konum$=orta]) dialog{margin-block:auto}
    dialog{font:inherit;color:inherit;position:fixed;margin:auto 18px 18px auto;border:0;padding:0;border-radius:22px;width:min(420px,calc(100vw - 36px));max-width:none;max-height:calc(100dvh - 36px);overflow:auto;overscroll-behavior:contain;box-shadow:0 18px 65px #14223940;background:white}
    dialog::backdrop{background:#12244136}
    @media (prefers-reduced-motion:no-preference){
      #open{transition:transform 140ms ease}
      #open:active{transform:scale(.96)}
      dialog{opacity:0;transform:translateY(8px);transition:opacity 170ms ease,transform 170ms ease,display 170ms allow-discrete,overlay 170ms allow-discrete}
      dialog[open]{opacity:1;transform:none}
      @starting-style{dialog[open]{opacity:0;transform:translateY(8px)}}
    }
    .head,footer,.row{display:flex;gap:10px;align-items:center}
    .row{align-items:flex-start}
    .head{justify-content:space-between;padding:18px 22px 12px}
    h2{margin:3px 0 0;font-size:21px;line-height:1.2;letter-spacing:-.5px}
    small{color:var(--accent);font-size:12px;font-weight:700}
    #close{font-size:24px;line-height:1;padding:8px 12px;background:#f2f4f7}
    .tabs{display:flex;gap:4px;margin:0 22px;padding:4px;background:#f2f4f7;border-radius:12px}
    .tabs button{flex:1;padding:8px;border-radius:9px;color:#516076;font-size:14px}
    .tabs button[aria-pressed=true]{background:white;color:#192439;box-shadow:0 1px 4px #14223920}
    main{padding:16px 22px 20px}
    p{margin:0 0 12px;color:#516076;font-size:13px;overflow-wrap:anywhere}
    label,legend{display:block;font-size:13px;font-weight:600;margin-bottom:12px;min-width:0;flex:1}
    input,select,textarea{font-weight:400;display:block;width:100%;min-width:0;margin-top:5px;padding:10px;border:1px solid #cbd2dc;background:white;border-radius:9px;font-size:16px}
    textarea{resize:vertical;min-height:90px}
    input[type=file]{font-size:13px}
    fieldset{border:0;padding:0;margin:0;min-inline-size:0}
    legend{padding:0;margin-bottom:6px}
    .types{margin-bottom:12px}
    .types label{position:relative;display:inline-block;margin:0 6px 6px 0}
    .types input{position:absolute;inline-size:1px;block-size:1px;opacity:0;margin:0;padding:0}
    .types label>span{display:block;cursor:pointer;padding:8px 12px;border:1px solid #c9a5ad;border-radius:20px;color:#721029;font-weight:600}
    .types input:checked + span{background:var(--accent);border-color:var(--accent);color:white}
    .types input:focus-visible + span{outline:3px solid #2973c3;outline-offset:2px}
    #summary{color:#192439;background:#f4f6f9;padding:9px 12px;border-radius:10px}
    footer{margin-top:14px}
    .primary{flex:1;background:var(--accent);color:white}
    .secondary{background:#f2f4f7}
    .error,.required{color:#a61938}
    .error:empty,#pending:empty{display:none}
    [aria-invalid=true]{border-color:#a61938}
    #number{display:flex;gap:8px;align-items:center;margin-bottom:12px}
    #number output{flex:1;font:600 20px/1.2 ui-monospace,monospace;letter-spacing:.5px;padding:10px 12px;background:#f4f6f9;border-radius:10px}
    #result .row{align-items:stretch}
    #lookup .row{align-items:flex-end}
    #lookup .row button{margin-bottom:12px}
    dl{display:grid;grid-template-columns:auto 1fr;gap:8px 14px;margin:4px 0 0;padding:14px;background:#f4f6f9;border-radius:12px;font-size:14px}
    dt{color:#516076;font-size:13px}
    dd{margin:0;overflow-wrap:anywhere}
    #status-durum{font-weight:700;color:var(--accent)}
    #status-durum-aciklama{grid-column:2;margin-top:-6px;color:#516076;font-size:13px}
    .loading{margin:4px 0 8px}
    details{margin-top:10px;padding:0 14px;border:1px solid #e3e7ee;border-radius:12px;font-size:14px}
    summary{cursor:pointer;padding:11px 0;font-weight:600;color:var(--accent)}
    details p{color:#192439;white-space:pre-line;font-size:14px}
    #status-dosya{color:#516076;font-size:13px}
    .chat .head{background:var(--accent);color:white}
    .chat small{color:#fce5ea}
    .chat #close{background:#ffffff26;color:white}
    .chat #close:focus-visible{outline-color:white}
    .chat .tabs{margin-top:12px}
    .bubble{width:fit-content;max-width:88%;color:#192439;background:#eaf0f7;padding:9px 13px;border-radius:14px 14px 14px 4px;font-size:14px;font-weight:400;margin-bottom:10px}
    .reply{width:fit-content;max-width:88%;margin-left:auto;color:#721029;background:#fae7eb;padding:8px 12px;border-radius:14px 14px 4px 14px;font-size:14px;white-space:pre-line}
    #history:empty{display:none}
    @media(max-width:480px){dialog{width:100%;margin:auto 0 0;max-height:96dvh;border-radius:20px 20px 0 0;padding-bottom:env(safe-area-inset-bottom)}main{padding:12px 16px}.head{padding:12px 16px 10px}.tabs{margin:0 16px}label{margin-bottom:9px}textarea{min-height:70px}#open{right:var(--right,14px);width:var(--size,50px);height:var(--size,50px)}:host([data-konum^=sol]) #open{left:14px}:host([data-konum]) dialog{margin:auto 0 0}}
    </style>
    <button id="open" aria-label="İstek, öneri veya şikayet gönder" aria-haspopup="dialog" title="İstek, öneri veya şikayet gönder">
      <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 3h12a3 3 0 0 1 3 3v9a3 3 0 0 1-3 3h-7l-6 4v-4a3 3 0 0 1-2-3V6a3 3 0 0 1 3-3Z"/><path d="M8 9h8M8 13h5"/></svg>
    </button>
    <dialog class="${chat ? 'chat' : ''}" aria-labelledby="title" lang="tr">
      <div class="head"><div><small id="brand"></small><h2 id="title" tabindex="-1"></h2></div><button id="close" aria-label="Kapat">×</button></div>
      <div class="tabs"><button type="button" data-tab="new" aria-pressed="true">Yeni talep</button><button type="button" data-tab="track" aria-pressed="false">Talep sorgula</button></div>
      <main>
      <div id="new">
        <form id="request" novalidate>
${sections}
          <p class="error" id="request-error" role="alert"></p>
          <footer><button type="button" id="back">Geri</button><button class="primary" id="next"></button></footer>
        </form>
        <p id="pending" role="status"></p>
        <div id="result" hidden>
          <p>Talep numaranızı saklayın. Talebinizin durumunu istediğiniz zaman bu penceredeki <b>Talep sorgula</b> sekmesinden öğrenebilirsiniz.</p>
          <div id="number"><output aria-label="Talep numarası"></output><button id="copy" class="secondary" type="button">Kopyala</button></div>
          <div class="row"><button class="secondary" id="check" type="button">Durumu sorgula</button><button class="primary" id="done" type="button">Tamam</button></div>
        </div>
      </div>
      <div id="track" hidden>
        <form id="lookup" novalidate>
          <p>Talebi gönderdiğinizde verilen numarayı yazın.</p>
          <div class="row"><label>Talep numarası${star}<input name="TalepNo" maxlength="50" autocomplete="off" spellcheck="false" required></label>
          <button class="primary" id="query">Sorgula</button></div>
        </form>
        <p class="error" id="lookup-error" role="alert"></p>
        <dl id="status" hidden aria-live="polite">
          <dt>Durum</dt><dd id="status-durum"></dd><dd id="status-durum-aciklama"></dd>
          <dt>Talep türü</dt><dd id="status-tur"></dd>
          <dt>Birim</dt><dd id="status-birim"></dd>
          <dt>Konu</dt><dd id="status-konu"></dd>
          <dt>Tarih</dt><dd id="status-tarih"></dd>
          <dt>İşleme alındı</dt><dd id="status-islem"></dd>
          <dt>Sonuçlandı</dt><dd id="status-sonuc"></dd>
          <dt>Yanıt</dt><dd id="status-yanit"></dd>
          <dt>Yanıt eki</dt><dd><a id="status-cevap-dosya" target="_blank" rel="noopener">Dosyayı aç</a></dd>
        </dl>
        <details id="detail" hidden>
          <summary>Talep içeriğini göster</summary>
          <p id="status-aciklama"></p>
          <p id="status-dosya"></p>
        </details>
      </div>
      </main>
    </dialog>`;
    document.body.append(host);

    const $ = selector => root.querySelector(selector);
    const dialog = $('dialog'), form = $('#request'), fields = form.elements;
    const lookup = $('#lookup'), ticket = lookup.elements.TalepNo, phone = fields.TalepKisiTelefon;
    const steps = [...form.querySelectorAll('section')];
    const titles = chat ? ['Talep türü', 'Birim ve konu', 'Açıklama', 'İletişim bilgileri']
      : ['Talebiniz', 'İletişim bilgileri'];
    let step = 0, tab = 'new', context, invalidField;

    let options;
    function fillOptions(data) {
      for (const [table, [id, name, order]] of Object.entries(lists)) {
        const rows = [...data[table]].sort((a, b) =>
          order ? a[order] - b[order] : String(a[name]).localeCompare(b[name], 'tr'));
        if (id === 'TalepTipiID') {
          // One fieldset per layout holds the request types as buttons.
          const set = form.querySelector('.types');
          set.querySelectorAll('label,.loading').forEach(element => element.remove());
          set.append(...rows.map(row => {
            const choice = document.createElement('label');
            choice.append(Object.assign(document.createElement('input'),
              {type: 'radio', name: id, value: row[id], required: true}),
            Object.assign(document.createElement('span'), {textContent: row[name]}));
            return choice;
          }));
          continue;
        }
        const select = fields[id], value = select.value;
        select.replaceChildren(new Option('Seçin', ''), ...rows.map(row => new Option(row[name], row[id])));
        select.value = value;
      }
      // The site's own unit starts selected, also after a reset, but can be changed.
      const own = [...fields.BirimID.options].find(option => option.value && option.value === config.birim);
      if (own) {
        own.defaultSelected = true;
        if (!fields.BirimID.value) fields.BirimID.value = own.value;
      }
    }
    // Loaded on first open, so pages where nobody opens the widget make no request.
    function loadOptions() {
      options ??= fetch(config.options || endpoint + '/secenekler', {signal: AbortSignal.timeout(20000)})
        .then(r => r.ok ? r.json() : Promise.reject())
        .then(fillOptions)
        .then(() => {
          // The first question could not take the focus before its choices arrived.
          if (dialog.open && root.activeElement === $('#title')) focusCurrent();
          return true;
        }, () => {
          options = null;
          $('#request-error').textContent = 'Form seçenekleri yüklenemedi. Biraz sonra tekrar deneyin.';
          return false;
        });
      return options;
    }
    // Only web links from the API become links.
    const safeUrl = value => {
      if (!value) return '';
      try {
        const url = new URL(value, new URL(endpoint, location.href));
        return /^https?:$/.test(url.protocol) ? url.href : '';
      } catch { return ''; }
    };
    const shorten = text => text.length > 160 ? text.slice(0, 159) + '…' : text;
    const label = (name, id) => [...fields[name].options].find(o => o.value === String(id))?.text ?? '';
    const typeName = () => form.querySelector('[name=TalepTipiID]:checked')?.nextElementSibling.textContent ?? '';

    function clearError() {
      root.querySelectorAll('.error').forEach(p => { p.textContent = ''; });
      invalidField?.removeAttribute('aria-invalid');
      invalidField = null;
    }
    function showError(control, box) {
      clearError();
      invalidField = control;
      control.setAttribute('aria-invalid', 'true');
      const {validity} = control;
      box.textContent = validity.valueMissing ? missing[control.name]
        : validity.typeMismatch ? 'Geçerli bir e-posta adresi yazın. Örnek: ad@ornek.com'
        : control.validationMessage;
      control.focus();
    }
    function focusCurrent() {
      if (tab === 'track') return ticket.focus();
      if (form.querySelector('.types .loading') && step === 0 && !form.hidden) return $('#title').focus();
      if (!$('#result').hidden) return $('#done').focus();
      if ($('#next').disabled) return;
      const section = steps[step];
      (invalidField || section.querySelector('input:checked') ||
        section.querySelector('input,select,textarea'))?.focus();
    }
    function setTitle() {
      $('#title').textContent = tab === 'track' ? 'Talep sorgula'
        : !$('#result').hidden ? 'Talebiniz alındı' : titles[step];
    }
    function show(i) {
      step = i;
      steps.forEach((section, j) => { section.hidden = j !== i; });
      $('#back').hidden = i === 0;
      $('#next').textContent = i === steps.length - 1 ? 'Gönder' : 'Devam et';
      const answers = [typeName(),
        label('BirimID', fields.BirimID.value) + ' · ' + label('KonuID', fields.KonuID.value),
        [shorten(fields.Aciklama.value.trim()), fields.dosyaurl.files[0]?.name].filter(Boolean).join('\n')];
      if (chat) {
        // Earlier questions and answers stay on screen as the conversation so far.
        $('#history').replaceChildren(...answers.slice(0, i).flatMap((answer, j) => [
          Object.assign(document.createElement('p'), {className: 'bubble', textContent: questions[j]}),
          Object.assign(document.createElement('p'), {className: 'reply', textContent: answer}),
        ]));
      } else {
        $('#summary').textContent = [typeName(), label('BirimID', fields.BirimID.value),
          label('KonuID', fields.KonuID.value)].join(' · ');
      }
      clearError();
      setTitle();
      dialog.scrollTop = 0;
      if (dialog.open) focusCurrent();
    }
    function switchTab(name) {
      tab = name;
      root.querySelectorAll('[data-tab]').forEach(b => b.setAttribute('aria-pressed', b.dataset.tab === name));
      $('#new').hidden = name !== 'new';
      $('#track').hidden = name !== 'track';
      if (name === 'track' && !ticket.value) ticket.value = recall();
      clearError();
      setTitle();
      if (dialog.open) focusCurrent();
    }

    $('#brand').textContent = 'İŞYS · ' + site;

    // ESTÜ's main site loads UserWay, whose round button sits bottom right. While it is on the
    // page, the widget button takes its size and colour and stands centred right above it.
    function followUserWay() {
      const [button, box] = [...document.querySelectorAll('.userway_buttons_wrapper *')]
        .map(element => [element, element.getBoundingClientRect()])
        .filter(([element, r]) => r.width > 30 && Math.abs(r.width - r.height) < 1 &&
          getComputedStyle(element).backgroundColor !== 'rgba(0, 0, 0, 0)')
        .sort((a, b) => a[1].width - b[1].width)[0] ?? [];
      host.toggleAttribute('data-userway', Boolean(button));
      if (!button) {
        for (const name of ['--size', '--right', '--bottom', '--button']) host.style.removeProperty(name);
        return false;
      }
      const {clientWidth, clientHeight} = document.documentElement;
      host.style.setProperty('--size', box.width + 'px');
      host.style.setProperty('--right', clientWidth - box.right + 'px');
      host.style.setProperty('--bottom', clientHeight - box.top + 12 + 'px');
      host.style.setProperty('--button', getComputedStyle(button).backgroundColor);
      return true;
    }
    // UserWay loads after the page, so look for it for a while, then follow resizes.
    // Only the default bottom-right corner shares its place with UserWay.
    if (konum === 'sag-alt') {
      let tries = 0;
      const search = setInterval(() => {
        if (followUserWay() || ++tries > 40) clearInterval(search);
      }, 500);
      addEventListener('resize', () => followUserWay());
    }
    root.querySelectorAll('[data-tab]').forEach(b => { b.onclick = () => switchTab(b.dataset.tab); });
    $('#open').onclick = () => {
      context = {site, pageUrl: pageUrl(), pageTitle: document.title,
        ...config.widget && {WidgetKodu: config.widget}};
      dialog.showModal();
      focusCurrent();
      loadOptions();
    };
    $('#close').onclick = () => dialog.close();
    $('#back').onclick = () => show(step - 1);
    $('#copy').onclick = async () => {
      try {
        await navigator.clipboard.writeText($('output').value);
        $('#copy').textContent = 'Kopyalandı';
      } catch {
        getSelection().selectAllChildren($('output'));
      }
    };
    function newRequest() {
      $('#result').hidden = true;
      form.hidden = false;
      show(0);
    }
    $('#done').onclick = () => {
      dialog.close();
      newRequest();
    };
    $('#check').onclick = () => {
      ticket.value = $('output').value;
      newRequest();
      switchTab('track');
      lookup.requestSubmit();
    };

    phone.oninput = () => {
      // Reformat only while typing at the end, so editing the middle never moves the caret,
      // and leave +90 / 0090 alone until the field is left.
      if (phone.selectionStart === phone.value.length && !international(phone.value)) {
        phone.value = phoneText(phoneDigits(phone.value));
      }
      const digits = phoneDigits(phone.value);
      phone.setCustomValidity(digits && digits.length !== 11
        ? 'Numara 0 ile birlikte 11 rakam olmalı. Örnek: 0 532 123 45 67' : '');
    };
    phone.onchange = () => {
      if (phone.value.trim()) phone.value = phoneText(phoneDigits(phone.value));
    };
    fields.dosyaurl.onchange = e => e.target.setCustomValidity(
      e.target.files[0]?.size > 5 * 1024 * 1024 ? 'Dosya en fazla 5 MB olabilir.' : '');
    root.addEventListener('input', e => {
      if (invalidField?.name === e.target.name) clearError();
    });

    form.onsubmit = async e => {
      e.preventDefault();
      if ($('#next').disabled) return;
      if (!await loadOptions()) return;
      const invalid = [...steps[step].querySelectorAll('input,select,textarea')]
        .find(control => !control.validity.valid);
      if (invalid) return showError(invalid, $('#request-error'));
      if (step < steps.length - 1) return show(step + 1);

      const data = new FormData(form);
      data.set('TalepKisiTelefon', phoneDigits(phone.value));
      if (!fields.dosyaurl.files.length) data.delete('dosyaurl');
      for (const [key, value] of Object.entries({...context, ...clientInfo()})) data.set(key, value);

      $('#next').disabled = $('#back').disabled = true;
      $('#next').textContent = 'Gönderiliyor…';
      $('#pending').textContent = 'Talebiniz gönderiliyor…';
      steps[step].inert = true;
      clearError();
      try {
        const response = await fetch(endpoint, {method: 'POST', body: data, signal: AbortSignal.timeout(20000)});
        const answer = await response.json().catch(() => ({}));
        const id = response.ok && answer.TalepNo;
        // The API may say what to correct (Mesaj), such as a file type it does not accept.
        if (!id) throw Error('', {cause: answer.Mesaj});
        remember(id);
        form.hidden = true;
        form.reset();
        fields.dosyaurl.setCustomValidity('');
        $('#result').hidden = false;
        $('output').value = id;
        $('#copy').textContent = 'Kopyala';
        setTitle();
        if (dialog.open && tab === 'new') $('#done').focus();
      } catch (error) {
        $('#request-error').textContent = error.cause ||
          'Talep gönderilemedi. Bilgileriniz formda duruyor, tekrar deneyebilirsiniz.';
      } finally {
        $('#next').disabled = $('#back').disabled = false;
        $('#next').textContent = 'Gönder';
        $('#pending').textContent = '';
        steps[step].inert = false;
      }
    };

    lookup.onsubmit = async e => {
      e.preventDefault();
      ticket.value = ticket.value.trim();
      if (!ticket.validity.valid) return showError(ticket, $('#lookup-error'));
      $('#query').disabled = true;
      $('#status').hidden = $('#detail').hidden = true;
      clearError();
      try {
        const response = await fetch(`${endpoint}/${encodeURIComponent(ticket.value)}`,
          {signal: AbortSignal.timeout(20000)});
        if (response.status === 404) {
          $('#lookup-error').textContent = 'Bu numarayla bir talep bulunamadı. Numarayı kontrol edin.';
          return;
        }
        if (!response.ok) throw Error();
        const talep = await response.json();
        const date = value => value ? new Date(value).toLocaleString('tr-TR',
          {dateStyle: 'long', timeStyle: 'short'}) : '';
        // The API returns names already joined from İŞYS's tables; empty rows stay hidden.
        for (const [id, value] of Object.entries({
          durum: talep.DurumAdi, 'durum-aciklama': talep.DurumAciklama, tur: talep.TalepTipiAdi,
          birim: talep.BirimAdi, konu: talep.KonuAdi, tarih: date(talep.TalepTarihi),
          islem: date(talep.TalepIslemeAlinmaTarihi), sonuc: date(talep.TalepSonlanmaTarihi),
          yanit: talep.CevapAciklama,
        })) {
          const dd = $('#status-' + id);
          dd.textContent = value || '';
          dd.hidden = !value;
          if (dd.previousElementSibling.tagName === 'DT') dd.previousElementSibling.hidden = !value;
        }
        const answerFile = $('#status-cevap-dosya'), answerUrl = safeUrl(talep.cevapdosyaurl);
        answerFile.href = answerUrl;
        answerFile.parentElement.hidden = answerFile.parentElement.previousElementSibling.hidden = !answerUrl;
        $('#status').hidden = false;
        // Only the request itself; contact details are never shown to whoever holds the number.
        const file = talep.dosyaurl?.split(/[\\/]/).pop();
        $('#status-aciklama').textContent = talep.Aciklama || '';
        $('#status-dosya').textContent = file ? 'Ek: ' + file : '';
        $('#status-dosya').hidden = !file;
        $('#detail').open = false;
        $('#detail').hidden = !talep.Aciklama;
      } catch {
        $('#lookup-error').textContent = 'Sorgulama yapılamadı. Biraz sonra tekrar deneyin.';
      } finally {
        $('#query').disabled = false;
      }
    };

    show(0);
    switchTab('new');
  }

  if (document.body) start();
  else document.addEventListener('DOMContentLoaded', start, {once: true});
})();
