using System;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Collections.Generic;
using UnityEngine;
using BepInEx;
using BepInEx.Configuration;
using BepInEx.Unity.IL2CPP;

namespace UmaSkinAudio {
internal static class Plugin {
 internal static Action<string> Log=Console.WriteLine;
 internal static ConfigEntry<bool> enable;
 internal static ConfigEntry<int> volume;
 internal static void Init(BasePlugin host){
  try{
   var logger=host.GetType().GetProperty("Log")?.GetValue(host);
   var m=logger?.GetType().GetMethod("LogInfo",new[]{typeof(object)});
   if(m!=null)Log=s=>m.Invoke(logger,new object[]{"[UmaVoices] "+s});
   enable=host.Config.Bind("Audio","Enabled",true,new ConfigDescription("Use Uma voices for matching players and bots.",null));
   volume=host.Config.Bind("Audio","Volume",85,new ConfigDescription("Voice volume in percent.",new AcceptableValueRange<int>(0,100)));
   Bank.Load(Path.Combine(Path.GetDirectoryName(typeof(Plugin).Assembly.Location),"Voices"));
#if !MOCK
   try{MenuAudio.Install();}catch(Exception e){Log("Menu hook unavailable "+e.GetBaseException());}
#endif
   typeof(BasePlugin).GetMethods(BindingFlags.Instance|BindingFlags.Public|BindingFlags.NonPublic)
     .First(x=>x.Name=="AddComponent"&&x.IsGenericMethodDefinition&&x.GetParameters().Length==0)
     .MakeGenericMethod(typeof(Driver)).Invoke(host,null);
   Log("Loaded "+Bank.all.Count+" voices. F2 cycles samples in menu or raid.");
  }catch(Exception e){Log("Startup failed "+e.GetBaseException());}
 }
}
internal sealed class Clip {
 public int start,count; public string category;
}
internal sealed class Bank {
 public string name,id,file;
 public List<Clip> clips=new List<Clip>(),shorts=new List<Clip>(),action=new List<Clip>();
 public static List<Bank> all=new List<Bank>();
 public static Dictionary<string,Bank> byKey=new Dictionary<string,Bank>(StringComparer.OrdinalIgnoreCase);
 public static Dictionary<string,Bank> byVoice=new Dictionary<string,Bank>(StringComparer.OrdinalIgnoreCase);
 static System.Random random=new System.Random();
 Clip last;
 internal static void Load(string root){
  all.Clear();byKey.Clear();byVoice.Clear();
  foreach(var row in File.ReadLines(Path.Combine(root,"voices.tsv"))){
   var f=row.Split('\t');var b=new Bank{id=f[0],name=f[3],file=Path.Combine(root,f[0]+".pcm")};
   byVoice.Add("75a11a00000000000000"+b.id,b);byVoice.Add("UMA - "+b.name,b);
   all.Add(b);foreach(string k in f)byKey.Add(k,b);
  }
  foreach(var row in File.ReadLines(Path.Combine(root,"clips.tsv"))){
   var f=row.Split('\t');var b=byKey[f[0]];
   var c=new Clip{start=int.Parse(f[1]),count=int.Parse(f[2]),category=f[3]};
   b.clips.Add(c);if(c.count<33075)b.shorts.Add(c);
   if(c.category=="race"||c.category=="training"||c.category=="teamst")b.action.Add(c);
  }
 }
 public Clip Pick(string trigger){
  var s=trigger.ToLowerInvariant();
  var pool=s.Contains("hurt")||s.Contains("pain")||s.Contains("death")||s.Contains("agony")||s.Contains("hit")?shorts:
   s.Contains("fight")||s.Contains("enemy")||s.Contains("fire")||s.Contains("grenade")||s.Contains("attack")||s.Contains("contact")?action:clips;
  if(pool.Count==0)pool=clips;
  int i=random.Next(pool.Count);if(pool[i]==last)i=(i+1)%pool.Count;
  return last=pool[i];
 }
 public float[] Samples(Clip c){
  if(c.count<1||c.count>100000)throw new IOException("Invalid sample count");
  byte[] bytes=new byte[c.count*2];
  using(var f=File.OpenRead(file)){
   f.Position=c.start;
   for(int n=0;n<bytes.Length;){int read=f.Read(bytes,n,bytes.Length-n);if(read<1)throw new EndOfStreamException();n+=read;}
  }
  var samples=new float[c.count];
  for(int i=0;i<samples.Length;i++)samples[i]=BitConverter.ToInt16(bytes,i*2)/32768f;
  return samples;
 }
}
internal static class Sound {
 static MethodInfo create,set,play,destroy;
 static Type data;
 static void Bind(){
  Type clip=Type.GetType("UnityEngine.AudioClip, UnityEngine.AudioModule",true);
  var source=clip.Assembly.GetType("UnityEngine.AudioSource",true);
  var obj=Type.GetType("UnityEngine.Object, UnityEngine.CoreModule",true);
  destroy=obj.GetMethod("Destroy",new[]{obj,typeof(float)});
  if(destroy==null)throw new MissingMethodException("Object.Destroy");
  set=clip.GetMethods().First(x=>x.Name=="SetData"&&x.GetParameters().Length==2&&
    (x.GetParameters()[0].ParameterType==typeof(float[])||x.GetParameters()[0].ParameterType.Name.Contains("StructArray")));
  data=set.GetParameters()[0].ParameterType;
  play=source.GetMethod("PlayClipAtPoint",new[]{clip,typeof(Vector3),typeof(float)});
  if(play==null)throw new MissingMethodException("AudioSource.PlayClipAtPoint");
  create=clip.GetMethod("Create",new[]{typeof(string),typeof(int),typeof(int),typeof(int),typeof(bool)});
  if(create==null)throw new MissingMethodException("AudioClip.Create");
 }
 public static float Play(Bank b,string reason,Vector3 at,float volume,object actor=null){
  if(create==null)Bind();
  var samples=b.Samples(b.Pick(reason));
  float duration=samples.Length/22050f;
  object payload=samples;
  if(data!=typeof(float[])){
   var ctor=data.GetConstructor(new[]{typeof(float[])});
   if(ctor==null)throw new MissingMethodException(data+"(float[])");
   payload=ctor.Invoke(new object[]{samples});
  }
  var audio=create.Invoke(null,new object[]{"UMA_"+b.id,samples.Length,1,22050,false});
  try{
   if(set.Invoke(audio,new object[]{payload,0}) is bool ok&&!ok)throw new Exception("SetData returned false");
   play.Invoke(null,new object[]{audio,at,volume});
#if !MOCK
   if(actor!=null)UmaDualRig.Cues.Say(actor,samples,reason);
#endif
  }finally{destroy.Invoke(null,new object[]{audio,duration+1.5f});}
  return duration;
 }
}
}
