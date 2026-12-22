// Render three precise Open Graph illustrations. Run with Node, Inkscape,
// ImageMagick and the same DM Sans and DM Mono faces as the portfolio.
import {readFileSync,writeFileSync,mkdtempSync,rmSync} from 'node:fs'
import {fileURLToPath} from 'node:url'
import {tmpdir} from 'node:os'
import {join} from 'node:path'
import {execFileSync} from 'node:child_process'
import {createHash} from 'node:crypto'
import assert from 'node:assert/strict'
import {report} from '../impact/history.mjs'
import {investigate} from '../lab/agent.mjs'

const path=fileURLToPath(new URL('../',import.meta.url))
const read=f=>readFileSync(join(path,f),'utf8')
const write=(f,v)=>writeFileSync(join(path,f),v)
const origin='https://narendranathe.github.io'
const white='#f8faf4',green='#c7fa76',mint='#a6cdc3',pink='#ffb296',line='#365c58',paper='#0c282b'
const escape=s=>s.replaceAll('&','&amp;').replaceAll('"','&quot;').replaceAll('<','&lt;')
const text=(x,y,s,size,color=white,kind='bold',anchor='start')=>
  `<text x="${x}" y="${y}" fill="${color}" font-family="${kind==='mono'?'DM Mono':'DM Sans'}" font-weight="${kind==='bold'?700:400}" text-anchor="${anchor}" font-size="${size}" letter-spacing="${size>50?-2:0}">${escape(s)}</text>`
const rect=(x,y,w,h,r,color)=>`<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${r}" fill="${color}"/>`
const row=(y,left,right,color=white)=>text(710,y,left,30,color,'mono')+text(1094,y,right,32,color,'bold','end')
const cards=[
  {name:'history',dir:'impact',tag:'SQL DEMO',title:'Why did two payments add up to twice the money?',
   desc:'Change one join and check the total. The payments are fictional. The 66 to 1.4 second comparison comes from a separate test with identical results.',
   lines:['Two payments.','Why is the','total $600?'],footer:'Try both joins on the same two payments.',
   alt:'A $120 payment and a $180 payment total $600 if each is counted twice. Including the year in the join restores the correct $300 total.',
   plot:text(710,205,'TWO PAYMENTS',24,mint,'mono')+text(711,265,'$120  +  $180',49)+rect(710,296,385,2,0,line)+row(362,'Code only','$600',pink)+row(427,'Code + year','$300',green)},
  {name:'agent',dir:'lab',tag:'DATA AGENT',title:'Can a data agent spot the extra $320?',
   desc:'A report shows $1,280 for four orders worth $960. Follow the agent as it compares order IDs and checks which amount to publish.',
   lines:['Where did the','extra $320','come from?'],footer:'Follow the agent as it checks four sample orders.',
   alt:'The sample report shows $1,280 across five rows. Four unique orders add up to $960. The agent catches a repeated $320.',
   plot:text(710,199,'5 JOINED ROWS',24,mint,'mono')+text(1094,205,'$1,280',37,pink,'bold','end')+rect(710,226,384,24,5,pink)+text(710,319,'4 ORDER IDs',24,mint,'mono')+text(1094,325,'$960',37,green,'bold','end')+rect(710,347,288,24,5,green)+text(710,438,'One order counted twice',30)},
  {name:'recovery',dir:'case-studies/postmortems/failed-reload',tag:'PRODUCTION RECOVERY',title:'One missing fix led me to 15 databases',
   desc:'How I checked 13 maintenance batches, planned a phased recovery with IT and retried three failed reloads. All 15 databases were back on schedule that evening.',
   lines:['One client','missed a fix.','Who else did?'],footer:'How IT and I restored all 15 databases in one day.',
   alt:'One report led to 15 affected databases. Three reloads needed a retry. All 15 were back on schedule that evening.',
   plot:text(710,205,'DATABASES RESTORED',23,mint,'mono')+text(705,303,'15 of 15',83,green)+Array.from({length:15},(_,i)=>rect(710+26*i,333,20,42,4,green)).join('')+text(710,440,'Three needed a retry',32)}
]
assert.deepEqual([report(false).total,report(true).total],[600,300])
const examples=JSON.parse(read('lab/router.json'))
const a=investigate(examples.revenue[0],examples,{lines:2})
assert.match(a.headline,/1,280/)
assert.match(a.detail,/320.*960/)
assert.match(read(cards[2].dir+'/index.html'),/all 15 databases in one day/i)
const work=mkdtempSync(join(tmpdir(),'profile-cards-'))
try {
 for (const c of cards) {
  const file=c.dir+'/index.html',image='static/share-'+c.name+'.jpg'
  const art=`<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="630" viewBox="0 0 1200 630">
  <title>${escape(c.title)}</title><desc>${escape(c.alt)}</desc>
  ${rect(0,0,1200,630,0,paper)}
  ${rect(73,66,45,45,10,green)}<path d="M86 99V78l19 21V78" fill="none" stroke="${paper}" stroke-width="4"/>
  ${text(139,101,'Narendranath Edara',34)}
  ${text(1128,98,c.tag,25,mint,'mono','end')}
  ${c.lines.map((s,i)=>text(69,236+i*100,s,76,i===2?green:white)).join('')}
  ${rect(664,144,470,340,24,'#153a3a')}${c.plot}
  ${rect(73,515,1054,2,0,line)}${text(72,581,c.footer,33,white,'regular')}
  </svg>`
  const svg=join(work,c.name+'.svg'),png=join(work,c.name+'.png')
  writeFileSync(svg,art)
  execFileSync('inkscape',[svg,'--export-filename='+png])
  execFileSync('convert',[png,'-strip','-sampling-factor','4:4:4','-quality','93',join(path,image)])
  const v=createHash('sha256').update(readFileSync(join(path,image))).digest('hex').slice(0,8)
  const tags={type:'article',title:c.title,url:origin+'/'+c.dir+'/',description:c.desc,image:origin+'/'+image+'?v='+v,'image:width':'1200','image:height':'630','image:alt':c.alt}
  const meta=Object.entries(tags).map(([k,v])=>`<meta property="og:${k}" content="${escape(v)}">`).join('\n')
  const html=read(file).replace(/<meta property="og:[^>]*>\s*/g,'').replace(/(<link rel="canonical"[^>]*>)\s*/,'$1\n'+meta+'\n')
  assert.equal((html.match(/property="og:image"/g)||[]).length,1)
  write(file,html)
  console.log(c.name,v)
 }
} finally {rmSync(work,{force:true,recursive:true})}
