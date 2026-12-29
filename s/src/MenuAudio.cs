using System;
using System.IO;
using System.Linq;
using System.Reflection;
using HarmonyLib;
using UnityEngine;
using Task=Il2CppSystem.Threading.Tasks.Task;
using ClipTask=Il2CppSystem.Threading.Tasks.Task<UnityEngine.AudioClip>;
using Obj=UnityEngine.Object;
namespace UmaSkinAudio;
internal static class MenuAudio {
 static GameObject active;

 internal static void Install(){
  var h=new Harmony("rivalia.umamusumeskin.menu");
  var dir=Path.GetDirectoryName(typeof(MenuAudio).Assembly.Location);
  var file=Path.GetFullPath(Path.Combine(dir,"../../../SPT_Runtime/user/mods/ModUmamusumeSkin/native-voice.txt"));
  try{
   if(File.Exists(file)) VoiceRoute.Native=File.ReadAllText(file).Trim();
  }catch(Exception e){Plugin.Log("Voice lookup file "+e.Message);}
  if(string.IsNullOrWhiteSpace(VoiceRoute.Native))Plugin.Log("Missing native-voice.txt at "+file);
  else Plugin.Log("Fallback bank "+VoiceRoute.Native);
  foreach(var t in new[]{typeof(EFT.InGameBundles),typeof(EFT.BaseSpeaker)}){
   try{
    bool speaker=t==typeof(EFT.BaseSpeaker);
    var m=AccessTools.Method(t,speaker?"Init":"TakePhrasePath",speaker?
     new[]{typeof(EFT.EPlayerSide),typeof(int),typeof(string),typeof(bool)}:new[]{typeof(string)});
    if(m==null)throw new MissingMethodException(t.FullName);
    h.Patch(m,prefix:new HarmonyMethod(speaker?typeof(RaidAudio):typeof(VoiceRoute),speaker?nameof(RaidAudio.Init):nameof(VoiceRoute.Route)));
    Plugin.Log("Hooked "+t.Name+"."+m.Name);
   }catch(Exception e){Plugin.Log(t.Name+" unavailable "+e.GetBaseException().Message);}
  }
  RaidAudio.Install(h);
  UmaDualRig.Cues.Install(h);
  foreach(var entry in new[]{(typeof(EFT.UI.VoiceSelector),"DropdownValueChanged",nameof(Choose)),
   (typeof(EFT.UI.AppearanceSelector),"PlayVoice",nameof(AppearancePlay)),
   (typeof(EFT.UI.AppearanceSelector),"PreviewVoice",nameof(PreviewButton)),
   (typeof(EFT.UI.AppearanceSelector),"Close",nameof(LeaveAppearance)),
   (typeof(EFT.UI.VoiceSelector),"Close",nameof(Close)),
   (typeof(EFT.UI.VoicePreviewSpeaker),"Play",nameof(UseClip))}){
   try{
    h.Patch(AccessTools.Method(entry.Item1,entry.Item2),prefix:new HarmonyMethod(typeof(MenuAudio),entry.Item3));
    Plugin.Log("Hooked "+entry.Item1.Name+"."+entry.Item2);
   }catch(Exception e){Plugin.Log(entry.Item2+" unavailable "+e.GetBaseException().Message);}
  }
  foreach(var t in new[]{typeof(EFT.UI.VoicePreviewSpeaker),typeof(PlayerVoiceLoader)})
   foreach(var m in t.GetMethods(BindingFlags.Instance|BindingFlags.Static|BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.DeclaredOnly)){
    if(m.GetParameters().FirstOrDefault()?.ParameterType!=typeof(string))continue;
    bool preview=m.Name=="PlayVoice" && m.ReturnType==typeof(ClipTask);
    if(!preview && !(m.Name is "LoadVoice" or "TakeVoice" or "BringVoice"))continue;
    try{
     h.Patch(m,prefix:new HarmonyMethod(preview?typeof(MenuAudio):typeof(VoiceRoute),preview?nameof(Preview):nameof(VoiceRoute.Route)));
     Plugin.Log("Hooked "+t.Name+"."+m.Name);
    }catch(Exception e){Plugin.Log(m.Name+" unavailable "+e.GetBaseException().Message);}
   }
 }
 static IntPtr owner,selector;
 static AudioClip chosen;
 static void Stop(){
  UmaDualRig.Cues.StopPreview();
  if(active)Obj.Destroy(active);
  active=null;chosen=null;owner=selector=IntPtr.Zero;
 }
 public static void Close(EFT.UI.VoiceSelector __instance){
  if(selector==__instance.Pointer)Stop();
 }
 static bool TryAppearance(EFT.UI.AppearanceSelector ui,int index){
  try{
   Stop();
   var voices=ui._voices;
   if(voices==null||index<0||index>=voices.Count||!Plugin.enable.Value)return false;
   var item=voices[index];
   var bank=Selection.Resolve(item.Id.ToString(),item.Name);
   Plugin.Log("Appearance row "+index+" "+item.Name+" -> "+(bank?.name??"original"));
   if(bank==null)return false;
   selector=ui.Pointer;
   chosen=Play(bank,false);
   return chosen!=null;
  }catch(Exception e){Plugin.Log("Appearance error "+e.GetBaseException().Message);return false;}
 }
 public static void LeaveAppearance(EFT.UI.AppearanceSelector __instance){
  if(selector==__instance.Pointer)Stop();
 }
 public static bool PreviewButton(EFT.UI.AppearanceSelector __instance){
  return !TryAppearance(__instance,__instance._selectedVoiceIndex);
 }
 public static bool AppearancePlay(EFT.UI.AppearanceSelector __instance,int __0,ref Task __result){
  if(!TryAppearance(__instance,__0))return true;
  __result=Task.CompletedTask;
  return false;
 }
 public static void Choose(EFT.UI.VoiceSelector __instance,int __0){
  try{
   Stop();
   var rows=__instance._availableVoices;
   if(rows==null||__0<0||__0>=rows.Count)return;
   var row=rows[__0];
   var bank=Selection.Resolve(row.Item1,row.Item2);
   Plugin.Log("PMC row "+__0+" "+row.Item1+" / "+row.Item2+" -> "+(bank?.name??"original"));
   if(bank==null||!Plugin.enable.Value)return;
   var speaker=__instance._voicePreviewSpeaker;
   if(speaker==null)return;
   selector=__instance.Pointer;owner=speaker.Pointer;
   chosen=Play(bank,false);
  }catch(Exception e){Plugin.Log("Voice selector "+e.GetBaseException().Message);}
 }
 public static bool UseClip(EFT.UI.VoicePreviewSpeaker __instance,ref AudioClip __result){
  if(owner!=__instance.Pointer||!chosen)return true;
  __result=chosen;return false;
 }
 public static bool Preview(EFT.UI.VoicePreviewSpeaker __instance,string __0,ref ClipTask __result){
  try{
   if(selector==IntPtr.Zero||owner!=__instance.Pointer||!chosen){
    Plugin.Log("Preview request "+__0);
    var b=Selection.Resolve(__0,null);
    if(b==null||!Plugin.enable.Value)return true;
    Stop();owner=__instance.Pointer;
    chosen=Play(b,false);
   }
   if(!chosen)return true;
   __result=Task.FromResult<AudioClip>(chosen);
   return __result==null;
  }catch(Exception e){Plugin.Log("Preview task "+e.GetBaseException().Message);return true;}
 }
 internal static void Test(Bank bank){Stop();Play(bank,true);}
 static AudioClip Play(Bank b,bool test){
  GameObject go=null; AudioClip clip=null;
  try{
   if(active){Obj.Destroy(active);active=null;}

   var samples=b.Samples(b.Pick("preview"));
   clip=AudioClip.Create("UMA_"+b.id,samples.Length,1,22050,false);
   if(!clip.SetData(new Il2CppInterop.Runtime.InteropTypes.Arrays.Il2CppStructArray<float>(samples),0))throw new Exception("SetData failed");
   go=new GameObject("UMA voice preview");
   var source=go.AddComponent<AudioSource>();
   source.spatialBlend=0;source.volume=Math.Clamp(Plugin.volume.Value,0,100)*.01f;
   source.clip=clip;
   source.ignoreListenerPause=true;

   source.Play();active=go;
   UmaDualRig.Cues.Say(null,samples,"preview");
   Obj.Destroy(go,clip.length+.25f);Obj.Destroy(clip,clip.length+1f);
   Plugin.Log((test?"F2 preview ":"Menu preview ")+b.name+" source="+source.isPlaying+" volume="+source.volume);return clip;
  }catch(Exception e){
   if(go)Obj.Destroy(go);if(clip)Obj.Destroy(clip);
   Plugin.Log("Menu preview failed "+e.GetBaseException().Message);return null;
  }
 }
}
