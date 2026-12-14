// Only the local demo server adds this to the copied pages: a way back to the list of
// examples and a switch between the two layouts. It is not part of the widget.
(() => {
  const chat = new URLSearchParams(location.search).get('gorunum') === 'sohbet';
  const page = location.pathname;
  const host = document.createElement('estu-demo-nav');
  const root = host.attachShadow({mode: 'open'});
  root.innerHTML = `
  <style>
  :host{all:initial;position:fixed;z-index:2147483000;left:max(16px,env(safe-area-inset-left));bottom:max(16px,env(safe-area-inset-bottom));font:600 13px/1 system-ui,sans-serif}
  nav{display:flex;align-items:center;gap:4px;padding:4px;background:#192439eb;border-radius:999px;box-shadow:0 6px 20px #19243940}
  a{color:#fff;text-decoration:none;padding:9px 12px;border-radius:999px;white-space:nowrap}
  a:hover{background:#ffffff24}
  a:focus-visible{outline:2px solid #fff;outline-offset:1px}
  .switch{display:flex;padding:2px;background:#ffffff1a;border-radius:999px}
  .switch a{padding:7px 11px;color:#d3d9e3}
  .switch a[aria-current]{background:#fff;color:#192439}
  </style>
  <nav aria-label="Örnek sayfalar">
    <a href="/${chat ? '?gorunum=sohbet' : ''}">← Örnekler</a>
    <div class="switch" role="group" aria-label="Görünüm">
      <a href="${page}"${chat ? '' : ' aria-current="true"'}>Form</a>
      <a href="${page}?gorunum=sohbet"${chat ? ' aria-current="true"' : ''}>Sohbet</a>
    </div>
  </nav>`;
  document.body.append(host);
})();
