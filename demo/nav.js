// Only the local demo server adds this to the copied pages: a way back to the list of
// examples. It is not part of the widget.
(() => {
  const chat = new URLSearchParams(location.search).get('gorunum') === 'sohbet';
  const host = document.createElement('estu-demo-nav');
  const root = host.attachShadow({mode: 'open'});
  root.innerHTML = `
  <style>
  :host{all:initial;position:fixed;z-index:2147483000;left:max(16px,env(safe-area-inset-left));bottom:max(16px,env(safe-area-inset-bottom));font:600 13px/1 system-ui,sans-serif}
  a{display:block;color:#fff;text-decoration:none;padding:11px 15px;border-radius:999px;background:#192439eb;box-shadow:0 6px 20px #19243940;white-space:nowrap}
  a:hover{background:#192439}
  a:focus-visible{outline:3px solid #2973c3;outline-offset:2px}
  </style>
  <a href="/${chat ? '?gorunum=sohbet' : ''}">← Örnekler</a>`;
  document.body.append(host);
})();
