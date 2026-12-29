using UnityEngine;
using System;
using UmaSkinAudio;
namespace Il2CppInterop.Runtime.InteropTypes.Arrays {
 public class Il2CppStructArray<T>:UnityEngine.Il2CppStructArray<T>{public Il2CppStructArray(T[] a):base(a){}}
}
namespace EFT {
 public class Player {public BaseSpeaker Speaker=new();}
 public class BaseSpeaker {public IntPtr Pointer=new IntPtr(123);}
}
class TaggedClip {public AudioClip Clip; public int Mask,NetId,Falloff;public float Volume,Length;public bool Exclude;}
static class Speech {
 public static void CheckAll(){
  var player=new EFT.Player();
  var original=new TaggedClip{NetId=12,Mask=9};
  foreach(var b in Bank.all){
   string name="UMA - "+b.name;
   RaidAudio.Init(player.Speaker,ref name);
   var sample=original;
   RaidAudio.Phrase(player,EPhraseTrigger.OnEnemy,ref sample,player.Speaker);
   var copy=sample;
   RaidAudio.Playback(player,ref copy);
   if(name!="TestNative"||sample.Clip.id!="UMA_"+b.id||copy!=sample||sample.NetId!=12||original.Clip!=null)throw new Exception("speech");
   string native="Native";
   RaidAudio.Change(player.Speaker,ref native);
   var plain=original;
   RaidAudio.Playback(player,ref plain);
   if(plain!=original)throw new Exception("native");
  }
  Console.WriteLine("11 raid voice swaps and native resets OK");
 }
}
