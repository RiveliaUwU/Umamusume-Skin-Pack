using System;
using System.Collections.Generic;
using UnityEngine;
namespace UmaDualRig;
// Rigid shell meshes can be attached directly beneath a head bone.
// Skip colliders, socket parents, skinned parts and all non-UMA heads.
internal sealed class RigidShells {
    record Entry(Transform node,Vector3 original,Vector3 applied);
    readonly Dictionary<int,Entry> fitted=new();
    static bool Same(Vector3 a,Vector3 b)=>Math.Abs(a.x-b.x)+Math.Abs(a.y-b.y)+Math.Abs(a.z-b.z)<.0001f;
    public void Scan(List<Rig> rigs,Dictionary<int,int> flags,Headwear hats=null){
        var kept=new HashSet<int>();
        if(hats!=null){
            foreach(int id in hats.heads)flags[id]=flags.GetValueOrDefault(id)|8;
            foreach(var item in hats.rigid)try{Fit(item,kept);}catch(Exception e){Driver.Warn(e);}
        }
        foreach(var g in rigs)try{
            if(!g.parts.Exists(r=>r&&r.enabled&&r.sharedMesh&&r.sharedMesh.name.Contains("_head_mesh")))continue;
            var head=g.native[15];if(!head)continue;
            foreach(var r in head.GetComponentsInChildren<MeshRenderer>()){
                if(!r||!r.enabled||!r.gameObject.activeInHierarchy)continue;
                var node=r.transform;if(node==head)continue;
                string tag=r.name;
                for(int j=0;j<5&&node&&node!=head;j++,node=node.parent)tag+=" "+node.name;
                tag=tag.ToLowerInvariant();
                if(Headwear.Soft(tag)||(!tag.Contains("helmet")&&!tag.Contains("ballistichelm")&&!tag.Contains("headwear")&&!tag.Contains("6b47")&&!tag.Contains("lshz")&&!tag.Contains("mich200")))continue;
                flags[head.GetInstanceID()]=flags.GetValueOrDefault(head.GetInstanceID())|8;
                Fit(r,kept);
            }
        }catch(Exception e){Driver.Warn(e);}
        foreach(var key in new List<int>(fitted.Keys))if(!kept.Contains(key))Remove(key);
    }
    void Fit(MeshRenderer r,HashSet<int> kept){
        if(!r||!r.enabled||!r.gameObject.activeInHierarchy)return;
        var node=r.transform;
        var tag=r.name.ToLowerInvariant();
        if(node.childCount!=0||tag.Contains("visor")||tag.Contains("mount")||tag.Contains("glass")||tag.Contains("strap")||tag.Contains("nvg")||tag.Contains("light")||node.GetComponent("Collider"))return;
        int id=node.GetInstanceID();if(!kept.Add(id))return;
        var s=node.localScale;
        if(fitted.TryGetValue(id,out var old)&&old.node&&Same(s,old.applied))return;
        var applied=new Vector3(s.x*1.15f,s.y*1.15f,s.z*1.15f);
        node.localScale=applied;fitted[id]=new(node,s,applied);
    }
    void Remove(int key){
        var entry=fitted[key];fitted.Remove(key);
        if(entry.node&&Same(entry.node.localScale,entry.applied))entry.node.localScale=entry.original;
    }
    public void Close(){foreach(var id in new List<int>(fitted.Keys))Remove(id);}
}
