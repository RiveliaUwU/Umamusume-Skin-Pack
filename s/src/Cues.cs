using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using HarmonyLib;
namespace UmaDualRig;
internal static class Cues {
    sealed record Line(float start,float[] env,bool tense);
    static readonly Dictionary<int,Line> lines=new();
    static readonly Vector3[] places=new Vector3[12];
    static readonly float[] when=new float[12],strength=new float[12];
    static int cursor,thread;
    public static void Install(Harmony h){
        thread=Environment.CurrentManagedThreadId;
        foreach(var hook in new[]{(typeof(WeaponSoundPlayer),"FireBullet",nameof(Shot),1),
                                  (typeof(BetterAudio),"PlayDropItem",nameof(Drop),2)}){
            try{
                var method=AccessTools.GetDeclaredMethods(hook.Item1).First(m=>m.Name==hook.Item2&&m.GetParameters().Length>hook.Item4&&m.GetParameters()[hook.Item4].ParameterType==typeof(Vector3));
                h.Patch(method,postfix:new HarmonyMethod(typeof(Cues),hook.Item3));
            }catch(Exception e){Driver.Warn(e);}
        }
    }
    public static void Shot(Vector3 __1)=>Hear(__1,1);
    public static void Drop(Vector3 __2)=>Hear(__2,.62f);
    static void Hear(Vector3 p,float power){
        if(Environment.CurrentManagedThreadId!=thread)return;
        int n=cursor++%when.Length;places[n]=p;when[n]=Time.time;strength[n]=power;
    }
    public static void Say(object player,float[] pcm,string reason){
        try{
            if(Environment.CurrentManagedThreadId!=thread)return;
            int id=0;
            if(player!=null){
                if(player is not EFT.Player actor||!actor)return;
                id=actor.transform.GetInstanceID();
            }
            if(lines.Count>128)lines.Clear();
            string s=reason.ToLowerInvariant();
            lines[id]=new Line(Time.realtimeSinceStartup,Face.Envelope(pcm),s.Contains("hurt")||s.Contains("pain")||s.Contains("fight")||s.Contains("enemy")||s.Contains("death")||s.Contains("fire"));
        }catch(Exception e){Driver.Warn(e);}
    }
    public static void StopPreview()=>lines.Remove(0);
    public static int Owner(Transform bone){
        try{
            var player=bone.GetComponentInParent<EFT.Player>();
            return player?player.transform.GetInstanceID():0;
        }catch(Exception e){Driver.Warn(e);return 0;}
    }
    public static void Read(int id,Vector3 head,float time,out float talk,out float alert,out bool tense){
        talk=alert=0;tense=false;
        if(lines.TryGetValue(id,out var line)){
            float t=(Time.realtimeSinceStartup-line.start)*30;
            if(t<0||t>=line.env.Length)lines.Remove(id);
            else{int k=(int)t;float a=line.env[k],b=line.env[Math.Min(k+1,line.env.Length-1)];talk=a+(b-a)*(t-k);tense=line.tense;}
        }
        for(int j=0;j<when.Length;j++){
            float dt=time-when[j];if(dt<0||dt>.52f||strength[j]==0)continue;
            var p=places[j];float x=p.x-head.x,y=p.y-head.y,z=p.z-head.z;
            float radius=strength[j]>.7f?17:5;
            float signal=1-(x*x+y*y+z*z)/(radius*radius);
            if(signal>0)alert=Math.Max(alert,strength[j]*signal*(1-dt/.52f));
        }
    }
}
