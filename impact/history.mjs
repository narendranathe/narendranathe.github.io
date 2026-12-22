// Independent teaching data. Amounts are integer dollars.
// A code can have a different description in each reporting year.
export const payments = [
  {id:101, year:2024, code:'B7', amount:120},
  {id:102, year:2025, code:'B7', amount:180}
]
export const descriptions = [
  {code:'B7', year:2024, label:'Bonus'},
  {code:'B7', year:2025, label:'Shift bonus'}
]

export function report(byYear, entries=payments, labels=descriptions) {
  const rows = entries.flatMap(p => labels
    .filter(d => d.code === p.code && (!byYear || d.year === p.year))
    .map(d => ({...p, label:d.label, wrong:d.year !== p.year})))
  return {rows, total:rows.reduce((sum,p)=>sum+p.amount,0)}
}

if (typeof document !== 'undefined') {
  const lab=document.getElementById('history-lab')
  const buttons=[...lab.querySelectorAll('button[data-key]')]
  function draw(byYear) {
    buttons.forEach(b=>b.setAttribute('aria-pressed', String((b.dataset.key==='year')===byYear)))
    const {rows,total}=report(byYear)
    const tbody=lab.querySelector('tbody')
    tbody.replaceChildren()
    for (const row of rows) {
      const tr=tbody.insertRow()
      for (const value of [row.year, row.label, '$'+row.amount, row.wrong?'Wrong year':'Match'])
        tr.insertCell().textContent=value
      if(row.wrong)tr.className='wrong'
    }
    lab.querySelector('code').textContent='ON p.code = d.code'+(byYear?' AND p.year = d.year':'')
    lab.querySelector('output').textContent=rows.length+' rows · $'+total
    lab.querySelector('.finding').textContent=byYear?
      'Each payment matches one description. The rename keeps the old label on the 2024 payment and the new label on the 2025 payment.':
      'Each payment matched both descriptions. Add the year to the join and check the total again.'
  }
  buttons.forEach(b=>b.addEventListener('click',()=>draw(b.dataset.key==='year')))
  draw(false)
  lab.hidden=false
}
