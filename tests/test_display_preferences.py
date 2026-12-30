"""Contratos de la preferencia local de presentación de Gymratik."""

import json
import subprocess
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "display-preferences.js"


class DisplayPreferencesTests(unittest.TestCase):
    def test_shared_display_styles_pause_animations_when_page_is_hidden(self):
        styles = (ROOT / "display-mode.css").read_text(encoding="utf-8")
        self.assertIn(':root[data-page-hidden="true"] *', styles)
        self.assertIn("animation-play-state: paused !important", styles)

    def test_persisted_lite_mode_is_applied_during_startup(self):
        script = r"""
const assert = require('node:assert/strict');
const values = new Map([['gymratik-display-mode-v1', 'lite']]);
global.document = { documentElement: { dataset: {} } };
global.CustomEvent = class CustomEvent {};
global.window = {
  localStorage: {
    getItem(key) { return values.get(key) ?? null; },
    setItem(key, value) { values.set(key, String(value)); },
  },
  addEventListener() {},
  dispatchEvent() { return true; },
};
require(__SCRIPT__);
assert.equal(window.GymratikDisplayPreferences.getMode(), 'lite');
assert.equal(document.documentElement.dataset.powerMode, 'lite');
""".replace("__SCRIPT__", json.dumps(str(SCRIPT)))
        result = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_full_is_default_lite_persists_and_storage_events_sync(self):
        script = r"""
const assert = require('node:assert/strict');
const values = new Map();
const listeners = new Map();
const events = [];
global.document = { documentElement: { dataset: {} } };
global.CustomEvent = class CustomEvent {
  constructor(type, options = {}) { this.type = type; this.detail = options.detail; }
};
global.window = {
  localStorage: {
    getItem(key) { return values.get(key) ?? null; },
    setItem(key, value) { values.set(key, String(value)); },
  },
  addEventListener(type, callback) { listeners.set(type, callback); },
  dispatchEvent(event) { events.push(event); return true; },
};
require(__SCRIPT__);
const preference = window.GymratikDisplayPreferences;
assert.equal(preference.getMode(), 'full');
assert.equal(document.documentElement.dataset.powerMode, 'full');
listeners.get('storage')({ key: 'gymratik-display-mode-v1' });
assert.equal(preference.getMode(), 'full');
values.set('gymratik-display-mode-v1', 'unexpected-mode');
listeners.get('storage')({ key: 'gymratik-display-mode-v1' });
assert.equal(preference.getMode(), 'full');
assert.equal(preference.setMode('lite'), true);
assert.equal(values.get('gymratik-display-mode-v1'), 'lite');
assert.equal(document.documentElement.dataset.powerMode, 'lite');
assert.equal(events.at(-1).type, 'gymratik:display-mode-change');
assert.equal(events.at(-1).detail.mode, 'lite');
const eventCountBeforeUnrelatedStorage = events.length;
listeners.get('storage')({ key: 'unrelated-key' });
assert.equal(events.length, eventCountBeforeUnrelatedStorage);
assert.equal(preference.getMode(), 'lite');
values.set('gymratik-display-mode-v1', 'full');
listeners.get('storage')({ key: 'gymratik-display-mode-v1' });
assert.equal(preference.getMode(), 'full');
assert.equal(document.documentElement.dataset.powerMode, 'full');
window.localStorage.setItem = () => { throw new Error('storage disabled'); };
assert.equal(preference.setMode('lite'), false);
assert.equal(preference.getMode(), 'lite');
assert.equal(document.documentElement.dataset.powerMode, 'lite');
assert.equal(events.at(-1).type, 'gymratik:display-mode-change');
""".replace("__SCRIPT__", json.dumps(str(SCRIPT)))
        result = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_blocked_local_storage_read_keeps_full_mode_default(self):
        script = r"""
const assert = require('node:assert/strict');
global.document = { documentElement: { dataset: {} } };
global.CustomEvent = class CustomEvent {};
global.window = {
  localStorage: { getItem() { throw new Error('storage disabled'); } },
  addEventListener() {},
  dispatchEvent() { return true; },
};
require(__SCRIPT__);
assert.equal(window.GymratikDisplayPreferences.getMode(), 'full');
assert.equal(document.documentElement.dataset.powerMode, 'full');
""".replace("__SCRIPT__", json.dumps(str(SCRIPT)))
        result = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
