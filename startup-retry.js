(() => {
  'use strict';

  const INITIAL_DELAY_MS = 30_000;
  const MAX_DELAY_MS = 5 * 60_000;

  function start({ attempt, isComplete, onComplete }) {
    if (typeof attempt !== 'function' || typeof isComplete !== 'function' || typeof onComplete !== 'function') {
      throw new TypeError('Startup retry requires attempt, isComplete, and onComplete callbacks.');
    }

    let delayMs = INITIAL_DELAY_MS;
    let timerId = 0;
    let running = false;
    let stopped = false;

    const clearPendingRetry = () => {
      if (!timerId) return;
      window.clearTimeout(timerId);
      timerId = 0;
    };

    const stop = () => {
      if (stopped) return;
      stopped = true;
      clearPendingRetry();
      window.removeEventListener('online', retryWhenOnline);
      document.removeEventListener('visibilitychange', retryWhenVisible);
    };

    const complete = () => {
      if (stopped || !isComplete()) return false;
      stop();
      onComplete();
      return true;
    };

    const schedule = () => {
      clearPendingRetry();
      if (stopped || running || document.hidden || !navigator.onLine || isComplete()) return;
      timerId = window.setTimeout(() => {
        timerId = 0;
        void run();
      }, delayMs);
      delayMs = Math.min(delayMs * 2, MAX_DELAY_MS);
    };

    const run = async () => {
      if (stopped || running || document.hidden || !navigator.onLine) return;
      if (complete()) return;
      running = true;
      try {
        await attempt();
      } catch (error) {
        console.error('No se pudo reintentar la preparación offline.', error);
      } finally {
        running = false;
      }
      if (complete()) return;
      schedule();
    };

    function retryWhenOnline() {
      delayMs = INITIAL_DELAY_MS;
      clearPendingRetry();
      void run();
    }

    function retryWhenVisible() {
      if (document.hidden) {
        clearPendingRetry();
        return;
      }
      delayMs = INITIAL_DELAY_MS;
      clearPendingRetry();
      void run();
    }

    window.addEventListener('online', retryWhenOnline, { passive: true });
    document.addEventListener('visibilitychange', retryWhenVisible, { passive: true });
    if (!complete()) schedule();
    return stop;
  }

  window.GymratikStartupRetry = Object.freeze({ start });
})();
