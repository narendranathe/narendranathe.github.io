import {test} from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync, existsSync} from 'node:fs'
import {fileURLToPath} from 'node:url'
import {estimate} from '../case-studies/guide.mjs'
import {evaluate} from '../lab/engine.mjs'
const path = p => fileURLToPath(new URL('..' + p, import.meta.url))
const read = p => readFileSync(path(p),'utf8')
const lab = file => JSON.parse(read('/lab/' + file + '.json'))
const configurations = [
  ['payments', 5, 10000, 0.05, 0.02652236],
  ['market-data', 3, 100, 30, 8.86409113],
  ['filing-lens', 3, 15, 7, 8],
  ['agent', 3, 100000, 1, 40.6875]
]
for (const [name, states, x, y, cost] of configurations) {
  test(name + ' navigation, example states and reproducibility', () => {
    const href = '/case-studies/' + name + '/'
    const html = read(href + 'index.html')
    for (const p of ['/index.html', '/case-studies/index.html', '/PROJECTS.md', '/sitemap.xml']) {
      assert.ok(read(p).includes(href), p + ' is missing ' + href)
    }
    assert.ok(html.includes('data-case="' + name + '"'))
    assert.equal(html.match(/<h1>/g).length, 1)
    const ids = [...html.matchAll(/\sid="([^"]+)"/g)].map(m => m[1])
    assert.equal(ids.length, new Set(ids).size)
    for (const match of html.matchAll(/(?:href="#|aria-controls=")([^"]+)"/g)) {
      assert.ok(ids.includes(match[1]), match[1])
    }
    assert.equal(html.match(/data-select=/g).length, states)
    assert.equal(html.match(/aria-pressed="true"/g).length, 1)
    assert.equal(html.match(/data-view /g).length, states)
    for (const match of html.matchAll(/(?:src|poster)="(\/[^"]+)"/g)) {
      assert.ok(existsSync(path(match[1].split('?')[0])), match[1])
    }
    if (html.includes('<video')) assert.ok(html.includes('<track kind="captions"'))
    for (const snippet of ['git clone https://github.com/', '/actions/runs/', 'Before going live', 'No billing', 'id="architecture"', 'id="estimate"', 'id="choices"', 'id="repeat"']) {
      assert.ok(html.includes(snippet), snippet)
    }
    const values = [...html.matchAll(/<input [^>]*type="range"[^>]* value="([0-9.]+)"/g)].map(m => Number(m[1]))
    assert.deepEqual(values,[x,y])
    assert.ok(Math.abs(estimate(name, ...values)[0]-cost) < 1e-7)
  })
}
test('hosting includes base plan and handles the two allowances independently', () => {
  assert.equal(estimate('filing-lens', 10, 3)[0], 5)
  assert.equal(estimate('filing-lens', 10, 4)[0], 5.2)
  assert.equal(estimate('filing-lens', 11, 2)[0], 5.3)
})
test('invalid dimensions cannot produce an estimate', () => {
  assert.throws(() => estimate('absent', 5, 8))
  for (const n of [-1,NaN,Infinity]) assert.throws(() => estimate('agent',100,n))
})
test('token estimate agrees with a fresh retrieval evaluation', () => {
  const inputs = ['questions','corpus','counts'].map(lab)
  const full = evaluate(...inputs,Infinity)
  const chosen = evaluate(...inputs,90)
  const tight = evaluate(...inputs,60)
  assert.deepEqual([full.complete,chosen.complete,tight.complete],[8,8,3])
  assert.equal(estimate('agent',inputs[0].length,1e6)[0], full.used-chosen.used)
})
test('cost scales with batches, retained days or question volume', () => {
  for (const [name,x,y] of [['payments',2,0.05],['agent',3000,1],['market-data',4,3]]) {
    assert.equal(estimate(name,x,y * 2)[0],estimate(name,2 * x,y)[0])
    assert.equal(estimate(name,x,0)[0],0)
  }
})
