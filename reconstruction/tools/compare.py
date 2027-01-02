"""Run against isolated npm dependencies in the directory supplied as argument."""
from pathlib import Path
from statistics import median
from playwright.sync_api import sync_playwright
import gzip
import json
import subprocess
import sys

root = Path(sys.argv[1]).resolve()
bundler = root / 'node_modules/.bin/esbuild.cmd'
card = """
const buttonText = n => 'Serie ' + n + ' · 02:00'
"""
native = """
const button = document.createElement('button')
let count = 1
button.textContent = buttonText(count)
button.onclick = () => button.textContent = buttonText(++count)
document.body.append(button)
"""
component = """
function Card() {
  const [count, setCount] = useState(1)
  return h('button', { onClick: () => setCount(n => n + 1) }, buttonText(count))
}
render(h(Card), document.body)
"""
variants = {
    'native': native,
    'react': """import {createElement as h,useState} from 'react'
import {createRoot} from 'react-dom/client'
const render = (node, target) => createRoot(target).render(node)
""" + component,
    'preact': """import {h,render} from 'preact'
import {useState} from 'preact/hooks'
""" + component,
}
with sync_playwright() as pw:
    browser = pw.chromium.launch()
    print(browser.version)
    for name, code in variants.items():
        js = subprocess.run([str(bundler), '--bundle', '--minify', '--loader=ts'],
                            input=(card+code).encode(), cwd=root, check=True, capture_output=True).stdout
        results = []
        for _ in range(5):
            page = browser.new_page()
            page.set_content('<body><script>window.start=performance.now()</script><script>'+js.decode()+'</script>')
            results.append(page.evaluate("""async () => {
              const ready = () => new Promise(resolve => {
                const verify = () => document.querySelector('button') ? resolve() : requestAnimationFrame(verify)
                verify()
              })
              await ready()
              const button = document.querySelector('button')
              const before = performance.now()
              const changed = new Promise(resolve => new MutationObserver(() => resolve(performance.now())).observe(button,{subtree:true,childList:true,characterData:true}))
              button.click()
              const end = await changed
              if(button.textContent !== 'Serie 2 · 02:00') throw Error('serie')
              return [before - start, end - before]
            }"""))
            page.close()
        print(name, len(gzip.compress(js)), results, list(map(median,zip(*results))))
    browser.close()

\n