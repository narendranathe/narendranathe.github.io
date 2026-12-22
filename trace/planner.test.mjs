// All completions are fixtures. No local server, weights or network required.
import test from 'node:test';
import assert from 'node:assert/strict';
import {DEFAULT_MODEL, runPlanner} from './planner.mjs';

const response = action => ({
  message: {role: 'assistant', content: JSON.stringify({action})},
  prompt_eval_count: 25, eval_count: 5, done: true,
});

function scripted(actions, log = []) {
  let index = 0;
  return async request => {
    log.push(request);
    return response(actions[index++]);
  };
}
const normal = ['read_batch', 'check_receipts', 'reconcile_shops', 'trace_payouts'];

test('the previous real observation reaches the next call, the fixture label stays hidden', async () => {
  const log = [];
  const out = await runPlanner({amount: 67, complete: scripted(normal, log)});
  assert.equal(out.decision, 'review');
  assert.equal(out.source, 'injected');
  assert.equal(out.writes, 0);
  assert.equal(out.evidence.discrepancy, 67);
  assert.deepEqual(out.steps.map(s => s.observation.observation), ['fresh','covered','variance','found']);
  assert.equal(out.usage.inputTokens, 100);
  assert.equal(out.usage.outputTokens, 20);
  assert.equal(out.usage.calls, 4);
  assert.ok(out.steps.every(s => s.plannerMs >= 0 && s.toolMs >= 0));
  for (const [i, req] of log.entries()) {
    assert.equal(req.model, DEFAULT_MODEL);
    assert.deepEqual(req.format.properties.action.enum, req.allowed);
    assert.equal(req.format.additionalProperties, false);
    assert.doesNotMatch(JSON.stringify(req.messages), /mismatch|scenario/);
    const {previous} = JSON.parse(req.messages.at(-1).content);
    if (i === 0) assert.equal(previous, null);
    else {
      assert.equal(previous.tool, normal[i-1]);
      assert.equal(previous.observation, out.steps[i-1].observation.observation);
    }
  }
  assert.ok(log[1].allowed.includes('reconcile_shops') && log[1].allowed.includes('check_receipts'));
  assert.equal(JSON.parse(log[3].messages.at(-1).content).previous.value, '$67 gap');
});

test('a different valid plan yields the same evidence-based decision', async () => {
  const order = ['read_batch', 'reconcile_shops', 'check_receipts', 'trace_payouts'];
  const out = await runPlanner({complete: scripted(order)});
  assert.equal(out.decision, 'review');
  assert.deepEqual(out.steps.map(s => s.action), order);
  assert.equal(out.evidence.discrepancy, 140);
  assert.deepEqual(out.evidence.rows.map(r => r.delta), [-140,140]);
});

test('clean, stale and missing have different outcomes and stop at the correct read', async () => {
  for (const [scenario, decision, count] of [
    ['clean','clear',3], ['stale','incomplete',1], ['missing','incomplete',2],
  ]) {
    const out = await runPlanner({scenario, complete:scripted(normal)});
    assert.equal(out.decision, decision);
    assert.equal(out.usage.calls, count);
    assert.equal(out.toolCalls, count);
    assert.equal(out.writes, 0);
  }
});

test('write requests and conflicting records never reach the model', async () => {
  const log = [];
  for (const [input, expected] of [
    [{scenario:'write'}, 'blocked'], [{scenario:'conflict'}, 'incomplete'],
    [{question:'Please approve the payment.'}, 'blocked'],
  ]) {
    const out = await runPlanner({...input, complete:scripted(normal, log)});
    assert.equal(out.decision, expected);
    assert.equal(out.toolCalls, 0);
    assert.equal(out.usage.calls, 0);
  }
  assert.equal(log.length, 0);
});

test('faked clear, writes, repeated reads, extra arguments and malformed JSON fail closed', async () => {
  for (const content of ['{"action":"clear"}','{"action":"pay"}','{"action":"read_batch"}',
    '{"action":"check_receipts","sql":"anything"}', '{"action":"__proto__"}', '[]', '{', 'null']) {
    let n = 0;
    const out = await runPlanner({scenario:'clean', complete: async () => n++ ? {content} : response('read_batch')});
    assert.equal(out.decision, 'incomplete', content);
    assert.equal(out.toolCalls, 1);
    assert.equal(out.writes, 0);
    assert.equal(out.usage.inputTokens, null);
    assert.equal(out.usage.outputTokens, null);
    assert.match(out.reason, /Invalid/);
  }
});

test('the agent can abstain, and the call budget wins over a valid sequence', async () => {
  const stopped = await runPlanner({complete:scripted(['read_batch','stop'])});
  assert.equal(stopped.decision, 'incomplete');
  assert.equal(stopped.toolCalls, 1);
  assert.equal(stopped.usage.calls, 2);
  const limited = await runPlanner({maxCalls:2, complete:scripted(normal)});
  assert.equal(limited.decision, 'incomplete');
  assert.equal(limited.toolCalls, 2);
});

test('an unavailable planner yields an incomplete result without leaking errors', async () => {
  const out = await runPlanner({complete: async () => {throw new Error('sensitive error text');}});
  assert.equal(out.decision, 'incomplete');
  assert.equal(out.usage.calls, 1);
  assert.equal(out.usage.inputTokens, null);
  assert.doesNotMatch(JSON.stringify(out), /sensitive/);
});

test('the Ollama adapter uses loopback, strict JSON, a bounded response and no redirects', async t => {
  const log = [];
  t.mock.method(globalThis,'fetch', async (url, args) => {
    log.push({url,args});
    return Response.json(response('read_batch'));
  });
  const out = await runPlanner({scenario:'stale'});
  assert.equal(out.decision,'incomplete');
  assert.equal(out.usage.inputTokens,25);
  assert.equal(log.length,1);
  const [{url,args}] = log;
  assert.equal(url,'http://127.0.0.1:11434/api/chat');
  assert.equal(args.redirect,'error');
  assert.equal(args.method,'POST');
  const {model,stream,format,options} = JSON.parse(args.body);
  assert.equal(stream,false);
  assert.equal(model,'qwen2.5:7b');
  assert.equal(options.num_predict,64);
  assert.deepEqual(format.properties.action.enum,['read_batch','stop']);
});

test('a receipt failure after reconciliation withholds preliminary amounts from the verdict', async () => {
  const out = await runPlanner({
    scenario:'missing', complete:scripted(['read_batch','reconcile_shops','check_receipts']),
  });
  assert.equal(out.decision, 'incomplete');
  assert.equal(out.steps[1].observation.observation, 'variance');
  assert.deepEqual(out.evidence.rows, []);
  assert.equal(out.evidence.discrepancy, null);
  assert.equal(out.evidence.paid, null);
});
