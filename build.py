"""Build the SPT 5.0 registration DLL from source with Python 3.10+."""
import struct as S
import uuid
from pathlib import Path
import xml.etree.ElementTree as ET
VERSION=ET.parse(Path(__file__).with_name('ModUmamusumeSkin.csproj')).findtext('PropertyGroup/Version')
ASSEMBLY_VERSION=(*map(int, VERSION.split('.')),0)
import hashlib


out=Path(__file__).resolve().parent/'dist'/'ModUmamusumeSkin'
out.mkdir(parents=True,exist_ok=True)
# ECMA-335 metadata heaps, table references and method signatures.
def ci(x):
 return bytes([x]) if x<128 else bytes([0x80|x>>8,x&255]) if x<16384 else bytes([0xc0|x>>24,(x>>16)&255,(x>>8)&255,x&255])
def heap(h,b):
 i=len(H[h]);H[h]+=b;return i
def st(s):return heap('#Strings',s.encode()+b'\0') if s else 0
def bl(b):return heap('#Blob',ci(len(b))+b) if b else 0
def us(s):
 b=s.encode('utf-16le')+b'\x00';return 0x70000000|heap('#US',ci(len(b))+b)
def row(t,*v):
 T.setdefault(t,[]).append(list(v));return len(T[t])
def tok(t,i):return t<<24|i
def rid(t):return t&0xffffff
def ar(n,vers=(0,0,0,0),pkt=''):
 return row(35,*vers,0,bl(bytes.fromhex(pkt)),st(n),0,0)
def tr(a,full):
 ns,_,n=full.rpartition('.');return tok(1,row(1,(a<<2)|2,st(n),st(ns)))
def coded(t):return ci((rid(t)<<2)|({1:1,2:0,27:2}[t>>24]))
def cl(t):return b'\x12'+coded(t)
def vt(t):return b'\x11'+coded(t)
def gen(t,*args):return b'\x15'+cl(t)+ci(len(args))+b''.join(args)
def ts(s):return tok(27,row(27,bl(s)))
def mr(p,n,sg):return tok(10,row(10,(rid(p)<<3)|{1:1,2:0,27:4}[p>>24],st(n),bl(sg)))
V=b'\x01';B=b'\x02';I=b'\x08';F=b'\x0c';STR=b'\x0e';OBJ=b'\x1c';PTR=b'\x18';VAR=b'\x13\x00';MVAR=b'\x1e\x00'
def sig(ret,*args,instance=True):return bytes([0x20 if instance else 0])+ci(len(args))+ret+b''.join(args)
def mem(p,n,ret,*args,instance=True):return mr(p,n,sig(ret,*args,instance=instance))
def spec(m,arg):return tok(43,row(43,(rid(m)<<1)|1,bl(b'\x0a\x01'+arg)))
class IL:
 def __init__(self):self.c=bytearray();self.labels={};self.fix=[];self.eh=[]
 def b(self,*x):self.c.extend(x);return self
 def op(self,o,t):self.b(o);self.c+=S.pack('<I',t);return self
 def i(self,n):
  if -1<=n<=8:return self.b(n+0x16)
  if -128<=n<128:return self.b(0x1f,n&255)
  self.b(0x20);self.c+=S.pack('<i',n);return self
 def f(self,n):self.b(0x22);self.c+=S.pack('<f',n);return self
 def s(self,s):return self.op(0x72,us(s))
 def call(self,t):return self.op(0x28,t)
 def cv(self,t):return self.op(0x6f,t)
 def new(self,t):return self.op(0x73,t)
 def sf(self,n):return self.op(0x80,fields[n])
 def lf(self,n):return self.op(0x7e,fields[n])
 def arg(self,n):return self.b(0x02+n) if n<4 else self.b(0x0e,n)
 def ld(self,n):return self.b(0x06+n) if n<4 else self.b(0x11,n)
 def store(self,n):return self.b(0x0a+n) if n<4 else self.b(0x13,n)
 def branch(self,o,l):self.b(o);self.fix.append((len(self.c),l));self.c+=bytes(4);return self
 def lab(self,l):assert l not in self.labels;self.labels[l]=len(self.c);return self
 def ret(self):return self.b(0x2a)
def start(name):
 global T,H,methods,bodies,fields,params
 T={};H={'#Strings':bytearray(b'\0'),'#US':bytearray(b'\0'),'#Blob':bytearray(b'\0'),'#GUID':bytearray(uuid.uuid5(uuid.NAMESPACE_DNS,name+'-'+VERSION).bytes_le)}
 methods={};bodies={};fields={};params={}
 row(0,0,st(name+'.dll'),1,0,0);row(32,0x8004,*ASSEMBLY_VERSION,0,0,st(name),0)
 row(2,0,st('<Module>'),0,0,1,1)
