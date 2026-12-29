using System;
using System.Collections.Generic;
using HarmonyLib;
using UnityEngine;
using EFT;
namespace UmaSkinAudio;
internal static class RaidAudio {
 static readonly Dictionary<IntPtr,Bank> choices=new();
 static readonly HashSet<string> logged=new();
 static void Note(string line){if(logged.Add(line))Plugin.Log(line);}
 internal static bool Active;
 internal static void Install(Harmony h){
  foreach(var pair in new[]{(typeof(Player),"OnPhraseTold",nameof(Phrase)),(typeof(Player),"PlaySpeechFromTime",nameof(Playback)),(typeof(BaseSpeaker),"ReplaceVoice",nameof(Change)),(typeof(BaseSpeaker),"OnDestroy",nameof(Remove))}){
   try{
    var m=AccessTools.Method(pair.Item1,pair.Item2);
    h.Patch(m,prefix:new HarmonyMethod(typeof(RaidAudio),pair.Item3));
    if(pair.Item1==typeof(Player))Active=true;
    Plugin.Log("Hooked "+pair.Item1.Name+"."+pair.Item2);
   }catch(Exception e){Plugin.Log(pair.Item2+" unavailable "+e.GetBaseException().Message);}
  }
 }
 public static void Remove(BaseSpeaker __instance){if(__instance!=null)choices.Remove(__instance.Pointer);}
 static void Track(BaseSpeaker speaker,ref string name){
  try{
   if(speaker!=null){
    if(name!=null&&Bank.byVoice.TryGetValue(name,out var bank)){
     choices[speaker.Pointer]=bank;
     Note("Speaker assigned "+bank.name);
    }else choices.Remove(speaker.Pointer);
   }
  }catch(Exception e){Note(e.Message);}
  VoiceRoute.Route(ref name);
 }
 public static void Init(BaseSpeaker __instance,ref string __2)=>Track(__instance,ref __2);
 public static void Change(BaseSpeaker __instance,ref string __1)=>Track(__instance,ref __1);
 public static void Phrase(Player __instance,EPhraseTrigger __0,ref TaggedClip __1,BaseSpeaker __3)
  =>Apply(__instance,__3,__0.ToString(),ref __1);
 public static void Playback(Player __instance,ref TaggedClip __0)
  =>Apply(__instance,null,"phrase",ref __0);
 static void Apply(Player player,BaseSpeaker speaker,string reason,ref TaggedClip line){
  AudioClip audio=null;
  try{
   if(line==null||!Plugin.enable.Value||Plugin.volume.Value<=0)return;
   if(line.Clip && line.Clip.name.StartsWith("UMA_",StringComparison.Ordinal))return;
   speaker??=player.Speaker;
   Bank bank=null;
   if(speaker!=null)choices.TryGetValue(speaker.Pointer,out bank);
   bank??=Driver.Match(player);
   if(bank==null)return;
   var samples=bank.Samples(bank.Pick(reason));
   audio=AudioClip.Create("UMA_"+bank.id,samples.Length,1,22050,false);
   if(!audio.SetData(new Il2CppInterop.Runtime.InteropTypes.Arrays.Il2CppStructArray<float>(samples),0))throw new Exception("SetData failed");
   var replacement=new TaggedClip{Clip=audio,Mask=line.Mask,Falloff=line.Falloff,NetId=line.NetId,
    Volume=Math.Clamp(Plugin.volume.Value,0,100)*.01f,Length=audio.length,Exclude=line.Exclude};
   UnityEngine.Object.Destroy(audio,audio.length+15f);
   line=replacement;
#if !MOCK
   UmaDualRig.Cues.Say(player,samples,reason);
#endif
   Note("Raid clip "+bank.name);
  }catch(Exception e){if(audio)UnityEngine.Object.Destroy(audio);Note("Native clip retained "+e.GetBaseException().Message);}
 }
}
