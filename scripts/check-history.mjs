import assert from 'node:assert/strict'
import {report, payments, descriptions} from '../impact/history.mjs'
assert.deepEqual([report(false).total,report(true).total],[600,300])
assert.equal(report(false).rows.filter(x=>x.wrong).length,2)
assert.deepEqual(report(true).rows.map(x=>[x.id,x.label]),[[101,'Bonus'],[102,'Shift bonus']])
assert.deepEqual(report(true, payments, [...descriptions].reverse()), report(true))
assert.equal(report(true, payments, [...descriptions, {...descriptions[0],code:'A1'}]).total,300)
assert.equal(report(true, payments, [...descriptions, {...descriptions[0],year:2026}]).total,300)
assert.equal(report(true, []).total,0)
console.log('History join demo passed seven checks')
