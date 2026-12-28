import sys,json,wave,zipfile,struct,hashlib
from pathlib import Path
src,root=sys.argv[1:]
base=Path(root); dest=base/'BepInEx/plugins/UmaDualRig/Voices';dest.mkdir(parents=True,exist_ok=True)
skin=base/'SPT_Runtime/user/mods/ModUmamusumeSkin/db'
ids=dict(zip('tokaiteio oguricap goldship daiwascarlet hishiamazon tmoperao naritabrian symbolirudolf tamamocross agnestachyon inarione'.split(),[1003,1006,1007,1009,1012,1015,1016,1017,1021,1032,1034]))
heads={v['path'].split('/')[0]:k for k,v in json.loads((skin/'CustomHeads/Heads.json').read_text()).items()}
clothes=json.loads((skin/'CustomClothing/Clothes.json').read_text())
tops={v['topBundlePath'].split('/')[0]:v for v in clothes if v['type']=='top'}
names={'0929b08a16d5320e318e4f0f': 'Tokai Teio', '7500ed2c69f5b2cbabcde9f7': 'Oguri Cap', '0875e2157bb9c70ce7d53c4d': 'Gold Ship', '1fc3c98d23fcac2a6dc8754f': 'Daiwa Scarlet', 'b67fe0de3d494f9b33cd8944': 'Hishi Amazon', 'edc9e8ca9b3fa4df1ad04729': 'T.M. Opera O', 'ec4c4f79fcef1fe876e90450': 'Narita Brian', '682d9af2bf78e98dc216fa55': 'Symboli Rudolf', 'cbd7ab41438eab595ceb18af': 'Tamamo Cross', '173839ae0fa3251d33482fac': 'Agnes Tachyon', 'ecf19b0014e40f3e6a608097': 'Inari One'}
assert set(names)=={heads[k] for k in ids}
with zipfile.ZipFile(src) as z, (dest/'voices.tsv').open('w') as roster, (dest/'clips.tsv').open('w') as index:
 for key,num in ids.items():
  print(num,heads[key],tops[key]['topId'],names[heads[key]],sep='\t',file=roster)
  count=0; seen=set()
  with (dest/(str(num)+'.pcm')).open('wb') as bank:
   for n in sorted(z.namelist()):
    if not n.startswith(str(num)+'/') or not n.endswith('.wav'):continue
    group=n.split('/')[1].split('_')[2]
    if group in ('live','title','gacha','roulette','valentine'):continue
    with wave.open(z.open(n)) as w:
     assert w.getparams()[:3]==(1,2,22050)
     size=w.getnframes()
     if not 0.4*22050<=size<=4.5*22050:continue
     raw=w.readframes(size);assert len(raw)==size*2
     digest=hashlib.sha256(raw).digest()
     if digest in seen:continue
     seen.add(digest)
     print(num,bank.tell(),size,group,n,sep='\t',file=index);bank.write(raw);count+=1
  print(names[heads[key]],count)
  assert count>0
