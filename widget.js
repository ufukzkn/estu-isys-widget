(() => {
  const config = document.currentScript.dataset;
  const choices = {
  "BirimID": {
    "12": "Açık ve Uzaktan Eğitim Uygulama ve Araştırma Merkezi",
    "20": "Bilgisayar ve Bilişim Bilimleri Fakültesi",
    "21": "Bilişim Teknolojileri Meslek Yüksekokulu",
    "18": "Birimler / Bölümler / Koordinatörlükler / Ofisler",
    "13": "Çevre Sorunları Uygulama ve Araştırma Merkezi",
    "2": "Fen Fakültesi",
    "17": "Genel Sekreterlik( Hukuk Müşavirliği / Daire Başkanlığı / Döner Sermaye İşletme Müdürülüğü )",
    "3": "Havacılık ve Uzay Bilimleri Fakültesi",
    "1": "Hiçbir fikrim yok",
    "14": "İleri Teknolojilwe Uygulama ve Araştırma Merkezi",
    "19": "Komisyon / Kurullar",
    "7": "Lisansüstü Eğitim Enstitüsü",
    "4": "Mimarlık ve Tasarım Fakültesi",
    "5": "Mühendislik Fakültesi",
    "10": "Porsuk Meslek Yüksekokulu",
    "16": "Rektörlük",
    "15": "Sivil Havacılık Uygulama ve Araştırma Merkezi",
    "6": "Spor Bilimleri Fakültesi",
    "8": "Ulaştırma Bilimleri Enstitüsü",
    "11": "Ulaştırma Meslek Yüksekokulu",
    "9": "Yer ve Uzay Bilimleri Enstitüsü"
  },
  "KonuID": {
    "2": "Akreditasyon",
    "3": "Bakım Onarım",
    "4": "Bilişim Sistemi",
    "1": "Diğer",
    "5": "Duyuru/Bilgilendirme",
    "6": "Eğitim Faaliyetleri/Talepleri",
    "7": "Fiziki Mekan",
    "8": "Güvenlik",
    "9": "İş Sağlığı ve Güvenliği",
    "16": "Kalite Süreçleri",
    "10": "Kişisel Bilgi-Belge Talebi",
    "11": "Paydaş İlişkileri",
    "12": "Personel İşlemleri",
    "13": "Sağlık Hizmetleri/İmkanları",
    "14": "Temizlik",
    "15": "Ulaşım"
  },
  "KullaniciTipiID": {
    "1": "Diğer/Misafir",
    "2": "Akademik Personel",
    "3": "İdari Personel",
    "4": "Sözleşmeli İşçi",
    "5": "Emekli Personel",
    "6": "Öğrenci",
    "7": "Mezun"
  }
};
  function getClientInfo() {
    const {userAgent, maxTouchPoints} = navigator;
    const iPad = /iPad/.test(userAgent) ||
      (/Macintosh/.test(userAgent) && maxTouchPoints > 1);
    const operatingSystems = [
      [/iPhone|iPod/, 'iOS'], [/Android/, 'Android'], [/CrOS/, 'ChromeOS'],
      [/Windows/, 'Windows'], [/Macintosh/, 'macOS'], [/Linux/, 'Linux'],
    ];
    const browsers = [
      [/Edg(?:A|iOS)?\//, 'Edge'], [/OPR\/|OPiOS\//, 'Opera'],
      [/SamsungBrowser\//, 'Samsung Internet'], [/Firefox\/|FxiOS\//, 'Firefox'],
      [/Chrome\/|CriOS\//, 'Chrome'], [/Chromium\//, 'Chromium'],
      [/Version\/.*Safari\//, 'Safari'],
    ];
    const classify = options => options.find(([pattern]) => pattern.test(userAgent))?.[1] ?? 'Bilinmiyor';
    const operatingSystem = iPad ? 'iPadOS' : classify(operatingSystems);
    let deviceType = 'Bilinmiyor';
    if (iPad || /Tablet/.test(userAgent) || (operatingSystem === 'Android' && !/Mobile/.test(userAgent))) {
      deviceType = 'Tablet';
    } else if (/Mobile|iPhone|iPod/.test(userAgent)) {
      deviceType = 'Telefon';
    } else if (['Windows', 'macOS', 'ChromeOS', 'Linux'].includes(operatingSystem)) {
      deviceType = 'Bilgisayar';
    }
    return {browser: classify(browsers), operatingSystem, deviceType};
  }

  function mount() {
    if (document.querySelector('estu-isys')) return;
    const host = document.createElement('estu-isys');
    const root = host.attachShadow({mode:'open'});
    const demo = config.demo === 'true' || !config.endpoint;
    const site = config.site || location.hostname;
    const chat = config.flow === 'chat' ||
      (config.demo === 'true' && new URLSearchParams(location.search).get('widget') === 'chat');
    if (chat && config.demo === 'true' && config.source) {
      for (const link of document.querySelectorAll('a[href]')) {
        if (link.origin === location.origin && link.pathname.startsWith('/demo/') &&
            link.pathname.endsWith('.html')) link.search = '?widget=chat';
      }
    }
    const categories = ['Bilgi Talebi', 'İstek', 'Memnuniyet', 'Öneri', 'Şikayet'];
    const categoryOptions = categories.map(label => `<option>${label}</option>`).join('');
    const categoryButtons = categories.map(label =>
      `<label><input type="radio" name="type" value="${label}" required><span>${label}</span></label>`
    ).join('');
    const routing = `
      <label>Birim<span class="required" aria-hidden="true"> *</span><select name="BirimID" required></select></label>
      <label>Konu<span class="required" aria-hidden="true"> *</span><select name="KonuID" required></select></label>`;
    const message = `
      <label>Açıklama<span class="required" aria-hidden="true"> *</span><textarea name="Aciklama" maxlength="4000" placeholder="Ne iletmek istersiniz?" required></textarea></label>
      <label>Dosya (isteğe bağlı, en fazla 5 MB)<input type="file" name="dosyaurl"></label>`;
    const firstSteps = chat ? `
      <section>
        <fieldset class="replies"><legend class="bubble">Ne iletmek istersiniz?<span class="required" aria-hidden="true"> *</span></legend>
          ${categoryButtons}
        </fieldset>
      </section>
      <section hidden><p id="routing-prompt" class="bubble">Talep hangi birime ve konuya ilişkin?</p>${routing}</section>
      <section hidden><p id="message-prompt" class="bubble">Talebinizi kısaca anlatabilir misiniz?</p>${message}</section>` : `
      <section>
        <label>Talep türü<span class="required" aria-hidden="true"> *</span><select name="type" required><option value="">Seçin</option>${categoryOptions}</select></label>
        ${routing}
        ${message}
      </section>`;
    const configuredOffset = Number(config.bottom ?? 88);
    const offset = Number.isFinite(configuredOffset) ? Math.max(configuredOffset, 0) : 88;
    root.innerHTML = `
    <style>
    :host{all:initial;font:15px/1.45 system-ui,sans-serif;color:#192439;--accent:#a61938}
    *{box-sizing:border-box}
    [hidden]{display:none!important}
    button,input,select,textarea{font:inherit;color:inherit}
    button{cursor:pointer;border:0;background:transparent;border-radius:12px;font-weight:600;padding:11px 15px}
    button:hover{filter:brightness(.92)}
    :focus-visible{outline:3px solid #2973c3;outline-offset:2px}
    #open{position:fixed;z-index:2147483600;right:max(20px,env(safe-area-inset-right));bottom:min(calc(${offset}px + env(safe-area-inset-bottom)),70dvh);width:56px;height:56px;display:grid;place-items:center;border-radius:50%;color:white;background:var(--accent);box-shadow:0 5px 19px #35132545;border:2px solid #fff;padding:0}
    dialog{font:inherit;color:inherit;position:fixed;margin:auto 18px 18px auto;border:0;padding:0;border-radius:22px;width:min(410px,calc(100vw - 36px));max-width:none;max-height:calc(100dvh - 36px);overflow:auto;overscroll-behavior:contain;box-shadow:0 18px 65px #14223940;background:white}
    dialog::backdrop{background:#12244136}
    @media (prefers-reduced-motion:no-preference){
      #open{transition:filter 140ms ease,transform 140ms ease}
      #open:active{transform:scale(.96)}
      dialog{opacity:0;transform:translateY(8px);transition:opacity 170ms ease,transform 170ms ease,display 170ms allow-discrete,overlay 170ms allow-discrete}
      dialog[open]{opacity:1;transform:translateY(0)}
      dialog::backdrop{opacity:0;transition:opacity 170ms ease,display 170ms allow-discrete,overlay 170ms allow-discrete}
      dialog[open]::backdrop{opacity:1}
      @starting-style{dialog[open],dialog[open]::backdrop{opacity:0}dialog[open]{transform:translateY(8px)}}
      form section:not([hidden]),#result:not([hidden]){animation:reveal 140ms ease-out}
      @keyframes reveal{from{opacity:0;transform:translateY(4px)}}
    }
    header,footer,.row{display:flex;gap:10px;align-items:center}
    .row{align-items:flex-start}
    header{justify-content:space-between;padding:19px 22px 15px;border-bottom:1px solid #e6e9ee}
    h2{margin:3px 0 0;font-size:21px;line-height:1.2;letter-spacing:-.5px}
    small{color:var(--accent);font-size:12px;font-weight:700}
    #close{font-size:24px;line-height:1;padding:8px 12px;background:#f2f4f7}
    main{padding:16px 22px 21px}
    p{margin:0 0 14px;color:#516076;font-size:13px;overflow-wrap:anywhere}
    label{display:block;font-size:13px;font-weight:600;margin-bottom:12px;min-width:0;flex:1}
    input,select,textarea{font-weight:400;display:block;width:100%;min-width:0;margin-top:5px;padding:10px;border:1px solid #cbd2dc;background:white;border-radius:9px;font-size:16px}
    textarea{resize:vertical;min-height:90px}
    input[type=file]{font-size:13px}
    footer{margin-top:16px}
    .primary{flex:1;background:var(--accent);color:white}
    #error,.required{color:#a61938}
    #error:empty,#pending:empty{display:none}
    [aria-invalid="true"]:not([type=radio]){border-color:#a61938}
    .chat header{background:var(--accent);color:white;border-bottom:0}
    .chat header small{color:#fce5ea}
    .chat #close{background:#ffffff26;color:white}
    .chat #close:focus-visible{outline-color:white}
    .bubble{width:fit-content;max-width:100%;color:#192439;background:#eaf0f7;padding:10px 13px;border-radius:14px 14px 14px 4px;font-size:14px}
    .reply{width:fit-content;max-width:100%;margin-left:auto;background:#fae7eb;color:#721029;padding:7px 12px;border-radius:14px 14px 4px 14px}
    .replies{border:0;padding:0;margin:0;min-inline-size:0}
    .replies legend{margin-bottom:12px}
    .replies label{position:relative;display:inline-block;vertical-align:top;max-width:100%;margin:0 6px 8px 0}
    .replies input{position:absolute;inline-size:1px;block-size:1px;opacity:0;padding:0;margin:0}
    .replies label > span{display:block;cursor:pointer;padding:9px 12px;border:1px solid #c9a5ad;border-radius:20px;color:#721029}
    .replies input:checked + span{background:var(--accent);border-color:var(--accent);color:white}
    .replies input:focus-visible + span{outline:3px solid #2973c3;outline-offset:2px}
    @media(max-width:480px){dialog{width:100%;margin:auto 0 0;max-height:96dvh;border-radius:20px 20px 0 0;padding-bottom:env(safe-area-inset-bottom)}main{padding:12px 16px}label{margin-bottom:9px}textarea{min-height:70px}header{padding:12px 16px}p{margin-bottom:10px}footer{margin-top:10px}#open{right:14px;width:50px;height:50px}}
    </style>
    <button id="open" aria-label="Geri bildirim gönder" aria-haspopup="dialog" title="Geri bildirim gönder">
      <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 3h12a3 3 0 0 1 3 3v9a3 3 0 0 1-3 3h-7l-6 4v-4a3 3 0 0 1-2-3V6a3 3 0 0 1 3-3Z"/><path d="M8 9h8M8 13h5"/></svg>
    </button>
    <dialog class="${chat ? 'chat' : ''}" aria-labelledby="title" lang="tr">
      <header><div><small id="brand"></small><h2 id="title">Geri bildirim</h2></div><button id="close" aria-label="Kapat">×</button></header>
      <main>
      <p id="notice">Yerel demo · Örnek bilgiler kullanın. Üniversiteye gönderilmez.</p>
      <form novalidate>
        <p id="choice" class="reply" hidden></p>
        ${firstSteps}
        <section hidden>
          ${chat ? '<p id="contact-prompt" class="bubble">Yanıtı iletebilmemiz için iletişim bilgilerinizi ekleyin.</p>' : ''}
          <label>Kullanıcı tipi<span class="required" aria-hidden="true"> *</span><select name="KullaniciTipiID" required></select></label>
          <div class="row"><label>Ad<span class="required" aria-hidden="true"> *</span><input name="TalepKisiAdi" autocomplete="given-name" required></label>
          <label>Soyad<span class="required" aria-hidden="true"> *</span><input name="TalepKisiSoyadi" autocomplete="family-name" required></label></div>
          <label>E-posta<span class="required" aria-hidden="true"> *</span><input type="email" name="TalepKisiEposta" autocomplete="email" required></label>
          <label>Telefon<span class="required" aria-hidden="true"> *</span><input type="tel" name="TalepKisiTelefon" autocomplete="tel" inputmode="tel" placeholder="0 532 123 45 67" required></label>
          <p id="summary"></p>
        </section>
        <p id="error" role="alert"></p>
        <footer><button type="button" id="back">Geri</button><button class="primary" id="next">Devam et · 1/2</button></footer>
      </form>
      <p id="pending" role="status"></p>
      <div id="result" hidden><p id="message" role="status"></p><button class="primary" id="done">Tamam</button></div>
      </main>
    </dialog>`;
    document.body.append(host);
    const $ = selector => root.querySelector(selector);
    const dialog = $('dialog'), form = $('form'), fields = form.elements;
    const steps = [...root.querySelectorAll('section')];
    for (const [key, list] of Object.entries(choices)) {
      const select = fields[key];
      select.add(new Option('Seçin',''));
      for (const [id,label] of Object.entries(list).sort((a,b)=>a[1].localeCompare(b[1],'tr')))
        select.add(new Option(label,id));
    }
    $('#brand').textContent = 'İŞYS · ' + site;
    $('#notice').hidden = chat || !demo;
    if (chat) {
      fields.BirimID.setAttribute('aria-describedby', 'routing-prompt');
      fields.Aciklama.setAttribute('aria-describedby', 'message-prompt');
      fields.KullaniciTipiID.setAttribute('aria-describedby', 'contact-prompt');
    }
    const titles = chat
      ? ['Alternatif versiyon*', 'Birim ve konu', 'Talep açıklaması', 'İletişim bilgileri']
      : ['Geri bildirim', 'İletişim bilgileri'];
    const sendLabel = demo ? 'Demoda gönder' : 'Gönder';
    const lastStep = steps.length - 1;
    let step = 0;
    let context;
    let invalidField;
    const missing = {
      type: 'Bir talep türü seçin.',
      BirimID: 'Talebi ileteceğiniz birimi seçin.',
      KonuID: 'Bir konu seçin.',
      Aciklama: 'Talebinizi açıklayın.',
      KullaniciTipiID: 'Kullanıcı tipinizi seçin.',
      TalepKisiAdi: 'Adınızı yazın.',
      TalepKisiSoyadi: 'Soyadınızı yazın.',
      TalepKisiEposta: 'E-posta adresinizi yazın.',
      TalepKisiTelefon: 'Telefon numaranızı yazın.',
    };
    function clearError() {
      $('#error').textContent = '';
      invalidField?.removeAttribute('aria-invalid');
      invalidField?.removeAttribute('aria-errormessage');
      invalidField = null;
    }
    function validationMessage(control) {
      const {validity, name} = control;
      if (validity.valueMissing) return missing[name];
      if (validity.typeMismatch) return 'Geçerli bir e-posta adresi yazın. Örnek: ad@ornek.com';
      if (validity.customError) return control.validationMessage;
      return 'Bu alanı kontrol edip tekrar deneyin.';
    }
    function focusStep() {
      const section = steps[step];
      (invalidField || section.querySelector('input:checked') ||
        section.querySelector('input,select,textarea')).focus();
    }
    function show(i) {
      step = i;
      steps.forEach((section,j) => { section.hidden = j !== i; });
      $('#back').hidden = i === 0;
      $('#next').textContent = i === lastStep ? sendLabel : `Devam et · ${i + 1}/${steps.length}`;
      $('#title').textContent = titles[i];
      $('#choice').hidden = !chat || i === 0;
      $('#choice').textContent = fields.type.value;
      $('#summary').textContent = chat ? fields.Aciklama.value :
        fields.type.value + ' · ' + fields.Aciklama.value;
      clearError();
      dialog.scrollTop = 0;
      if (dialog.open) focusStep();
    }
    $('#open').onclick = () => {
      const url = new URL(location.href);
      if (demo && config.source) {
        try {
          const source = new URL(config.source, location.href);
          if (['https:', 'http:'].includes(source.protocol)) url.href = source.href;
        } catch {
          // A broken demo override should leave the form usable.
        }
      }
      context = {site, pageUrl:url.origin+url.pathname, pageTitle:document.title};
      dialog.showModal();
      if (!$('#result').hidden) $('#done').focus();
      else if (!$('#next').disabled) focusStep();
    };
    $('#back').onclick = () => show(step - 1);
    $('#close').onclick = () => dialog.close();
    $('#done').onclick = () => {
      dialog.close();
      $('#result').hidden = true;
      form.hidden = false;
      show(0);
    };
    const phone = fields.TalepKisiTelefon;
    phone.addEventListener('input', () => {
      let digits = phone.value.replace(/\D/g, '');
      let cursor = phone.value.slice(0, phone.selectionStart).replace(/\D/g, '').length;
      const country = digits.match(/^(0090|90)(?=\d{10}$)/);
      if (country) {
        digits = digits.slice(country[0].length);
        cursor -= country[0].length;
      }
      if (digits && !digits.startsWith('0')) {
        digits = '0' + digits;
        cursor++;
      }
      phone.value = [digits.slice(0,1), digits.slice(1,4), digits.slice(4,7),
        digits.slice(7,9), digits.slice(9)].filter(Boolean).join(' ');
      let position = 0;
      while (cursor > 0 && position < phone.value.length) {
        if (phone.value[position++] !== ' ') cursor--;
      }
      phone.setSelectionRange(position, position);
      phone.setCustomValidity(digits && digits.length !== 11
        ? 'Numara 0 ile birlikte 11 rakam olmalı. Örnek: 0 532 123 45 67' : '');
    });
    phone.addEventListener('beforeinput', event => {
      const start = phone.selectionStart;
      if (start !== phone.selectionEnd) return;
      if (event.inputType === 'deleteContentBackward' && phone.value[start - 1] === ' ') {
        phone.setSelectionRange(start - 2, start);
      }
      if (event.inputType === 'deleteContentForward' && phone.value[start] === ' ') {
        phone.setSelectionRange(start, start + 2);
      }
    });
    form.oninput = e => {
      if (invalidField?.name === e.target.name) clearError();
    };
    show(0);
    fields.dosyaurl.onchange = e => e.target.setCustomValidity(e.target.files[0]?.size > 5*1024*1024 ? 'En fazla 5 MB seçin.' : '');
    form.onsubmit = async e => {
      e.preventDefault();
      if ($('#next').disabled) return;
      for (const control of steps[step].querySelectorAll('input,select,textarea')) {
        if (control.validity.valid) continue;
        clearError();
        invalidField = control;
        control.setAttribute('aria-invalid', 'true');
        control.setAttribute('aria-errormessage', 'error');
        $('#error').textContent = validationMessage(control);
        control.focus();
        return;
      }
      if (step < lastStep) return show(step + 1);
      const data = new FormData(form);
      data.set('TalepKisiTelefon', phone.value.replace(/\D/g, ''));
      if (!fields.dosyaurl.files.length) data.delete('dosyaurl');
      for (const [key,value] of Object.entries({...context, ...getClientInfo()})) data.set(key,value);
      $('#next').disabled = $('#back').disabled = true;
      form.setAttribute('aria-busy', 'true');
      $('#next').textContent = 'Gönderiliyor…';
      clearError();
      steps[step].inert = true;
      $('#pending').textContent = 'Talebiniz gönderiliyor…';
      try {
        let id;
        if (demo) {
          id = 'DEMO-' + crypto.randomUUID().slice(0,8).toUpperCase();
          host.dispatchEvent(new CustomEvent('isys-demo',{detail:{id,data},bubbles:true}));
        } else {
          const response = await fetch(config.endpoint,{method:'POST',body:data,signal:AbortSignal.timeout(20000)});
          if (!response.ok) throw Error();
          id = (await response.json()).id;
          if (!id) throw Error();
        }
        form.hidden = true;
        $('#result').hidden = false;
        $('#title').textContent = demo ? 'Demo tamamlandı' : 'Talebiniz alındı';
        $('#message').textContent = (demo ? 'Örnek talep numarası · ' : 'Talep numaranız · ') + id;
        form.reset();
        fields.dosyaurl.setCustomValidity('');
        $('#summary').textContent = '';
        if (dialog.open) $('#done').focus();
      } catch {
        $('#error').textContent = 'Gönderim doğrulanamadı. Bilgileriniz formda duruyor.';
      } finally {
        $('#next').disabled = $('#back').disabled = false;
        form.removeAttribute('aria-busy');
        steps[step].inert = false;
        $('#pending').textContent = '';
        $('#next').textContent = sendLabel;
      }
    };
  }
  if (document.body) mount();
  else document.addEventListener('DOMContentLoaded',mount,{once:true});
})();
