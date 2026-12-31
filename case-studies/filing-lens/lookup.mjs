// Runs Filing Lens in the browser on a saved copy of public SEC data.
import {research} from './engine.mjs'

const EXAMPLES = [
  ['NVIDIA, before the filing', 'NVDA', '2024', '2024-02-20', 'Diluted EPS'],
  ['NVIDIA, first filing', 'NVDA', '2024', '2024-02-21', 'Diluted EPS'],
  ['NVIDIA, after the split', 'NVDA', '2024', '2025-02-26', 'Diluted EPS'],
  ['Apple free cash flow', 'AAPL', '2025', '2025-11-01', 'Free cash flow']
]
const NAMES = {NVDA: 'NVIDIA', AAPL: 'Apple', MSFT: 'Microsoft'}

export const amount = value => Math.abs(value) >= 1e9
  ? '$' + (value / 1e9).toLocaleString('en-US', {maximumFractionDigits: 3}) + ' billion'
  : value.toLocaleString('en-US', {style: 'currency', currency: 'USD'})
export const day = iso => new Date(iso + 'T00:00:00Z').toLocaleDateString('en-US',
  {month: 'short', day: 'numeric', year: 'numeric', timeZone: 'UTC'})

function el(tag, text, className) {
  const node = document.createElement(tag)
  if (text) node.textContent = text
  if (className) node.className = className
  return node
}

function draw(target, r, ask) {
  if (r.status === 'hold') {
    target.replaceChildren(el('p', 'No answer', 'state'), el('p', r.reason, 'note'))
    target.firstChild.dataset.state = 'review'
    return
  }
  const reading = el('div', '', 'reading')
  reading.append(el('strong', amount(r.value)), el('span', r.label.toLowerCase() + ', ' + NAMES[r.ticker] + ' fiscal ' + r.year))
  const facts = el('dl')
  const add = (term, value) => {
    const line = el('div'), dd = el('dd')
    dd.append(value)
    line.append(el('dt', term), dd)
    facts.append(line)
  }
  add('Year ended', day(r.periodEnd))
  add('Filing made public', day(r.filed))
  if (r.formula) r.evidence.forEach(e => add(e.metric === 'cash' ? 'Operating cash' : 'Minus equipment and property', amount(e.val)))
  const link = el('a', 'Open the SEC filing')
  link.href = r.evidence[0].url
  add('Source', link)
  target.replaceChildren(reading, facts)
}

export function start(root, data, model, ontology) {
  const form = root.querySelector('form')
  const target = root.querySelector('#lookup-result')
  const choices = root.querySelector('.tool-choices')
  const look = () => {
    const ask = Object.fromEntries(new FormData(form))
    draw(target, research(ask, data, model, ontology), ask)
    const now = [ask.ticker, ask.year, ask.asOf, ask.query].join()
    EXAMPLES.forEach((x, i) => choices.children[i].setAttribute('aria-pressed', String(x.slice(1).join() === now)))
  }
  EXAMPLES.forEach(([label, ticker, year, asOf, query]) => {
    const button = el('button', label)
    button.type = 'button'
    button.addEventListener('click', () => {
      Object.entries({ticker, year, asOf, query}).forEach(([k, v]) => { form.elements[k].value = v })
      look()
    })
    choices.append(button)
  })
  form.addEventListener('submit', event => { event.preventDefault(); look() })
  look()
  root.querySelector('.workbench').hidden = false
}

if (typeof document !== 'undefined') {
  const root = document.querySelector('#lookup')
  const load = name => fetch(new URL('./' + name + '.json', import.meta.url)).then(r => r.ok ? r.json() : Promise.reject(r.status))
  Promise.all(['facts', 'model', 'ontology'].map(load)).then(parts => start(root, ...parts)).catch(() => {
    root.append(el('p', 'The lookup didn’t load. The three saved answers are at the top of this page.'))
  })
}
