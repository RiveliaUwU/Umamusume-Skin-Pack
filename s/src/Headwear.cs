using System;
using System.Collections.Generic;
using UnityEngine;
using EFT;
using EFT.InventoryLogic;
namespace UmaDualRig;
internal sealed class Headwear {
    public readonly HashSet<int> renderers=new();
    public readonly HashSet<int> heads=new();
    public readonly List<MeshRenderer> rigid=new();
    readonly HashSet<string> reported=new();
    public static bool Soft(string n){
        n=n.ToLowerInvariant();
        return n.Contains("beanie")||n.Contains("baseball")||n.Contains("beret")||n.Contains("bandana")||n.Contains("boonie")||n.Contains("ushanka")||n.Contains("panama")||n.Contains("shemagh")||n.Contains("cap_")||n.Contains("cowboy")||n.Contains("balaclava");
    }
    public void Scan(List<Rig> rigs){
        renderers.Clear();heads.Clear();rigid.Clear();
        foreach(var g in rigs)try{
            if(!g.parts.Exists(r=>r&&r.enabled&&r.sharedMesh&&r.sharedMesh.name.Contains("_head_mesh")))continue;
            var head=g.native[15];if(!head)continue;
            var body=head.GetComponentInParent<PlayerBody>();
            if(!body)foreach(var part in g.parts){body=part.GetComponentInParent<PlayerBody>();if(body)break;}
            if(!body)continue;
            var slots=body.SlotViews;
            if(slots==null||!slots.ContainsKey(EquipmentSlot.Headwear))continue;
            var slot=slots.GetByKey(EquipmentSlot.Headwear);
            if(slot==null)continue;
            var model=slot.Model;
            if(!model||!model.activeInHierarchy||Soft(model.name))continue;
            heads.Add(head.GetInstanceID());
            if(reported.Count<32&&reported.Add(model.name))Plugin.LogLine("UMA Headwear slot: "+model.name);
            var views=slot.Renderers;
            if(views!=null)foreach(var r in views)if(r)renderers.Add(r.GetInstanceID());
            foreach(var r in model.GetComponentsInChildren<MeshRenderer>())if(r){renderers.Add(r.GetInstanceID());rigid.Add(r);}
            foreach(var r in model.GetComponentsInChildren<SkinnedMeshRenderer>())if(r)renderers.Add(r.GetInstanceID());
        }catch(Exception e){Driver.Warn(e);}
    }
}
