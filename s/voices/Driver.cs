using System;
using System.Collections.Generic;
using System.Reflection;
using System.Linq;
using UnityEngine;
using BepInEx;
namespace UmaSkinAudio {
public sealed class Driver:MonoBehaviour {
 public Driver(IntPtr ptr):base(ptr){}
 const BindingFlags Flags=BindingFlags.Public|BindingFlags.Instance|BindingFlags.Static|BindingFlags.FlattenHierarchy;
 static object Get(object obj,string n){
  if(obj==null)return null;Type t=obj as Type??obj.GetType();
  var p=t.GetProperty(n,Flags);
  return p==null?t.GetField(n,Flags)?.GetValue(obj is Type?null:obj):p.GetValue(obj is Type?null:obj);
 }
 static string Key(object obj){
  if(obj==null)return "";
  var p=Get(obj,"Pointer");
  return p==null?"managed:"+System.Runtime.CompilerServices.RuntimeHelpers.GetHashCode(obj):p.ToString();
 }
 static string Slot(object customization,string name){
  if(customization==null)return "";
  var prop=Get(customization,name);if(prop!=null)return prop.ToString();
  foreach(var m in customization.GetType().GetMethods()){
   if(m.Name!="get_Item"||m.GetParameters().Length!=1)continue;
   var k=m.GetParameters()[0].ParameterType;
   if(!k.IsEnum&&k!=typeof(string))continue;
   try{return Convert.ToString(m.Invoke(customization,new[]{k.IsEnum?Enum.Parse(k,name,true):(object)name}));}catch{}
  }
  return "";
 }
 internal static Bank Match(object player){
  var profile=Get(player,"Profile");var info=Get(profile,"Info");
  var custom=Get(profile,"Customization")??Get(info,"Customization")??Get(player,"Customization");
  if(!Convert.ToBoolean(Get(player,"IsAI"))){
   string selected=Slot(custom,"Voice");
   if(selected.Length==0)selected=Convert.ToString(Get(info,"Voice"));
   return selected!=null && Bank.byVoice.TryGetValue(selected,out var choice)?choice:null;
  }
  string head=Slot(custom,"Head");
  if(head.Equals("3a0ebb58e92ce2da44e392a6",StringComparison.OrdinalIgnoreCase))return null;
  if(Bank.byKey.TryGetValue(head,out var bank))return bank;
  if(Convert.ToBoolean(Get(player,"IsAI"))){
   string role=Convert.ToString(Get(Get(info,"Settings"),"Role"));
   if((role.StartsWith("boss",StringComparison.OrdinalIgnoreCase)||role.StartsWith("follower",StringComparison.OrdinalIgnoreCase))&&
      Bank.byKey.TryGetValue(Convert.ToString(Get(info,"Nickname")),out bank))return bank;
  }
  if(string.IsNullOrEmpty(head)&&Bank.byKey.TryGetValue(Slot(custom,"Body"),out bank))return bank;
  return null;
 }
 sealed class Actor {public object player;public Bank bank;public float until;}
 static Dictionary<string,Actor> actors=new Dictionary<string,Actor>();
 static object main;static Type slot;
 static float next,previewTime;
 static int preview,thread;
 static HashSet<string> reported=new HashSet<string>();
 static void Once(string msg){if(reported.Add(msg))Plugin.Log(msg);}
 static bool Replace(object obj,string reason){
  if(Environment.CurrentManagedThreadId!=thread||main==null||!Plugin.enable.Value||Plugin.volume.Value<=0)return false;
  if(!actors.TryGetValue(Key(obj),out var a)||reason.IndexOf("breath",StringComparison.OrdinalIgnoreCase)>=0)return false;
  float now=Time.realtimeSinceStartup;
  if(now<a.until)return true;
  if(!(Get(main,"Position") is Vector3 from)||!(Get(a.player,"Position") is Vector3 pos))return false;
  // Preserve direction and make short voice lines audible at squad distances.
  float x=pos.x-from.x,y=pos.y-from.y,z=pos.z-from.z;
  float dist=(float)Math.Sqrt(x*x+y*y+z*z);
  if(dist>=65f)return false;
  var at=new Vector3(from.x+x*.18f,from.y+1.55f+y*.18f,from.z+z*.18f);
  float seconds=Sound.Play(a.bank,reason,at,Plugin.volume.Value*.01f*(1f-dist/65f),a.player);
  a.until=now+seconds+.2f;
  Once("Playing "+a.bank.name+" ("+a.bank.id+")");
  return true;
 }
 public static bool Before<T,E>(T __instance,E __0){
  try{return !Replace(__instance,Convert.ToString(__0));}
  catch(Exception e){Once("Native voice retained: "+e.GetBaseException().Message);return true;}
 }
 public static bool BeforeBool<T,E>(T __instance,E __0,ref bool __result){
  if(Before(__instance,__0))return true;__result=true;return false;
 }
 static readonly Dictionary<Type,bool> hooks=new Dictionary<Type,bool>();
 static object harmony;
 static bool Hook(object obj,string method){
  if(obj==null)return false;
  var t=obj.GetType();if(hooks.TryGetValue(t,out bool ok))return ok;
  hooks[t]=false;
  try{
   var h=Type.GetType("HarmonyLib.Harmony, 0Harmony",true);
   if(harmony==null)harmony=Activator.CreateInstance(h,new object[]{"rivalia.umamusumeskin.speech"});
   var hm=h.Assembly.GetType("HarmonyLib.HarmonyMethod",true);
   var patch=h.GetMethods().First(m=>m.Name=="Patch"&&!m.IsStatic&&m.GetParameters().Length>=3&&m.GetParameters()[1].ParameterType==hm);
   foreach(var target in t.GetMethods(BindingFlags.Instance|BindingFlags.Public|BindingFlags.NonPublic)){
    if(target.Name!=method||target.ContainsGenericParameters||target.IsAbstract)continue;
    var pp=target.GetParameters();
    if(pp.Length==0||pp[0].ParameterType.Name!="EPhraseTrigger"||
       (target.ReturnType!=typeof(void)&&target.ReturnType!=typeof(bool)))continue;
    if(!installed.Contains(target)){
     var handler=typeof(Driver).GetMethod(target.ReturnType==typeof(bool)?"BeforeBool":"Before")
      .MakeGenericMethod(target.DeclaringType,pp[0].ParameterType);
     var args=new object[patch.GetParameters().Length];args[0]=target;
     args[1]=Activator.CreateInstance(hm,new object[]{handler});
     patch.Invoke(harmony,args);installed.Add(target);Plugin.Log("Hooked "+t.FullName+"."+target);
    }
    hooks[t]=true;
   }
   if(!hooks[t])Once("No supported "+t.FullName+"."+method+" signature");
  }catch(Exception e){Once("Hook failed: "+e.GetBaseException().Message);}
  return hooks[t];
 }
 static HashSet<MethodInfo> installed=new HashSet<MethodInfo>();
 static void Register(object player,Dictionary<string,Actor> fresh){
  if(player==null)return;
  var b=Match(player);if(b==null)return;
  var speaker=Get(player,"Speaker")??Get(Get(player,"GetPlayer"),"Speaker");
  object target=Hook(speaker,"Play")?speaker:Hook(player,"Say")?player:null;
  if(target==null){Once("Preview only for "+b.name);return;}
  string key=Key(target);
  if(!actors.TryGetValue(key,out var a)||a.bank!=b)a=new Actor{bank=b};
  a.player=player;fresh[key]=a;Once("Matched "+b.name+" "+b.id);
 }
 static void Scan(){
  if(slot==null)slot=Type.GetType("Comfort.Common.Singleton\u00601, Comfort",true).MakeGenericType(Type.GetType("EFT.GameWorld, Assembly-CSharp",true));
  var w=Get(slot,"Instance");main=Get(w,"MainPlayer");
  if(main==null){actors.Clear();return;}
#if !MOCK
  if(RaidAudio.Active)return;
#endif
  var fresh=new Dictionary<string,Actor>();
  try{Register(main,fresh);}catch(Exception e){Once("PMC: "+e.GetBaseException().Message);}
  object list=Get(w,"AllAlivePlayersList");
  if(list!=null){
   var item=list.GetType().GetProperty("Item",new[]{typeof(int)});
   int count=Convert.ToInt32(Get(list,"Count"));
   for(int i=0;i<count&&i<300;i++){
    try{var p=item.GetValue(list,new object[]{i});if(!Convert.ToBoolean(Get(p,"IsAI")))continue;
     string role=Convert.ToString(Get(Get(Get(Get(p,"Profile"),"Info"),"Settings"),"Role"));
     if(role.StartsWith("boss",StringComparison.OrdinalIgnoreCase)||role.StartsWith("follower",StringComparison.OrdinalIgnoreCase))Register(p,fresh);
    }catch(Exception e){Once("AI: "+e.GetBaseException().Message);}
   }
  }
  actors=fresh;
 }
 public void Update(){
  thread=Environment.CurrentManagedThreadId;var now=Time.realtimeSinceStartup;
  if(now>=next){next=now+1.5f;try{Scan();}catch(Exception e){actors.Clear();Once("Scan: "+e.GetBaseException().Message);}}
  if(now<previewTime)return;
  try{
   if(UnityInput.Current==null||!UnityInput.Current.GetKeyDown(KeyCode.F2))return;
   if(!Plugin.enable.Value||Plugin.volume.Value<=0){Plugin.Log("F2 disabled by Audio settings");return;}
   var b=Bank.all[preview%Bank.all.Count];
#if !MOCK
   MenuAudio.Test(b);previewTime=now+.25f;
#else
   var p=(Vector3)Get(main,"Position");
   previewTime=now+Sound.Play(b,"preview",new Vector3(p.x,p.y+1.55f,p.z),Plugin.volume.Value*.01f);
#endif
   preview++;Plugin.Log("Preview "+b.id+" "+b.name);
  }catch(Exception e){Once("Preview error: "+e.GetBaseException().Message);}
 }
}
}
