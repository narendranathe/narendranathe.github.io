// Shared screen for the interactive trace and the recorded walkthrough.
// Each frame is a projection of the tool results that have arrived so far.
const esc=s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;');
const usd=n=>'$'+n.toLocaleString('en-US',{maximumFractionDigits:2});
const white='#f5f5f0', aqua='#86f1c6', dim='#c3d6cd', amber='#ffb379', line='#3b7566', base='#123f34';
const rect=(x,y,w,h,fill=line,r=0)=>`<rect x="${x}" y="${y}" width="${Math.max(0,w)}" height="${h}" rx="${r}" fill="${fill}"/>`;
const text=(x,y,s,size=25,color=white,bold=false,align='start',mono=false)=>`<text x="${x}" y="${y}" font-family="${mono?'Menlo,monospace':'Helvetica Neue,Arial,sans-serif'}" font-size="${size}" fill="${color}" font-weight="${bold?700:400}" text-anchor="${align}">${esc(s)}</text>`;
const dot=(x,y,r,c)=>`<circle cx="${x}" cy="${y}" r="${r}" fill="${c}"/>`;
const lineTo=(x,y,b,c,color,w=2)=>`<path fill="none" stroke="${color}" stroke-width="${w}" d="M${x} ${y}L${b} ${c}"/>`;
export function screen(out,step=out.calls,policy='Local policy') {
  const last=step===out.calls, current=out.trace[step-1], hasRows=out.trace.slice(0,step).some(t=>t.tool==='reconcile_shops');
  const warning=last&&out.status!=='clear';
  const heading=last?out.headline:current?.tool==='read_batch'?'The batch balances.':current?.tool==='check_receipts'?'Both charges have scores.':hasRows?'One shop is short.':'Checking what each shop got.';
  const sub=last?(out.status==='review'?('Birch got '+usd(out.discrepancy)+' extra. Send both records to review.'):out.status==='clear'?'Both charges have scores and the payouts match.':out.detail):
    !step?'Two shops. One settlement. Check the payout records.':current.tool==='read_batch'?'The processor paid $1,500. The ledger expected $1,500.':current.tool==='check_receipts'?'One score arrived twice. Each charge ID counts once.':'Follow the two payout IDs to find where the money went.';
  const subtitle=sub.length>70?sub.split('. ')[0]+'.':sub;
  const elements=[rect(0,0,960,544,base),dot(46,47,8,aqua),text(68,55,'Settlement agent',28,white,true),text(918,54,policy+'  /  B-071',21,dim,false,'end',true),rect(40,88,880,2),
    text(40,157,heading,49,warning?amber:white,true),text(42,204,subtitle,26,white)];
  if(hasRows) {
    elements.push(text(42,260,'SHOP',20,dim,false,'start',true),text(243,260,'PAID',20,dim,false,'start',true),text(740,260,'DUE',20,dim,false,'end',true),text(918,260,'DIFF',20,dim,false,'end',true));
    out.rows.forEach(({merchant,paid,due,delta},i)=>{
      const y=301+72*i;
      elements.push(text(40,y+10,merchant,30,white,true),text(242,y+10,usd(paid),27,white,true),rect(345,y-11,260,22,'#2c6a5b',4),rect(345,y-11,Math.min(paid,due)/1500*260,22,aqua,3));
      if(delta)elements.push(rect(345+Math.min(paid,due)/1500*260,y-11,Math.max(2,Math.abs(delta)/1500*260),22,amber,1));
      const tick=345+due/1500*260;
      elements.push(lineTo(tick,y-19,tick,y+19,white,3),text(740,y+10,usd(due),27,white,false,'end'),text(918,y+10,(delta<0?'−':delta>0?'+':'')+usd(Math.abs(delta)),29,delta?amber:aqua,true,'end'));
    });
  } else {
    const title=!step?(out.status==='blocked'?'Request denied':'Read-only tools'):current.label;
    const message=step?current.value:out.status==='blocked'?'0 calls':'USD';
    elements.push(rect(40,256,880,122,'#1c5546',10),text(65,331,title,34,white,true),text(891,331,message,34,warning?amber:aqua,true,'end'));
  }
  const steps=['Batch','Receipts','Shops','Payout IDs'];
  elements.push(rect(40,428,880,2));
  steps.forEach((label,i)=>{
    const x=[42,234,478,686][i],active=i<step;
    const color=active?aqua:dim;
    elements.push(dot(x+15,481,15,active?aqua:line),text(x+15,488,String(i+1),19,active?base:white,true,'middle'),text(x+43,490,label,25,color,true));
    if(i<3)elements.push(lineTo(x+[133,183,151][i],481,x+[167,219,183][i],481,line,3));
  });
  return `<svg xmlns="http://www.w3.org/2000/svg" width="960" height="544" viewBox="0 0 960 544" role="img" aria-label="${esc(heading+' '+subtitle)}">${elements.join('')}</svg>`;
}
