// These diagrams play back synthetic fixtures. The full examples live in the projects below.
(() => {
  const reduce = window.matchMedia('(prefers-reduced-motion: reduce)');
  const bills = runs.budget.history;
  const money = cents => '$' + (cents / 100).toFixed(0);
  const cases = {
    refunds: [
      [0,    'Both customers asked for a refund.'],
      [320,  'Which came first, receipt or inspection?'],
      [1670, 'B42’s check came before it arrived.'],
      [2640, 'A17 qualifies. B42 needs a new inspection.'],
      [4750, 'B42 passes a new inspection after arrival.'],
      [5780, 'Both now qualify. Each customer gets $84.']
    ],
    renewals: [
      [0,    'I set aside $12 for a subscription.'],
      [1280, 'The renewal email raises the bill to $19.'],
      [3310, 'The debit clears the $19 reserve.'],
      [5300, 'Same bank ID. One $19 debit. $231 left.']
    ]
  };

  function render(name, stage, animate) {
    const root = document.getElementById('anim-' + name);
    if (!root) return;
    root.querySelector('.case-note').textContent = cases[name][stage][1];
    for (const node of root.querySelectorAll('[data-step]')) {
      const index = Number(node.dataset.step);
      const held = node.hasAttribute('data-until');
      const expired = held && stage >= Number(node.dataset.until);
      const wait = stage < index && (held || (name === 'refunds' && index >= 3));
      node.classList.toggle('case-pending', stage < index);
      node.classList.toggle('case-future', expired || wait);
      node.classList.toggle('case-shown', !expired && stage >= index);
      node.classList.toggle('case-land', animate && stage === index);
    }
    if (name !== 'renewals') return;
    for (const node of root.querySelectorAll('[data-value]')) {
      const value = money(bills[stage][node.dataset.value + '_cents']);
      node.classList.remove('case-price');
      if (node.textContent === value) continue;
      node.textContent = value;
      if (animate && stage > 0) {
        void node.getBoundingClientRect();
        node.classList.add('case-price');
      }
    }
  }
  // One clock drives both diagrams. The controls also work while a scene is in progress.
  const stage = document.querySelector('.showcase');
  const tabs = [...stage.querySelectorAll('[data-scene]')];
  const cycle = stage.querySelector('.cycle');
  const frames = tabs.map(b => document.getElementById(b.getAttribute('aria-controls')));
  let selected = 0, elapsed = 0, last = 0, cue = -1, paused = false, rotating = true;
  let visible = true, request;
  function schedule() {
    cancelAnimationFrame(request);
    if (visible && !paused && !reduce.matches && !document.hidden) {
      last = performance.now();
      request = requestAnimationFrame(tick);
    }
  }
  function update() {
    const name = tabs[selected].dataset.scene;
    if (!cases[name]) return;
    const current = cases[name].filter(([t]) => t <= elapsed).length - 1;
    if (current !== cue) {
      render(name, current, !reduce.matches && current > 0);
      cue = current;
    }
  }
  function tick(now) {
    elapsed += Math.max(0, now - last);
    last = now;
    update();
    if (elapsed >= 10500 && rotating && !stage.matches(':focus-within, :hover')) {
      select((selected + 1) % tabs.length);
      return;
    }
    if (rotating || elapsed < 6600) request = requestAnimationFrame(tick);
  }
  function pause(stop) {
    paused = stop;
    const label = paused ? 'Play animations' : 'Pause animations';
    cycle.title = label;
    cycle.setAttribute('aria-label', label);
    cycle.querySelector('path').setAttribute('d', paused ? 'M3 1l11 7-11 7z' : 'M3 2h3v12H3zM10 2h3v12h-3z');
    stage.classList.toggle('paused', paused);
    schedule();
  }
  function select(index) {
    selected = index;
    tabs.forEach((button, i) => {
      button.setAttribute('aria-pressed', String(index === i));
      frames[i].classList.toggle('offstage', index !== i);
      frames[i].hidden = false;
      frames[i].inert = index !== i;
    });
    cue = -1;
    elapsed = reduce.matches ? 6500 : 0;
    update();
    if (tabs[index].dataset.scene === 'stock') {
      const pipe = frames[index].querySelector('.pipe');
      pipe.classList.remove('moving');
      void pipe.getBoundingClientRect();
      pipe.classList.add('moving');
    }
    pause(false);
  }
  function choose(index) {
    rotating = false;
    select(index);
  }
  tabs.forEach((b, i) => b.addEventListener('click', () => choose(i)));
  stage.querySelectorAll('[data-replay-case]').forEach(b => b.addEventListener('click', () => choose(selected)));
  for (const b of stage.querySelectorAll('#deliver,#restore')) b.addEventListener('click', () => {
    rotating = false;
    pause(false);
  });
  cycle.addEventListener('click', () => {
    if (paused && !rotating && elapsed >= 6500) select(selected);
    else pause(!paused);
  });
  reduce.addEventListener('change', () => select(selected));
  document.addEventListener('visibilitychange', schedule);
  if ('IntersectionObserver' in window) new IntersectionObserver(entries => {
    visible = entries[0].isIntersecting;
    schedule();
  }).observe(stage);
  stage.querySelector('.scenes').hidden = false;
  select(0);
})();
