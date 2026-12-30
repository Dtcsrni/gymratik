"""Pruebas del reintento de arranque sin temporizadores de fondo permanentes."""

import json
import subprocess
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "startup-retry.js"


class StartupRetryTests(unittest.TestCase):
    def run_node(self, assertions: str) -> None:
        script = r"""
const assert = require('node:assert/strict');
class Events {
  constructor() { this.listeners = new Map(); }
  addEventListener(type, callback) {
    const callbacks = this.listeners.get(type) || new Set();
    callbacks.add(callback);
    this.listeners.set(type, callbacks);
  }
  removeEventListener(type, callback) { this.listeners.get(type)?.delete(callback); }
  emit(type) { for (const callback of this.listeners.get(type) || []) callback(); }
}
const timers = new Map();
let nextTimerId = 1;
const windowEvents = new Events();
global.document = Object.assign(new Events(), { hidden: false });
global.window = Object.assign(windowEvents, {
  setTimeout(callback, delay) {
    const id = nextTimerId++;
    timers.set(id, { callback, delay });
    return id;
  },
  clearTimeout(id) { timers.delete(id); },
});
Object.defineProperty(global, 'navigator', { configurable: true, value: { onLine: false } });
require(__SCRIPT__);
const fireNextTimer = async () => {
  const [id, timer] = timers.entries().next().value || [];
  assert.ok(id, 'se esperaba un reintento programado');
  timers.delete(id);
  timer.callback();
  await new Promise(resolve => setImmediate(resolve));
};
(async () => {
__ASSERTIONS__
})().catch(error => { console.error(error); process.exitCode = 1; });
""".replace("__SCRIPT__", json.dumps(str(SCRIPT))).replace("__ASSERTIONS__", assertions)
        result = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_retries_on_foreground_or_connection_and_cancels_while_hidden(self):
        self.run_node(r"""
document.hidden = true;
let attempts = 0;
let completed = false;
const stop = window.GymratikStartupRetry.start({
  attempt: async () => { attempts += 1; },
  isComplete: () => completed,
  onComplete() { completed = true; },
});
assert.equal(timers.size, 0, 'offline and hidden must not schedule wakeups');
navigator.onLine = true;
window.emit('online');
assert.equal(attempts, 0, 'a hidden page must not retry on connection');
document.hidden = false;
document.emit('visibilitychange');
await new Promise(resolve => setImmediate(resolve));
assert.equal(attempts, 1, 'returning to foreground retries immediately');
assert.deepEqual([...timers.values()].map(timer => timer.delay), [30000]);
document.hidden = true;
document.emit('visibilitychange');
assert.equal(timers.size, 0, 'backgrounding cancels the pending retry');
stop();
""")

    def test_backoff_grows_and_stops_after_success(self):
        self.run_node(r"""
navigator.onLine = true;
let attempts = 0;
let completionCalls = 0;
const stop = window.GymratikStartupRetry.start({
  async attempt() { attempts += 1; },
  isComplete: () => attempts >= 3,
  onComplete() { completionCalls += 1; },
});
assert.deepEqual([...timers.values()].map(timer => timer.delay), [30000]);
await fireNextTimer();
assert.deepEqual([...timers.values()].map(timer => timer.delay), [60000]);
await fireNextTimer();
assert.deepEqual([...timers.values()].map(timer => timer.delay), [120000]);
await fireNextTimer();
assert.equal(attempts, 3);
assert.equal(completionCalls, 1);
assert.equal(timers.size, 0);
assert.equal(window.listeners.get('online').size, 0);
assert.equal(document.listeners.get('visibilitychange').size, 0);
stop();
assert.equal(completionCalls, 1);
""")

    def test_retry_backoff_caps_at_five_minutes(self):
        self.run_node(r"""
navigator.onLine = true;
const stop = window.GymratikStartupRetry.start({
  async attempt() {},
  isComplete: () => false,
  onComplete() { assert.fail('no debe completarse'); },
});
const delays = [];
for (let index = 0; index < 6; index += 1) {
  delays.push([...timers.values()][0].delay);
  await fireNextTimer();
}
assert.deepEqual(delays, [30000, 60000, 120000, 240000, 300000, 300000]);
stop();
assert.equal(timers.size, 0);
""")


if __name__ == "__main__":
    unittest.main()
