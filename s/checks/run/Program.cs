using System;
using System.Collections.Generic;
using System.Reflection;
using System.Linq;
using UnityEngine;
using UmaSkinAudio;
using BepInEx;
using BepInEx.Configuration;
enum Part { Head,Body,Voice }
enum EPhraseTrigger { OnEnemy, OnBreath }
class Speaker {
 public int calls;
 [System.Runtime.CompilerServices.MethodImpl(System.Runtime.CompilerServices.MethodImplOptions.NoInlining)]
 public bool Play(EPhraseTrigger trigger,bool loud){calls++;return false;}
}
class Person {
 public Speaker Speaker=new Speaker();
 public bool IsAI;
 public Person Profile=>this;
 public Person Info=>this;
 public Person Settings=>this;
 public string Role="followerBully",Nickname="";
 public Dictionary<Part,string> Customization=new();
 public Vector3 Position;
}
class Keys:IInputSystem { public bool GetKeyDown(KeyCode k)=>k==KeyCode.F2; }
class Test {
 static void Check(bool ok){if(!ok)throw new Exception("Test failed");}
 static void TestMotion(){
  Check(UmaDualRig.Gear.Classify("Tactical_Vest")==4);
  Check(UmaDualRig.Gear.Classify("plate_carrier")==1);
  Check(UmaDualRig.Gear.Classify("back_pack")==2);
  Check(UmaDualRig.Gear.Classify("rig_root")==0);
  foreach(int hz in new[]{24,60,144}){
   var sim=new UmaDualRig.Springs();
   for(int flags=7;flags>=0;flags--){
    for(int frame=0;frame<2*hz;frame++){
     sim.Tick(1f/hz,System.Numerics.Vector3.Zero,System.Numerics.Vector3.UnitX,(flags&1)!=0,(flags&2)!=0,(flags&4)!=0);
     var f=sim.weights;
     Check(f[7]>=0&&f[8]>=0&&f[9]>=0&&f[9]+.82f*f[7]<=100.01f);
    }
    for(int k=0;k<3;k++)Check(((flags&(1<<k))!=0)?sim.weights[k+7]>15:sim.weights[k+7]<.1f);
   }
   double hair=0,tail=0;
   for(int i=0;i<32*hz;i++){
    sim.Tick(1f/hz,new System.Numerics.Vector3(0,0,i*2f/hz),System.Numerics.Vector3.UnitX,false,false);
    if(i>=2*hz){hair+=Math.Pow(sim.weights[3],2);tail+=Math.Pow(sim.weights[5],2);}
   }
   hair=Math.Sqrt(hair/(30*hz));tail=Math.Sqrt(tail/(30*hz));
   Console.WriteLine($"Straight walk {hz}Hz hair {hair:F2} tail {tail:F2}");
   Check(hair>8&&hair<16&&tail>22&&tail<33);
  }
  foreach(int hz in new[]{24,60,144}){
   var face=new UmaDualRig.Face();var s=new UmaDualRig.Springs();float peak=0;
   for(int i=0;i<60*hz;i++){
    s.Tick(1f/hz,new System.Numerics.Vector3(MathF.Sin(6f*i/hz),0,i>hz?150:0),System.Numerics.Vector3.UnitX,i<30*hz,false);
    face.Tick(s.weights,1f/hz,(float)i/hz,s.Turn,0,s.Activity,i<5*hz?1:0,i<3*hz?1:0,false,i<3*hz,i<3*hz);
    if(i==2*hz)Check(s.weights[10]>98&&s.weights[14]>98&&s.weights[15]>66);
    if(i==8*hz)Check(s.weights[10]<.01&&s.weights[14]<.01&&s.weights[15]<.01);
    Check(s.weights.All(x=>float.IsFinite(x)&&Math.Abs(x)<=100));
    peak=Math.Max(peak,s.weights[0]);if(i==5*hz)Check(s.weights[7]>99);
   }
   Check(peak>90&&s.weights[7]<.1f);
  }
  Console.WriteLine("24/60/144Hz motion, blink, armor, teleport OK");
 }
 static void Main(string[] args){
  int expected=int.Parse(args[1]);Bank.Load(args[0]);Check(Bank.all.Count==expected); TestMotion();
  VoiceRoute.Native="TestNative";
  foreach(var pair in Bank.byVoice){
   Check(Selection.Resolve(pair.Key,"Usec_1")==pair.Value);Check(Selection.Resolve("Usec_1",pair.Key)==pair.Value);Check(Selection.Resolve("Usec_1","Other")==null);
   var path=pair.Key;VoiceRoute.Route(ref path);Check(path=="TestNative");
   var speaker=pair.Key;VoiceRoute.Speaker(ref speaker);Check(speaker=="TestNative");
  }
  Check(Selection.Resolve("75a11a000000000000001006 Name","Usec_1").id=="1006");Console.WriteLine("selector cases and Oguri localization OK");
  string original="OtherVoice";VoiceRoute.Route(ref original);Check(original=="OtherVoice");
  Console.WriteLine("All voice keys routed for both methods. Other voices unchanged.");
  var driver=new Driver(IntPtr.Zero);
  var flags=BindingFlags.Static|BindingFlags.NonPublic;
  var type=typeof(Driver);
  var player=new Person{Position=new Vector3(1,2,3)};
  type.GetField("main",flags).SetValue(null,player);
  type.GetField("next",flags).SetValue(null,9999f);
  Plugin.enable=new ConfigEntry<bool>{Value=true};Plugin.volume=new ConfigEntry<int>{Value=85};
  UnityInput.Current=new Keys();
  int clips=0;
  foreach(var b in Bank.all){
   player.Customization[Part.Head]=Bank.byKey.First(pair=>pair.Value==b&&pair.Key.Length==24).Key;
   player.Customization[Part.Voice]="5fc1223595572123ae7384a3";
   Check(Driver.Match(player)==null);
   player.Customization[Part.Voice]="75a11a00000000000000"+b.id;
   foreach(var head in Bank.all){
    player.Customization[Part.Head]=Bank.byKey.First(pair=>pair.Value==head&&pair.Key.Length==24).Key;
    Check(Driver.Match(player)==b);
   }
   player.Customization[Part.Head]="3a0ebb58e92ce2da44e392a6";
   Check(Driver.Match(player)==b);
   Check(Driver.Match(new Person{IsAI=true,Nickname=b.name})==b);
   foreach(var c in b.clips){var pcm=b.Samples(c);Check(pcm.Length==c.count);
    var env=UmaDualRig.Face.Envelope(pcm);
    Check(env.Length==(pcm.Length+734)/735&&env.All(k=>k>=0&&k<=1));
    clips++;}
   Time.realtimeSinceStartup+=10;driver.Update();
   Check(AudioSource.last=="UMA_"+b.id);
  }
  Check(UnityEngine.Object.destroyed==expected);
  Speech.CheckAll();
  player.Customization.Remove(Part.Voice);player.Customization[Part.Head]="3a0ebb58e92ce2da44e392a6";Check(Driver.Match(player)==null);
  Check(Driver.Match(new Person{Nickname="Gold Ship"})==null);
  Check(Driver.Before(player,"hello"));
  player.Customization[Part.Head]="0929b08a16d5320e318e4f0f";
  player.Customization[Part.Voice]="75a11a000000000000001003";
  var actors=type.GetField("actors",flags).GetValue(null);
  type.GetMethod("Register",flags).Invoke(null,new object[]{player,actors});
  Check(!player.Speaker.Play(EPhraseTrigger.OnBreath,true));
  Check(player.Speaker.Play(EPhraseTrigger.OnEnemy,true));
  Check(player.Speaker.calls==1&&AudioSource.last=="UMA_1003");
  Time.realtimeSinceStartup+=10;Bank.all[0].file+=".missing";
  Check(!player.Speaker.Play(EPhraseTrigger.OnEnemy,true)&&player.Speaker.calls==2);
  Console.WriteLine(clips+" samples, voice banks, preview, fallback OK");
 }
}