def typedef(n,base,flags=0x100101):
 ns,_,nm=n.rpartition('.');return tok(2,row(2,flags,st(nm),st(ns),(rid(base)<<2)|1,len(T.get(4,[]))+1,len(T.get(6,[]))+1))
def field(n,sg):
 t=tok(4,row(4,1 if n=='common' else 0x21,st(n if n=='common' else '<'+n+'>k__BackingField'),bl(b'\x06'+sg)));fields[n]=t;return t
def md(key,n,ret,*args,flags=0x86,instance=True,names=None):
 i=row(6,0,0,flags,st(n),bl(sig(ret,*args,instance=instance)),1);methods[key]=tok(6,i);params[i]=names or ['arg'+str(k) for k in range(len(args))];return methods[key]
def ca(parent,tag,ctor,val):row(12,(rid(parent)<<5)|tag,(rid(ctor)<<3)|3,bl(val))
def impl(typ,iface):row(9,rid(typ),(rid(iface)<<2)|1)
def ser(s):b=s.encode();return ci(len(b))+b
def generic(t,*args,value=False):return b'\x15'+(vt(t) if value else cl(t))+ci(len(args))+b''.join(args)
def finish(a,key,loc=(),stack=16):
 for off,label in a.fix:S.pack_into('<i',a.c,off,a.labels[label]-off-4)
 sigtok=tok(17,row(17,bl(b'\x07'+ci(len(loc))+b''.join(loc)))) if loc else 0
 body=bytearray(S.pack('<HHII',(0x3013 if loc else 0x3003)|(8 if a.eh else 0),stack,len(a.c),sigtok)+a.c)
 if a.eh:
  body+=bytes(-len(body)%4);size=4+24*len(a.eh);body+=b'\x41'+size.to_bytes(3,'little')
  for start,end,handler,hend,typ in a.eh:
   st0,en,ha,he=(a.labels[x] for x in (start,end,handler,hend))
   body+=S.pack('<IIIIII',0,st0,en-st0,ha,he-ha,typ)
 bodies[rid(methods[key])]=body
