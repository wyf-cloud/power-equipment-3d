// Fullscreen the shared workbench so the original settings and canvas stay mounted.
export function installFullscreen(workbench, stage, after) {
  stage.id ||= 'viewer-stage';
  const button = document.createElement('button');
  button.id = 'fullscreen-toggle';
  button.type = 'button';
  button.setAttribute('role', 'switch');
  button.setAttribute('aria-controls', workbench.id);
  button.innerHTML = '<span class="switch-track" aria-hidden="true"></span><span>全屏</span>';
  after.after(button);

  let windowMode = false;
  let pending = false;
  let handledEscape = false;
  const lockedSiblings = [];
  const native = () => document.fullscreenElement === workbench;
  const mode = () => native() ? 'native' : windowMode ? 'window' : '';

  function sync() {
    const active = mode();
    if (active) workbench.dataset.fullscreen = active;
    else delete workbench.dataset.fullscreen;
    button.setAttribute('aria-checked', String(!!active));
    button.title = active ? '退出全屏（Esc）' : '全屏查看 3D 画面与展开设置';
  }

  function fitWindow(active) {
    windowMode = active;
    document.documentElement.classList.toggle('viewer-window-fullscreen', active);
    if (active) {
      // Page controls remain mounted, but cannot take focus behind the workbench.
      for (let branch = workbench; branch !== document.body; branch = branch.parentElement) {
        for (const sibling of branch.parentElement.children) {
          if (sibling === branch || !(sibling instanceof HTMLElement) || sibling.inert || sibling.matches('script,style,template')) continue;
          sibling.inert = true;
          lockedSiblings.push(sibling);
        }
      }
    } else {
      for (const sibling of lockedSiblings.splice(0)) sibling.inert = false;
    }
    sync();
  }

  async function setFullscreen(active) {
    if (pending || active === !!mode()) return;
    pending = true;
    button.setAttribute('aria-busy', 'true');
    try {
      if (windowMode) fitWindow(false);
      else if (native()) await document.exitFullscreen();
      else {
        // Call synchronously from the user's click before transient activation expires.
        if (document.fullscreenEnabled && typeof workbench.requestFullscreen === 'function') {
          try { await workbench.requestFullscreen(); }
          catch { if (!native()) fitWindow(true); }
        } else fitWindow(true);
      }
    } finally {
      pending = false;
      button.removeAttribute('aria-busy');
      sync();
    }
  }

  function toggleFromControl() {
    // The browser can handle native Escape itself; keep the same switch reachable.
    setFullscreen(!mode()).catch(sync);
  }
  button.addEventListener('click', () => {
    button.focus({preventScroll: true});
    toggleFromControl();
  });
  // Product parameters are outside the workbench. Leave fullscreen before following their link.
  const specLink = workbench.querySelector('.product-spec-jump');
  specLink.addEventListener('click', async event => {
    if (!mode() || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    try {
      await setFullscreen(false);
      if (mode()) return;
      const hash = specLink.getAttribute('href');
      location.hash = hash;
      const target = document.getElementById(hash.slice(1));
      target?.scrollIntoView({block: 'start'});
      target?.focus({preventScroll: true});
    } catch { sync(); }
  });
  document.addEventListener('fullscreenchange', sync);
  window.addEventListener('keydown', event => {
    if (event.key !== 'Escape' || (!mode() && !(event.repeat && handledEscape))) return;
    // Closing fullscreen must not also stop the principle demo or exit drawer exploration.
    event.preventDefault();
    event.stopImmediatePropagation();
    if (!event.repeat) {
      handledEscape = true;
      button.focus({preventScroll: true});
      toggleFromControl();
    }
  }, true);
  window.addEventListener('keyup', event => { if (event.key === 'Escape') handledEscape = false; }, true);
  sync();
  return button;
}
