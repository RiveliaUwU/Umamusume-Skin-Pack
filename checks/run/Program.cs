using System;
using System.Collections.Generic;
using System.Reflection;
using System.Linq;
using UnityEngine;
using UmaVoices;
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
class Keys:IInputSystem { public bool GetKeyDown(KeyCode k)=>(int)k==290; }
class Test {
 static void Check(bool ok){if(!ok)throw new Exception("Test failed");}
 static void Main(string[] args){
  Bank.Load(args[0]);Check(Bank.all.Count==11);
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
   foreach(var c in b.clips){Check(b.Samples(c).Length==c.count);clips++;}
   Time.realtimeSinceStartup+=10;driver.Update();
   Check(AudioSource.last=="UMA_"+b.id);
  }
  Check(UnityEngine.Object.destroyed==11);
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
  Console.WriteLine(clips+" samples, 11 heads, 11 AI profiles, preview, fallback OK");
 }
}
