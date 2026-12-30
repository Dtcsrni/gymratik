(() => {
  const STORAGE_KEY = 'gymratik-display-mode-v1';
  const DEFAULT_MODE = 'full';
  const root = document.documentElement;
  let currentMode = DEFAULT_MODE;

  const normalizeMode = value => value === 'lite' ? 'lite' : DEFAULT_MODE;

  const readMode = () => {
    try {
      return normalizeMode(window.localStorage.getItem(STORAGE_KEY));
    } catch {
      return DEFAULT_MODE;
    }
  };

  const applyMode = mode => {
    currentMode = normalizeMode(mode);
    root.dataset.powerMode = currentMode;
  };

  const notifyModeChange = () => {
    window.dispatchEvent(new CustomEvent('gymratik:display-mode-change', {
      detail: { mode: currentMode },
    }));
  };

  applyMode(readMode());

  window.GymratikDisplayPreferences = Object.freeze({
    getMode: () => currentMode,
    setMode(mode) {
      applyMode(mode);
      try {
        window.localStorage.setItem(STORAGE_KEY, currentMode);
        notifyModeChange();
        return true;
      } catch {
        notifyModeChange();
        return false;
      }
    },
  });

  window.addEventListener('storage', event => {
    if (event.key !== STORAGE_KEY && event.key !== null) return;
    applyMode(readMode());
    notifyModeChange();
  });
})();
