// Capacities are decimal. Each estimate is a scenario, never an invoice.
export function estimate(kind, volume, factor) {
  if (![volume, factor].every(x => Number.isFinite(x) && x >= 0)) throw new RangeError('Check the scenario inputs')
  switch (kind) {
    case 'payments': {
      const hours = volume * 190.961 / 3600000
      return [hours * factor, hours.toFixed(3) + ' CPU hours at 10,000 orders per batch', 'monthly CPU cost']
    }
    case 'filing-lens': {
      const requests = Math.max(0, volume - 10) * 0.30
      const cpu = Math.max(0, volume * factor - 30) * 0.02
      return [5 + requests + cpu, '$5 base + $' + requests.toFixed(2) + ' requests + $' + cpu.toFixed(2) + ' CPU', 'monthly plan cost']
    }
    case 'market-data': {
      const gb = (304777 / 2063) * volume * factor / 1000
      return [gb * 0.02, gb.toLocaleString('en-US', {maximumFractionDigits: 2}) + ' GB retained at $0.02 per GB-month', 'monthly storage cost']
    }
    case 'agent': {
      const tokens = (3856 - 601) / 8 * volume / 1e6
      return [tokens * factor, tokens.toFixed(2) + ' million fewer document tokens at the 90-token limit', 'monthly input cost avoided in this scenario']
    }
    default: throw new Error('Unknown study')
  }
}

export function enableGuide(root) {
  const buttons = [...root.querySelectorAll('[data-select]')]
  const panels = [...root.querySelectorAll('[data-view]')]
  function select(index) {
    panels.forEach((panel, i) => { panel.hidden = i !== index })
    buttons.forEach((button, i) => button.setAttribute('aria-pressed', String(i === index)))
  }
  buttons.forEach((button, i) => button.addEventListener('click', () => select(i)))
  select(buttons.findIndex(b => b.getAttribute('aria-pressed') === 'true'))
  root.querySelector('.choices').hidden = false
  const sliders = [...root.querySelectorAll('input[type=range]')]
  function refresh() {
    const numbers = sliders.map(slider => {
      const n = Number(slider.value)
      const text = slider.dataset.unit === 'rate' ? '$' + n.toFixed(2) : n.toLocaleString('en-US')
      slider.setAttribute('aria-valuetext', text)
      root.querySelector('#value-' + slider.id).textContent = text
      return n
    })
    const [price, units, caption] = estimate(root.dataset.case, ...numbers)
    root.querySelector('#cost').textContent = price.toLocaleString('en-US', {
      style: 'currency', currency: 'USD', maximumFractionDigits: price < 0.1 ? 5 : 2
    })
    root.querySelector('#units').textContent = units
    root.querySelector('#caption').textContent = caption
  }
  sliders.forEach(slider => slider.addEventListener('input', refresh))
  refresh()
  root.querySelector('.controls').hidden = false
}
if (typeof document !== 'undefined') enableGuide(document.querySelector('main[data-case]'))
