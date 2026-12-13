// Use the vendor widget when the demo operator supplies a UserWay account.
(() => {
  const box = document.createElement('div');
  const ui = box.attachShadow({mode:'open'});
  ui.innerHTML = `
    <style>
      :host{all:initial;font:15px system-ui}
      button{font:inherit;background:white;color:#173868;padding:10px;border:1px solid #cbd5e1;border-radius:10px;cursor:pointer}
      button[aria-pressed=true]{background:#173868;color:white}
      #access{position:fixed;bottom:calc(20px + env(safe-area-inset-bottom));right:max(20px,env(safe-area-inset-right));background:#174a92;color:white;z-index:2147483599;display:grid;place-items:center;width:56px;height:56px;border-radius:50%;border:2px solid white;box-shadow:0 4px 14px #0003}
      [popover]{position:fixed;margin:auto 18px calc(90px + env(safe-area-inset-bottom)) auto;padding:16px;border:none;border-radius:14px;box-shadow:0 6px 30px #17255438}
      strong{display:block;margin-bottom:10px}
      @media(max-width:480px){#access{right:14px;width:50px;height:50px}}
    </style>
    <button id="access" popovertarget="tools" aria-label="Erişilebilirlik seçenekleri (yerel demo)">
      <svg width="30" height="30" viewBox="0 0 32 32" aria-hidden="true"><circle cx="16" cy="5" r="3" fill="white"/><path d="M4 10Q16 14 28 10M16 13V19L10 29M16 19L22 29" stroke="white" stroke-width="3.4" stroke-linecap="round" fill="none"/></svg>
    </button>
    <div popover id="tools"><strong>Erişilebilirlik · Demo</strong>
      <button aria-pressed="false">Kontrast</button>
      <button aria-pressed="false">Bağlantıları vurgula</button>
    </div>`;
  const effects = ['body > :is(header,main,footer,div):not(:last-child){filter:contrast(1.35)}','a[href]{text-decoration:underline!important;text-decoration-thickness:2px!important}'];
  ui.querySelectorAll('#tools button').forEach((b,i)=>{
    const style = document.createElement('style');
    document.head.append(style);
    b.onclick = ()=>{
      const active = b.getAttribute('aria-pressed') !== 'true';
      b.setAttribute('aria-pressed',String(active));
      style.textContent = active ? effects[i] : '';
    };
  });
  document.body.append(box);
  const account = window.estuDemoUserWayAccount;
  if (account) {
    const script = document.createElement('script');
    script.src = 'https://cdn.userway.org/widget.js';
    script.dataset.account = account;
    script.dataset.position = '3';
    script.dataset.size = 'large';
    script.dataset.color = '#870c0c';
    script.dataset.type = '1';
    script.dataset.mobile = 'true';
    script.async = true;
    // Wait for the vendor launcher before removing the working local fallback.
    const observer = new MutationObserver(() => {
      if (document.querySelector('iframe[name="userway"], .uwy')) {
        box.remove();
        observer.disconnect();
      }
    });
    observer.observe(document.body, {childList:true, subtree:true});
    setTimeout(() => observer.disconnect(), 12000);
    document.body.append(script);
  }
})();
