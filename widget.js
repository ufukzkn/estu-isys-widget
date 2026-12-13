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
    #source{background:#f4f6f9;padding:11px 13px;border-radius:12px}
    label{display:block;font-size:13px;font-weight:600;margin-bottom:12px;min-width:0;flex:1}
    input,select,textarea{font-weight:400;display:block;width:100%;min-width:0;margin-top:5px;padding:10px;border:1px solid #cbd2dc;background:white;border-radius:9px;font-size:16px}
    textarea{resize:vertical;min-height:90px}
    input[type=file]{font-size:13px}
    footer{margin-top:16px}
    .primary{flex:1;background:var(--accent);color:white}
    #error{color:#a61938}
    @media(max-width:480px){dialog{width:100%;margin:auto 0 0;max-height:96dvh;border-radius:20px 20px 0 0;padding-bottom:env(safe-area-inset-bottom)}main{padding:12px 16px}label{margin-bottom:9px}textarea{min-height:70px}header{padding:12px 16px}p{margin-bottom:10px}footer{margin-top:10px}#open{right:14px;width:50px;height:50px}}
    </style>
    <button id="open" aria-label="Geri bildirim gönder" aria-haspopup="dialog" title="Geri bildirim gönder">
      <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 3h12a3 3 0 0 1 3 3v9a3 3 0 0 1-3 3h-7l-6 4v-4a3 3 0 0 1-2-3V6a3 3 0 0 1 3-3Z"/><path d="M8 9h8M8 13h5"/></svg>
    </button>
    <dialog aria-labelledby="title" lang="tr">
      <header><div><small id="brand"></small><h2 id="title">Geri bildirim</h2></div><button id="close" aria-label="Kapat">×</button></header>
      <main>
      <p id="source"></p>
      <p id="notice">Yerel demo · Örnek bilgiler kullanın. Üniversiteye gönderilmez.</p>
      <form>
        <section>
          <label>Talep türü<select name="type" required><option value="">Seçin</option><option>Bilgi Talebi</option><option>İstek</option><option>Memnuniyet</option><option>Öneri</option><option>Şikayet</option></select></label>
          <label>Birim<select name="BirimID" required></select></label>
          <label>Konu<select name="KonuID" required></select></label>
          <label>Açıklama<textarea name="Aciklama" maxlength="4000" placeholder="Ne iletmek istersiniz?" required></textarea></label>
          <label>Dosya (isteğe bağlı, en fazla 5 MB)<input type="file" name="dosyaurl"></label>
        </section>
        <section hidden>
          <label>Kullanıcı tipi<select name="KullaniciTipiID" required></select></label>
          <div class="row"><label>Ad<input name="TalepKisiAdi" autocomplete="given-name" required></label>
          <label>Soyad<input name="TalepKisiSoyadi" autocomplete="family-name" required></label></div>
          <label>E-posta<input type="email" name="TalepKisiEposta" autocomplete="email" required></label>
          <label>Telefon<input type="tel" name="TalepKisiTelefon" autocomplete="tel" placeholder="05221234567" pattern="0[0-9]{10}" required></label>
          <p id="summary"></p>
          <p>Sayfa adresi, tarayıcı, işletim sistemi ve cihaz türü talebe eklenir.</p>
        </section>
        <p id="error" role="alert"></p>
        <footer><button type="button" id="back">Geri</button><button class="primary" id="next">Devam et · 1/2</button></footer>
      </form>
      <div id="result" hidden role="status"><p id="message"></p><button class="primary" id="done">Tamam</button></div>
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
    $('#notice').hidden = !demo;
    let step, context;
    function show(i) {
      step = i;
      steps.forEach((section,j)=>{
        section.hidden = j !== i;
        section.querySelectorAll('input,textarea,select').forEach(el=>el.disabled = section.hidden);
      });
      $('#back').hidden = !i;
      $('#next').textContent = i ? (demo ? 'Demoda gönder' : 'Gönder') : 'Devam et · 1/2';
      $('#title').textContent = i ? 'İletişim bilgileri · 2/2' : 'Geri bildirim';
      $('#summary').textContent = fields.type.value + ' · ' + fields.Aciklama.value;
      $('#error').textContent = '';
      dialog.scrollTop = 0;
      if (dialog.open) steps[i].querySelector('select').focus();
    }
    $('#open').onclick = () => {
      if ($('#next').disabled) return dialog.showModal();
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
      $('#source').textContent = 'Kaynak sayfa · '+context.pageTitle;
      $('#source').title = context.pageUrl;
      form.hidden = false;
      $('#result').hidden = true;
      show(0);
      dialog.showModal();
    };
    $('#back').onclick = () => show(0);
    $('#close').onclick = $('#done').onclick = () => dialog.close();
    fields.dosyaurl.onchange = e => e.target.setCustomValidity(e.target.files[0]?.size > 5*1024*1024 ? 'En fazla 5 MB seçin.' : '');
    form.onsubmit = async e => {
      e.preventDefault();
      if (!step) return show(1);
      if ($('#next').disabled) return;
      const data = new FormData(form);
      for (const input of steps[0].querySelectorAll('select,textarea,input')) {
        if (input.type !== 'file') data.set(input.name,input.value);
        else if (input.files.length) data.set(input.name,input.files[0]);
      }
      for (const [key,value] of Object.entries({...context, ...getClientInfo()})) data.set(key,value);
      $('#next').disabled = $('#back').disabled = true;
      form.setAttribute('aria-busy', 'true');
      $('#next').textContent = 'Gönderiliyor…';
      $('#error').textContent = '';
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
        $('#done').focus();
      } catch {
        $('#error').textContent = 'Gönderim doğrulanamadı. Bilgileriniz formda duruyor.';
      } finally {
        $('#next').disabled = $('#back').disabled = false;
        form.removeAttribute('aria-busy');
        $('#next').textContent = demo ? 'Demoda gönder' : 'Gönder';
      }
    };
  }
  if (document.body) mount();
  else document.addEventListener('DOMContentLoaded',mount,{once:true});
})();
