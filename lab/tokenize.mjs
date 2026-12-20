// Precompute token counts per independent document. Only the counts ship.
// o200k_base segmentation and vocabulary checksum from OpenAI tiktoken (MIT).
import {readFileSync, writeFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
import {format} from './engine.mjs';
const raw = readFileSync(process.argv[2]);
assert.equal(createHash('sha256').update(raw).digest('hex'),
             '446a9538cb6c348e3516120d7c08b09f57c36495e2acfffe59a5bf8b0cfb1a2d');
const ranks = new Map(raw.toString().trim().split('\n').map(row => {
  const [word,id] = row.split(' ');
  return [Buffer.from(word,'base64').toString('latin1'), Number(id)];
}));
// All corpus text is ASCII. Equivalent to the o200k_base Unicode pattern on this subset.
const pieces = /[^\r\nA-Za-z0-9]?[A-Z]*[a-z]+(?:'[sStT]|'[rR][eE]|'[vV][eE]|'[mM]|'[lL][lL]|'[dD])?|[^\r\nA-Za-z0-9]?[A-Z]+[a-z]*(?:'[sStT]|'[rR][eE]|'[vV][eE]|'[mM]|'[lL][lL]|'[dD])?|[0-9]{1,3}| ?[^\sA-Za-z0-9]+[\r\n/]*|\s*[\r\n]+|\s+(?!\S)|\s+/g;
function count(s) {
  assert(/^[\x00-\x7f]+$/.test(s));
  const parts = s.match(pieces);
  assert.equal(parts.join(''), s);
  let n = 0;
  for (const part of parts) {
    const bytes = [...part];
    for (;;) {
      let best = Infinity, at = -1;
      for (let i=0; i<bytes.length-1; i++) {
        const r = ranks.get(bytes[i]+bytes[i+1]);
        if (r < best) { best = r; at = i; }
      }
      if (at === -1) break;
      bytes.splice(at,2,bytes[at]+bytes[at+1]);
    }
    n += bytes.length;
  }
  return n;
}
assert.equal(count('antidisestablishmentarianism'),6);
const corpus = JSON.parse(readFileSync(new URL('corpus.json',import.meta.url)));
const out = Object.fromEntries(corpus.map(d=>[d[0],count(format(d))]));
writeFileSync(new URL('counts.json',import.meta.url),JSON.stringify(out,null,2)+'\n');
