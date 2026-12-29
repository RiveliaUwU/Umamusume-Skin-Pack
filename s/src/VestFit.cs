using System;
using System.IO;
using System.Collections.Generic;
using UnityEngine;
using SMR=UnityEngine.SkinnedMeshRenderer;
namespace UmaDualRig;

// Child transforms belong exclusively to the equipped renderer.
// Native spine, weapon and hand transforms always remain unmodified.
internal sealed class VestFit {
    static float amount=.19f;
    internal static void Configure(string path){
        try {
            var file=Path.Combine(path,"vest-fit.txt");
            if(File.Exists(file)&&int.TryParse(File.ReadAllText(file).Trim(),out int percent))
                amount=Math.Clamp(percent,0,24)*.01f;
        }catch(Exception e){Driver.Warn(e);}
    }
    sealed class Fit {
        public SMR r;
        public int mesh,kind;
        public Dictionary<int,Transform> original=new();
        public List<GameObject> proxies=new();
        public bool Untie(Transform[] bones){
            bool changed=false;
            for(int j=0;j<bones.Length;j++)if(bones[j]&&original.TryGetValue(bones[j].GetInstanceID(),out var src)){
                bones[j]=src;changed=true;
            }
            return changed;
        }
        public void Release(){
            if(r){
                var current=Bridge.Bones(r);
                if(Untie(current))Bridge.Bind(r,current);
            }
            foreach(var go in proxies)if(go)UnityEngine.Object.Destroy(go);
        }
    }
    readonly Dictionary<int,Fit> active=new();
    readonly HashSet<int> logged=new();
    public void Scan(SMR[] all,List<Rig> rigs,Dictionary<int,int> flags,Headwear hats=null){
        var spine=new Dictionary<int,int>();
        var keep=new HashSet<int>();
        foreach(var g in rigs){
            bool top=false;
            foreach(var part in g.parts)if(part&&part.enabled&&part.sharedMesh&&part.sharedMesh.name.Contains("_head_mesh")&&g.native[15])spine[g.native[15].GetInstanceID()]=15;
            foreach(var part in g.parts)
                if(part&&part.enabled&&part.sharedMesh&&part.sharedMesh.name.Contains("_upper_mesh"))top=true;
            if(top)for(int j=11;j<=13;j++)if(g.native[j])spine[g.native[j].GetInstanceID()]=j;
        }
        if(spine.Count>0)foreach(var r in all)try{
            if(!r||!r.enabled||!r.gameObject.activeInHierarchy||!r.sharedMesh)continue;
            var mesh=r.sharedMesh;
            if(mesh.name.Contains("_head_mesh")||mesh.name.Contains("_upper_mesh")||mesh.name.Contains("_lower_mesh")||mesh.name.Contains("_hand_mesh"))continue;
            int kind=hats?.renderers.Contains(r.GetInstanceID())==true?8:Motion.Identify(r);
            if(kind==8&&Headwear.Soft(mesh.name))continue;
            if(kind==0)continue;
            int id=r.GetInstanceID();
            var bones=Bridge.Bones(r);
            active.TryGetValue(id,out var old);
            bool stays=old!=null&&old.r&&old.Untie(bones)&&old.mesh==mesh.GetInstanceID()&&old.kind==kind;
            bool matched=false;
            foreach(var t in bones)if(t&&spine.TryGetValue(t.GetInstanceID(),out int matchSlot)&&(matchSlot==15)==(kind==8)){
                matched=true;
                int key=t.GetInstanceID();flags[key]=flags.GetValueOrDefault(key)|kind;
            }
            if(!matched||(kind!=2&&kind!=8&&amount<=0))continue;
            if(stays){keep.Add(id);continue;}
            if(old!=null){old.Release();active.Remove(id);}
            var fit=new Fit{r=r,mesh=mesh.GetInstanceID(),kind=kind};
            try{
                for(int j=0;j<bones.Length;j++){
                    var t=bones[j];
                    if(!t||!spine.TryGetValue(t.GetInstanceID(),out int slot)||(slot==15)!=(kind==8))continue;
                    float depth=amount*(kind==4?1f:.90f);
                    // SPT torso bind pose: X vertical, Y anterior, Z lateral.
                    // Center the depth reduction forward of the spine, nearer the chest.
                    float center=slot==13?.109f:slot==12?.071f:.044f;
                    var child=new GameObject("UMA_VestFit_"+slot);
                    fit.proxies.Add(child);
                    var v=child.transform;
                    v.SetParent(t,false);
                    if(kind==8){
                        // Increase shell clearance around the wider head, keeping the jaw free.
                        v.localPosition=new Vector3(-.015f,-.006f,0);
                        v.localScale=new Vector3(1.13f,1.145f,1.18f);
                    }else if(kind==2){
                        v.localPosition=new Vector3(0,slot==13?.013f:.009f,0);
                        v.localScale=new Vector3(1,.975f,.935f);
                    }else{
                    v.localPosition=new Vector3(0,depth*center,0);
                    v.localScale=new Vector3(1,1-depth,1-depth*.55f);
                    }
                    fit.original[v.GetInstanceID()]=t;
                    bones[j]=v;
                }
                Bridge.Bind(r,bones);
                active[id]=fit;keep.Add(id);
                if(logged.Add(kind))Plugin.LogLine((kind==8?"Helmet fit active: ":kind==2?"Backpack fit active: ":"Vest fit active: ")+mesh.name+" ("+kind+")");
            }catch{fit.Release();throw;}
        }catch(Exception e){Driver.Warn(e);}
        foreach(var id in new List<int>(active.Keys))if(!keep.Contains(id))Drop(id);
    }
    void Drop(int id){
        try{active[id].Release();active.Remove(id);}catch(Exception e){Driver.Warn(e);}
    }
    public void Close(){foreach(var id in new List<int>(active.Keys))Drop(id);}
}
