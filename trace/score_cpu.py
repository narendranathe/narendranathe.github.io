"""CPU-only constrained scoring for Qwen2.5 7B Instruct Q4_K_M GGUF, no HTTP listener."""
import struct, sys, json, time
from pathlib import Path
import numpy as np
from tokenizers import Tokenizer, models, pre_tokenizers, Regex

path=Path(sys.argv[1])
f=path.open('rb')
def val(fmt):
    return struct.unpack('<'+fmt, f.read(struct.calcsize('<'+fmt)))[0]
def string():
    return f.read(val('Q')).decode()
def item(t):
    if t==8: return string()
    if t==9:
        tp=val('I')
        return [item(tp) for _ in range(val('Q'))]
    return val(['B','b','H','h','I','i','f','?','','','Q','q','d'][t])
if f.read(4)!=b'GGUF' or val('I')!=3: raise ValueError('Expected GGUF v3')
n,m=val('Q'),val('Q')
meta={string():item(val('I')) for _ in range(m)}
spec={}
for i in range(n):
    k=string()
    dims=[val('Q') for _ in range(val('I'))][::-1]
    spec[k]=(dims,val('I'),val('Q'))
start=(f.tell()+31)//32*32
expected={'block_count':28,'embedding_length':3584,'attention.head_count':28,
          'attention.head_count_kv':4,'feed_forward_length':18944,'rope.freq_base':1000000.0}
if any(meta.get('qwen2.'+key)!=value for key,value in expected.items()) or meta.get('tokenizer.ggml.pre')!='qwen2':
    raise ValueError('Requires Qwen2.5 7B Instruct')
if any(t[1] not in (0,12,14) for t in spec.values()) or spec['output.weight'][0]!=[152064,3584]:
    raise ValueError('Expected float32, Q4_K and Q6_K tensors in Q4_K_M')
if len(sys.argv)<3:
    print({k:v for k,v in meta.items() if k.startswith('qwen') or k in ['tokenizer.ggml.pre','general.name']})
    print(list(spec.items())[:15],set(i[1] for i in spec.values()))
    print(meta['tokenizer.ggml.tokens'][151643:151649])
    sys.exit()
vocab=meta["tokenizer.ggml.tokens"]
tok=Tokenizer(models.BPE({v:i for i,v in enumerate(vocab)}, [tuple(x.split(' ')) for x in meta["tokenizer.ggml.merges"]]))
tok.pre_tokenizer=pre_tokenizers.Sequence([pre_tokenizers.Split(Regex(r"(?i:'s|'t|'re|'ve|'m|'ll|'d)|[^\r\n\p{L}\p{N}]?\p{L}+|\p{N}| ?[^\s\p{L}\p{N}]+[\r\n]*|\s*[\r\n]+|\s+(?!\S)|\s+"),behavior="isolated"),pre_tokenizers.ByteLevel(add_prefix_space=False,use_regex=False)])
def encode(s): return tok.encode(s).ids
raw=np.memmap(path,mode='r',dtype=np.uint8)
def weight(key,ids=None):
    dims,typ,pos=spec[key]
    off=start+pos
    if typ==0: return np.frombuffer(raw,dtype='<f4',count=np.prod(dims),offset=off).reshape(dims)
    cols=dims[1]
    size={12:144,14:210}[typ]
    a=np.frombuffer(raw,dtype='u1',count=np.prod(dims)//256*size,offset=off).reshape(dims[0],-1,size)
    a=(a if ids is None else a[ids]).reshape(-1,size)
    if typ==12:
        d=a[:,:4].view('<f2').astype('f')
        s=a[:,4:16].reshape(-1,3,4)
        scales=np.concatenate([s[:,0]&63,(s[:,2]&15)|((s[:,0]>>6)<<4)],1)
        mins=np.concatenate([s[:,1]&63,(s[:,2]>>4)|((s[:,1]>>6)<<4)],1)
        q=a[:,16:].reshape(-1,4,32)
        z=np.stack([q&15,q>>4],axis=2).reshape(-1,8,32).astype('f')
        z*=(scales*d[:,0:1])[:,:,None]
        z-=(mins*d[:,1:])[:,:,None]
    elif typ==14:
        low=a[:,:128].reshape(-1,2,64)
        high=a[:,128:192].reshape(-1,2,32)
        l=np.concatenate([low&15,low>>4],axis=2)
        h=np.concatenate([high&3,(high>>2)&3,(high>>4)&3,high>>6],axis=2)
        z=(l|(h<<4)).reshape(-1,16,16).astype('f')
        z-=32
        z*=(a[:,192:208].view('i1')*a[:,208:].view('<f2').astype('f'))[:,:,None]
    return z.reshape(-1,cols)
def norm(x,w):
    return (x/np.sqrt(np.mean(x*x,axis=-1,keepdims=True)+1e-6))*w
def solve(prompt,labels):
    ids=[151644]+encode("system\nYou are a careful analyst. Reply with just the letter of the correct option.")+[151645]+encode("\n")+[151644]+encode("user\n"+prompt)+[151645]+encode("\n")+[151644]+encode("assistant\n")
    if not 0<len(ids)<=1024: raise ValueError('Prompt must be 1 to 1024 tokens')
    ans=[encode(x) for x in labels]
    if not ans or any(len(a)!=1 for a in ans): raise ValueError('Use single-token choices')
    x=weight("token_embd.weight",ids)
    n=len(ids)
    rot=np.outer(np.arange(n),1e6**(-np.arange(0,128,2)/128)).astype('f')[None,:,:]
    c,s=np.cos(rot),np.sin(rot)
    def rope(x):
        a,b=x[:,:,:64],x[:,:,64:]
        return np.concatenate([a*c-b*s,b*c+a*s],axis=-1)
    for i in range(28):
        def w(name,kind="weight"):return weight("blk.%s.%s.%s"%(i,name,kind))
        t=norm(x,w("attn_norm"))
        def p(name):return (t@w(name).T+w(name,"bias")).reshape(n,-1,128).transpose(1,0,2)
        q,k,v=rope(p("attn_q")),rope(p("attn_k")),p("attn_v")
        a=(q@k.repeat(7,axis=0).transpose(0,2,1))/np.float32(128**0.5)
        a+=np.triu(np.full((n,n),-1e9,dtype='f'),k=1)
        a=np.exp(a-a.max(-1,keepdims=True))
        a/=a.sum(-1,keepdims=True)
        att=(a@v.repeat(7,axis=0)).transpose(1,0,2).reshape(n,-1)
        x+=att@w('attn_output').T
        t=norm(x,w('ffn_norm'))
        gate=t@w('ffn_gate').T
        x+=((gate/(1+np.exp(-np.clip(gate,-70,70))))*(t@w('ffn_up').T))@w('ffn_down').T
    scores=weight("output.weight",[a[0] for a in ans])@norm(x[-1],weight("output_norm.weight"))
    if not np.all(np.isfinite(scores)): raise ValueError('Non-finite logits')
    return dict(choice=labels[scores.argmax()],promptTokens=n,completionTokens=1,logits={k:round(float(v),4) for k,v in zip(labels,scores)})
for line in sys.stdin:
    request=json.loads(line)
    t=time.monotonic()
    result=solve(request["prompt"],request["labels"])
    print(json.dumps({**result,"elapsedMs":round((time.monotonic()-t)*1000)}),flush=True)
