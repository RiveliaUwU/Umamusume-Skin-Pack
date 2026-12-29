using System;
using System.Collections.Generic;
using UnityEngine;
using V=System.Numerics.Vector3;
using SMR=UnityEngine.SkinnedMeshRenderer;
namespace UmaDualRig;
internal sealed class Motion {
    readonly Springs state=new();
    static readonly string[] channels={"UMA_Blink","UMA_Smile","UMA_Ears","UMA_Hair","UMA_HairBack","UMA_Tail","UMA_TailLift","UMA_Fit","UMA_Pack","UMA_Webbing","UMA_Talk","UMA_Focus","UMA_LookX","UMA_LookY","UMA_Helmet","UMA_ClearPack","UMA_Breathe"};
    readonly Face face=new();
    readonly List<(SMR renderer,int[] keys,float[] sent,int mesh)> bindings=new();
    int owner;
    float previousTilt;
    bool helmet;
    bool armor,bag,rig;
    float last;
    static V Point(Transform t){var p=t.position;return new V(p.x,p.y,p.z);}
    public void Refresh(Rig g,Dictionary<int,int> equipment){
        owner=Cues.Owner(g.native[0]);
        helmet=(equipment.GetValueOrDefault(g.native[15].GetInstanceID())&8)!=0;
        bindings.RemoveAll(b=>!b.renderer||!b.renderer.sharedMesh||b.renderer.sharedMesh.GetInstanceID()!=b.mesh||!g.parts.Contains(b.renderer));
        int flags=0;
        for(int i=11;i<=13;i++)flags|=equipment.GetValueOrDefault(g.native[i].GetInstanceID());
        armor=(flags&1)!=0;bag=(flags&2)!=0;rig=(flags&4)!=0;
        foreach(var r in g.parts){
            var m=r.sharedMesh;
            if(!m||m.blendShapeCount==0)continue;
            bool known=false;
            foreach(var b in bindings)if(b.renderer==r){known=true;break;}
            if(known)continue;
            int[] map=new int[m.blendShapeCount];var sent=new float[map.Length];
            for(int j=0;j<map.Length;j++){map[j]=Array.IndexOf(channels,m.GetBlendShapeName(j));sent[j]=-500;}
            bindings.Add((r,map,sent,m.GetInstanceID()));
        }
    }
    public void Update(Transform[] bones){
        if(bindings.Count==0)return;
        float now=Time.time,dt=now-last;
        if(dt<=0)return;
        var head=bones[15].position;
        var p=new V(head.x,head.y,head.z);
        var hips=Point(bones[0]);
        state.Tick(dt,V.Lerp(hips,p,.55f),Point(bones[38])-Point(bones[17]),armor,bag,rig);
        Cues.Read(owner,head,now,out var speech,out var noise,out var tense);
        float tilt=(p-hips).Y;
        float pitch=dt<.15f?Math.Clamp((tilt-previousTilt)/dt*.24f,-.7f,.7f):0;
        previousTilt=tilt;last=now;
        face.Tick(state.weights,dt,now,state.Turn,pitch,state.Activity,speech,noise,tense,helmet,bag);
        foreach(var b in bindings){
            var r=b.renderer;
            if(!r||!r.enabled)continue;
            for(int i=0;i<b.keys.Length;i++){
                int k=b.keys[i];if(k<0)continue;
                float value=state.weights[k];
                if(Math.Abs(value-b.sent[i])<.15f&&!(value==0&&b.sent[i]!=0))continue;
                r.SetBlendShapeWeight(i,value);b.sent[i]=value;
            }
        }
    }
    public static int Identify(SMR r){
        if(!r.sharedMesh)return 0;
        string name=(r.name+" "+r.sharedMesh.name).ToLowerInvariant();
        int flag=Gear.Classify(name);
        var parent=r.transform.parent;
        for(int i=0;i<2&&flag==0&&parent;i++,parent=parent.parent)
            flag=Gear.Classify(parent.name);
        return flag;
    }
}