def write(name,out):
 for i,rec in enumerate(T[6],1):
  rec[5]=len(T.get(8,[]))+1
  for j,nm in enumerate(params[i],1):row(8,0,j,st(nm))
 sc={0:[2,2,2,2,2],1:[2,2,2],2:[4,2,2,2,2,2],4:[2,2,2],6:[4,2,2,2,2,2],8:[2,2,2],9:[2,2],10:[2,2,2],12:[2,2,2],17:[2],21:[2,2],23:[2,2,2],24:[2,2,2],27:[2],32:[4,2,2,2,2,4,2,2,2],35:[2,2,2,2,4,2,2,2,2],43:[2,2]}
 for k,col in [(9,0),(12,0),(21,0),(24,2)]:
  if k in T:T[k].sort(key=lambda x:x[col])
 assert all(len(h)<65536 for h in H.values());section=bytearray();RVA=0x2050
 for i in range(1,len(T[6])+1):
  section+=bytes(-len(section)%4);T[6][i-1][0]=RVA+len(section);section+=bodies[i]
 valid=sum(1<<t for t in T);table=bytearray(S.pack('<IBBBBQQ',0,2,0,0,1,valid,0x000016003301fa00))
 for t in sorted(T):table+=S.pack('<I',len(T[t]))
 for t in sorted(T):
  for r in T[t]:
   assert len(r)==len(sc[t]),(t,r,sc[t]);table+=b''.join(v.to_bytes(sz,'little') for v,sz in zip(r,sc[t],strict=True))
 streams={'#~':table,**H};streams={k:v+bytes(-len(v)%4) for k,v in streams.items()};version=b'v4.0.30319\0\0';root=bytearray(S.pack('<IHHII',0x424a5342,1,1,0,len(version))+version+S.pack('<HH',0,len(streams)))
 headers=[]
 for n,b in streams.items():
  nb=n.encode()+b'\0';nb+=bytes(-len(nb)%4);headers.append((len(root),n));root+=bytes(8)+nb
 for p,n in headers:
  root+=bytes(-len(root)%4);S.pack_into('<II',root,p,len(root),len(streams[n]));root+=streams[n]
 section+=bytes(-len(section)%4);meta_rva=RVA+len(section);section+=root
 # Standard PE32 wrapper, constructed without external template files.
 # Preserve the historical COFF timestamp and layout for byte-for-byte reproduction.
 newimp=((RVA+len(section)+0x100+3)//4)*4+3
 oldentry=newimp+83
 stub=bytearray(89)
 S.pack_into('<5I',stub,0,newimp+40,0,0,newimp+66,0x2000)
 S.pack_into('<I',stub,40,newimp+52)
 stub[54:66]=b'_CorDllMain\0'
 stub[66:78]=b'mscoree.dll\0'
 stub[83:]=b'\xff\x25'+S.pack('<I',0x10002000)
 tsz=((newimp-0x2000+len(stub)+0x1fff)//0x2000)*0x2000
 text=bytearray(tsz);rsrc=0x2000+tsz;rel=rsrc+0x2000
 S.pack_into('<II',text,0,newimp+52,0)
 S.pack_into('<IHHIII',text,8,72,2,5,meta_rva,len(root),1)
 text[RVA-0x2000:RVA-0x2000+len(section)]=section
 text[newimp-0x2000:newimp-0x2000+len(stub)]=stub
 header=bytearray(512)
 S.pack_into('<14H',header,0,0x5a4d,144,3,0,4,0,65535,0,184,0,0,0,64,0)
 S.pack_into('<I',header,60,128)
 dos=bytes.fromhex('0e 1f ba 0e 00 b4 09 cd 21 b8 01 4c cd 21')+b'This program cannot be run in DOS mode.\r\r\n$'
 header[64:64+len(dos)]=dos
 S.pack_into('<4sHHIIIHH',header,128,b'PE\0\0',0x14c,3,0xbdfad046,0,0,224,0x2022)
 opt=152
 S.pack_into('<HBB9I',header,opt,0x10b,48,0,tsz,0x600,0,oldentry,0x2000,rsrc,0x10000000,8192,512)
 S.pack_into('<6H4I2H6I',header,opt+40,4,0,0,0,4,0,0,rel+8192,512,0,3,0x8560,1048576,4096,1048576,4096,0,16)
 for i,addr,size in [(1,newimp,79),(5,rel,12),(12,8192,8),(14,8200,72)]:
  S.pack_into('<II',header,opt+96+i*8,addr,size)
 for i,(label,vsize,va,rawsize,raw,flags) in enumerate([
  (b'.text',newimp-8192+len(stub),8192,tsz,512,0x60000020),
  (b'.rsrc',0x344,rsrc,1024,512+tsz,0x40000040),
  (b'.reloc',12,rel,512,1536+tsz,0x42000040)]):
  S.pack_into('<8sIIIIIIHHI',header,376+i*40,label,vsize,va,rawsize,raw,0,0,0,0,flags)
 reloc=bytearray(512);entry=oldentry+2
 S.pack_into('<IIHH',reloc,0,entry&~0xfff,12,0x3000|(entry&0xfff),0)
 out.write_bytes(header+text+bytes(1024)+reloc)
# IL helpers (no dependencies).
def ret(a,key,loc=()):a.ret();finish(a,key,loc)
def getf(a,f):return a.op(0x7b,f)
def setf(a,f):return a.op(0x7d,f)
def arr(a,t):return a.op(0x8d,t)
def db(a,x):a.b(0x23);a.c+=S.pack('<d',x);return a

# Mod metadata and registration logic, SPT 5.0 server.
start('ModUmamusumeSkin')
rt=ar('System.Runtime',(10,0,0,0),'b03f5f7f11d50a3a');co=ar('System.Collections',(10,0,0,0),'b03f5f7f11d50a3a');core=ar('SPTarkov.Server.Core',(5,0,0,0));di=ar('SPTarkov.DI',(5,0,0,0));wtt=ar('WTT-ServerCommonLib',(3,0,6,0));sem=ar('SemanticVersioning',(3,0,0,0),'a89bb7dc6f7a145c')
O=tr(rt,'System.Object');SList=tr(co,'System.Collections.Generic.List`1');Dict=tr(co,'System.Collections.Generic.Dictionary`2');Init=tr(rt,'System.Runtime.CompilerServices.IsExternalInit');Task=tr(rt,'System.Threading.Tasks.Task');Cancel=tr(rt,'System.Threading.CancellationToken');Asm=tr(rt,'System.Reflection.Assembly');Console=tr(ar('System.Console',(10,0,0,0),'b03f5f7f11d50a3a'),'System.Console')
Type=tr(rt,'System.Type');RuntimeTypeHandle=tr(rt,'System.RuntimeTypeHandle');Prop=tr(rt,'System.Reflection.PropertyInfo');Method=tr(rt,'System.Reflection.MethodInfo');MethodBase=tr(rt,'System.Reflection.MethodBase');Ex=tr(rt,'System.Exception');Missing=tr(rt,'System.MissingMethodException');String=tr(rt,'System.String')
Version=tr(sem,'SemanticVersioning.Version');Range=tr(sem,'SemanticVersioning.Range');Meta=tr(core,'SPTarkov.Server.Core.Models.Spt.Mod.IModMetadata');Load=tr(core,'SPTarkov.Server.Core.DI.IOnLoad');Inject=tr(di,'SPTarkov.DI.Annotations.Injectable');Injection=tr(di,'SPTarkov.DI.Annotations.InjectionType')
WTT=tr(wtt,'WTTServerCommonLib.WTTServerCommonLib')
objctor=mem(O,'.ctor',V);ls=gen(SList,STR);dr=gen(Dict,STR,cl(Range));dt=ts(dr);dc=mem(dt,'.ctor',V);da=mem(dt,'Add',V,VAR,b'\x13\x01')
vctor=mem(Version,'.ctor',V,STR,B);rctor=mem(Range,'.ctor',V,STR,B)
for attribute,value in [('AssemblyFileVersionAttribute',VERSION+'.0'),('AssemblyInformationalVersionAttribute',VERSION)]:
 ca(tok(32,1),14,mem(tr(rt,'System.Reflection.'+attribute),'.ctor',V,STR),bytes([1,0])+ser(value)+bytes(2))
MetaType=typedef('ModUmamusumeSkin.ModMetadata',O);impl(MetaType,Meta)
props=[('ModGuid',STR,'rivalia.umamusumeskin'),('Name',STR,'ModUmamusumeSkin'),('Author',STR,'Rivalia'),('Contributors',ls,None),('Version',cl(Version),VERSION),('SptVersion',cl(Range),'~5.0.0'),('HasPrepatcher',B,False),('Incompatibilities',ls,None),('ModDependencies',dr,'deps'),('Url',STR,None),('License',STR,'MIT')]
for n,t,val in props:field(n,t)
md('metactor','.ctor',V,flags=0x1886)
row(21,rid(MetaType),1)
for n,t,val in props:
 g=md('get'+n,'get_'+n,t,flags=0x9e6)
 setter=md('set'+n,'set_'+n,b'\x1f'+coded(Init)+V,t,flags=0x9e6,names=['value'])
 p=row(23,0,st(n),bl(b'\x28\x00'+t));row(24,2,rid(g),(p<<1)|1);row(24,1,rid(setter),(p<<1)|1)
 a=IL().arg(0);getf(a,fields[n]);ret(a,'get'+n)
 a=IL().arg(0).arg(1);setf(a,fields[n]);ret(a,'set'+n)
a=IL()
for n,t,val in props:
 a.arg(0)
 if n in ['Version','SptVersion']:a.s(val).i(0).new(vctor if n=='Version' else rctor)
 elif n=='ModDependencies':a.new(dc).b(0x25).s('com.wtt.commonlib').s('>=4.0.0 <5.0.0').i(0).new(rctor).cv(da)
 elif val is None:a.b(0x14)
 elif isinstance(val,bool):a.i(int(val))
 else:a.s(val)
 setf(a,fields[n])
ret(a.arg(0).call(objctor),'metactor')
Main=typedef('ModUmamusumeSkin.ServerMain',O);impl(Main,Load)
field('common',cl(WTT))
injectctor=mem(Inject,'.ctor',V,vt(Injection),I)
# Same actual DI attribute signature as SPT5 earlier mod; after native PostLoad (1000000).
val=bytearray.fromhex('010002000000ffffff7f020054556953505461726b6f762e44492e416e6e6f746174696f6e732e496e6a656374696f6e547970652c2053505461726b6f762e44492c2056657273696f6e3d352e302e302e302c2043756c747572653d6e65757472616c2c205075626c69634b6579546f6b656e3d6e756c6c0d496e6a656374696f6e547970650100000054080c547970655072696f72697479eb930400')
val[-4:]=S.pack('<i',1000100)
ca(Main,3,injectctor,bytes(val))
md('mainctor','.ctor',V,cl(WTT),flags=0x1886,names=['common'])
a=IL().arg(0).call(objctor).arg(0).arg(1);setf(a,fields['common']);ret(a,'mainctor')
md('load','OnLoadAsync',cl(Task),vt(Cancel),flags=0x1e6,names=['cancellationToken'])
md('register','RegisterService',V,STR,STR,STR,vt(Cancel),flags=0x81,names=['property','method','directory','cancellationToken'])
md('find','FindMethod',cl(Method),cl(Type),STR,I,flags=0x91,instance=False,names=['type','method','variant'])
log=mem(Console,'WriteLine',V,STR,instance=False);tostr=mem(O,'ToString',STR);concat=mem(String,'Concat',STR,STR,STR,instance=False)
getasm=mem(Asm,'GetExecutingAssembly',cl(Asm),instance=False);wait=mem(Task,'Wait',V);completed=mem(Task,'get_CompletedTask',cl(Task),instance=False)
gettype=mem(O,'GetType',cl(Type));getprop=mem(Type,'GetProperty',cl(Prop),STR);getval=mem(Prop,'GetValue',OBJ,OBJ);getmeth=mem(Type,'GetMethod',cl(Method),STR,b'\x1d'+cl(Type));handle=mem(Type,'GetTypeFromHandle',cl(Type),vt(RuntimeTypeHandle),instance=False)
invoke=mem(MethodBase,'Invoke',OBJ,OBJ,b'\x1d'+OBJ);missingctor=mem(Missing,'.ctor',V,STR)
# OnLoad uses each service separately. Failure is logged and propagated rather than falsely reporting success.
a=IL().s('[Mod Umamusume Skin] Registration starting').call(log)
for prop,method,path in [('CustomHeadService','CreateCustomHeads','db/CustomHeads'),('CustomClothingService','CreateCustomClothing','db/CustomClothing')]:
 a.arg(0).s(prop).s(method).s(path).arg(1).call(methods['register'])
a.s('[Mod Umamusume Skin] Registration calls completed.').call(log).call(completed);ret(a,'load')
# Reflection-based method resolution to support both older public API signatures and cancellation-aware SPT5 variants.
# Variant 0 Assembly,string; 1 Assembly,string,CancellationToken; 2 Assembly; 3 Assembly,CancellationToken.
def typ(a,t):return a.op(0xd0,t).call(handle)
variants=[(Asm,String),(Asm,String,Cancel),(Asm,),(Asm,Cancel)]
a=IL()
for i,vs in enumerate(variants):
 a.arg(2).i(i).branch(0x40,'next'+str(i))
 a.arg(0).arg(1).i(len(vs)).op(0x8d,Type)
 for j,t in enumerate(vs):a.b(0x25).i(j);typ(a,t).b(0xa2)
 a.cv(getmeth).ret().lab('next'+str(i))
a.b(0x14);ret(a,'find')
# locals: service object, service type, MethodInfo, variant, Object[] arguments, method name.
a=IL().arg(0);getf(a,fields['common']);a.cv(gettype).arg(1).cv(getprop)
a.b(0x25).branch(0x3a,'hasprop').b(0x26).arg(1).new(missingctor).b(0x7a).lab('hasprop')
a.arg(0);getf(a,fields['common']);a.cv(getval).store(0)
a.ld(0).cv(gettype).store(1)
a.arg(2).store(5).i(0).store(3)
a.lab('find_loop').ld(1).ld(5).ld(3).call(methods['find']).store(2)
a.ld(2).branch(0x3a,'found')
a.ld(3).i(1).b(0x58).store(3).ld(3).i(4).branch(0x3f,'find_loop') # blt
a.ld(5).arg(2).call(mem(String,'op_Equality',B,STR,STR,instance=False)).branch(0x39,'not_found')
a.arg(2).s('Async').call(concat).store(5).i(0).store(3).branch(0x38,'find_loop')
a.lab('not_found').arg(2).new(missingctor).b(0x7a)
a.lab('found')
for i,vs in enumerate(variants):
 a.ld(3).i(i).branch(0x40,'args_next'+str(i))
 a.i(len(vs)).op(0x8d,O)
 for j,t in enumerate(vs):
  a.b(0x25).i(j)
  if t==Asm:a.call(getasm)
  elif t==String:a.arg(3)
  else:a.arg(4).op(0x8c,Cancel)
  a.b(0xa2)
 a.store(4).branch(0x38,'invoke').lab('args_next'+str(i))
a.arg(2).new(missingctor).b(0x7a)
a.lab('invoke').ld(2).ld(0).ld(4).cv(invoke).op(0x74,Task).cv(wait)
a.s('[Mod Umamusume Skin] Registered service: ').arg(1).call(concat).call(log)
ret(a,'register',(OBJ,cl(Type),cl(Method),I,b'\x1d'+OBJ,STR))
write('ModUmamusumeSkin',out/'ModUmamusumeSkin.dll')

print('Built', out/'ModUmamusumeSkin.dll')
print('SHA-256', hashlib.sha256((out/'ModUmamusumeSkin.dll').read_bytes()).hexdigest())
