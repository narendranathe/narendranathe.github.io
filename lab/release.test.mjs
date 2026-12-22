import {readFileSync} from 'node:fs'
import assert from 'node:assert/strict'
import {test} from 'node:test'
import {evaluate} from './engine.mjs'
import {investigate} from './agent.mjs'
import {applyBatch, startReplay, replayStep, orders, correction, joinedOrders, revenue} from './release.mjs'
const read = file => JSON.parse(readFileSync(new URL(file+'.json',import.meta.url)))
test('agent and ledger agree, even with two orders for the same amount',()=>{
  for (let n=1;n<=5;n++) {
    const result=investigate('Why is revenue inflated?',read('router'),{lines:n})
    assert.equal(result.state,n===1?'pass':'hold')
    assert.equal(revenue(joinedOrders(n)),960+320*(n-1))
    assert.equal(result.trace[1].value,'$'+revenue(joinedOrders(n)).toLocaleString('en-US'))
    assert.match(result.detail,/\$960/)
  }
})
test('correction, duplicate delivery, conflicting revision, recovery',()=>{
  let a=startReplay(), b=replayStep(a,'correct'), c=replayStep(b,'retry'), d=replayStep(c,'conflict')
  assert.deepEqual([a.total,b.total,c.total,d.total],[960,990,990,990])
  assert.deepEqual([a.writes,b.writes,c.writes,d.writes],[4,1,0,0])
  assert.equal(c.repeats,4)
  assert.equal(d.reason,'conflict')
  assert.equal(d.history,c.history)
  assert.deepEqual(replayStep(d,'retry'),c)
  assert.deepEqual(replayStep(a,'conflict').rows,a.rows)
})
test('older versions cannot overwrite a newer amount, conflicts stop the whole batch',()=>{
  const a=applyBatch(new Map(),[correction])
  const b=applyBatch(a.history,[...orders].reverse())
  assert.equal(b.total,990)
  assert.equal(b.stale,1)
  const c=applyBatch(b.history,[{id:85,version:1,amount:10},{...orders[3], amount:15}])
  assert.equal(c.reason,'conflict')
  assert.equal(c.total,990)
  assert.equal(c.history,b.history)
  assert.equal(c.history.size,5)
  for (const bad of [null,{...correction,amount:-1},{...correction,version:1.2}])
    assert.equal(applyBatch(a.history,[bad]).reason,'invalid')
  assert.equal(applyBatch(b.history,[{id:91,version:1,amount:Number.MAX_SAFE_INTEGER}]).reason,'overflow')
})
test('88 drops the revenue definition, 89 is the smallest complete budget',()=>{
  const fixtures=['questions','corpus','counts'].map(read)
  const at=n=>evaluate(...fixtures,n)
  for(let n=0;n<89;n++) assert.ok(at(n).complete<8)
  assert.deepEqual(at(88).runs[0].missing,['orders'])
  assert.deepEqual([at(88).used,at(88).complete,at(89).used,at(89).complete,at(89).base],[557,7,601,8,3856])
})
test('10000 unique IDs, an out-of-order correction and a full retry',()=>{
  const batch=Array.from({length:10000},(_,i)=>({id:i+1,version:1,amount:i+1}))
  const a=applyBatch(new Map(),[{id:1,version:2,amount:2},...batch])
  const b=applyBatch(a.history,batch)
  assert.deepEqual([a.total,b.total,b.writes,b.repeats],[50005001,50005001,0,10000])
})
test('ambiguous and unsupported requests cannot pass a release check',()=>{
  for(const text of ['Is revenue stale?', 'Are sales figures fresh?', 'How late are fraud scores?',
    'Delete orders','Delete sales after the last update','Which revenue scores are missing?', 'Delete the sales report']) {
    const result=investigate(text,read('router'),{lines:1, lag:40, receipts:3})
    assert.equal(result.state,'review',text)
    assert.equal(result.trace.length,1,text)
  }
  for (const [text,config] of [['order revenue',{lines:0}],['freshness',{lag:-2}],['fraud scores',{receipts:6}],['stale feed',{}]]) {
    assert.equal(investigate(text,read('router'),config).state,'review')
  }
})
