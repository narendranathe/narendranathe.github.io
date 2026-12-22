import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {report, payments, descriptions} from '../impact/history.mjs'
assert.deepEqual([report(false).total,report(true).total],[600,300])
assert.equal(report(false).rows.filter(x=>x.wrong).length,2)
assert.deepEqual(report(true).rows.map(x=>[x.id,x.label]),[[101,'Bonus'],[102,'Shift bonus']])
assert.deepEqual(report(true, payments, [...descriptions].reverse()), report(true))
assert.equal(report(true, payments, [...descriptions, {...descriptions[0],code:'A1'}]).total,300)
assert.equal(report(true, payments, [...descriptions, {...descriptions[0],year:2026}]).total,300)
assert.equal(report(true, []).total,0)
// The article stylesheet has a pale header. The lab needs its own color pair.
const html=readFileSync(new URL('../impact/index.html',import.meta.url),'utf8')
const colors=html.match(/#history-lab thead\s*\{([^}]+)\}/)?.[1] || ''
function luminance(key) {
  const rgb = colors.match(new RegExp(key+'\\s*:\\s*#([a-f0-9]{6})','i'))?.[1]
  assert.ok(rgb,'Provide an explicit table heading '+key)
  return rgb.match(/../g).reduce((sum,x,i)=>{
    const c = parseInt(x,16)/255
    return sum+[.2126,.7152,.0722][i]*(c<=.04045?c/12.92:((c+.055)/1.055)**2.4)
  },0)
}
const [lo,hi]=[luminance('background'),luminance('color')].sort((a,b)=>a-b)
const contrast=(hi+.05)/(lo+.05)
assert.ok(contrast>=4.5,'Insufficient table header contrast')
console.log('History join demo passed seven data checks and heading contrast at '+contrast.toFixed(1)+':1')
