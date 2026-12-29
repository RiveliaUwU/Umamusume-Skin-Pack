using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.IO;
using System.Reflection;
using BepInEx;
using BepInEx.Unity.IL2CPP;
using UnityEngine;
using Obj=UnityEngine.Object;
using SMR=UnityEngine.SkinnedMeshRenderer;
namespace UmaDualRig;

[BepInPlugin("rivalia.umamusumeskin","Umamusume Skin Pack","1.5.0")]
public sealed class Plugin:BasePlugin {
    internal static Action<string> LogLine=Console.WriteLine;
    public override void Load(){
        UmaSkinAudio.Plugin.Init(this);
        try{
            var log=typeof(BasePlugin).GetProperty("Log")?.GetValue(this);
            if(log!=null)LogLine=s=>log.GetType().GetMethod("LogInfo",new[]{typeof(object)})?.Invoke(log,new object[]{"[UmaDualRig] "+s});
            var path=Path.GetDirectoryName(typeof(Plugin).Assembly.Location);
            Driver.Configure(path);
            VestFit.Configure(path);
            var m=typeof(BasePlugin).GetMethods(BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance)
                .First(x=>x.Name=="AddComponent"&&x.IsGenericMethodDefinition&&x.GetParameters().Length==0);
            m.MakeGenericMethod(typeof(Driver)).Invoke(this,null);
            LogLine("1.5.0 RC2 ready. Native third-person animation, UMA morphs only.");
        }catch(Exception e){LogLine("Disabled: "+e.GetBaseException().Message);}
    }
}

// Interop arrays are Il2CppReferenceArray<Transform> in-game and managed arrays in tests.
internal static class Bridge {
    static readonly PropertyInfo bones=typeof(SMR).GetProperty("bones");
    static readonly MethodInfo find=typeof(Obj).GetMethods(BindingFlags.Static|BindingFlags.Public)
        .First(m=>m.Name=="FindObjectsOfType"&&m.IsGenericMethodDefinition&&m.GetParameters().Length==0)
        .MakeGenericMethod(typeof(SMR));
    static T[] Read<T>(object data){
        if(data is T[] native)return native;
        var t=data.GetType();
        int n=Convert.ToInt32(t.GetProperty("Length").GetValue(data));
        var result=new T[n];var get=t.GetMethods().First(x=>x.Name=="get_Item"&&x.GetParameters().Length==1);
        var args=new object[1];
        for(int j=0;j<n;j++){args[0]=j;result[j]=(T)get.Invoke(data,args);}
        return result;
    }
    public static SMR[] Find()=>Read<SMR>(find.Invoke(null,null));
    public static Transform[] Bones(SMR r)=>Read<Transform>(bones.GetValue(r));
    public static void Bind(SMR r,Transform[] array){
        var t=bones.PropertyType;
        if(t.IsInstanceOfType(array)){bones.SetValue(r,array);return;}
        var ctor=t.GetConstructor(new[]{typeof(Transform[])});
        if(ctor!=null){bones.SetValue(r,ctor.Invoke(new object[]{array}));return;}
        var target=Activator.CreateInstance(t,new object[]{(long)array.Length});
        var setter=t.GetMethods().First(x=>x.Name=="set_Item"&&x.GetParameters().Length==2);
        for(int i=0;i<array.Length;i++)setter.Invoke(target,new object[]{i,array[i]});
        bones.SetValue(r,target);
    }
}
// Never replace the game skeleton. Weapon IK, reloads and posture changes
// may run after our LateUpdate. Unity skins the mesh from the final pose.
internal sealed class Rig {
    public readonly Transform[] native;
    public readonly string name;
    public readonly Motion motion=new();
    public readonly List<SMR> parts=new();
    public Rig(Transform[] src,string skin){ native=src;name=skin; }
    public void Restore(SMR r){
        if(!r)return;
        try{
            var mesh=r.sharedMesh;
            if(mesh)for(int j=0;j<mesh.blendShapeCount;j++)
                if(mesh.GetBlendShapeName(j).StartsWith("UMA_"))r.SetBlendShapeWeight(j,0);
        }catch(Exception e){Driver.Warn(e);}
    }
    public void Close(){foreach(var r in parts)Restore(r);}
}
public sealed class Driver:MonoBehaviour {
    public Driver(IntPtr p):base(p){}
    static string[] labels;
    static readonly Dictionary<string,float[]> profiles=new();
    static readonly HashSet<string> warnings=new();
    readonly List<Rig> rigs=new();
    readonly Headwear hats=new();
    readonly VestFit fits=new();
    readonly RigidShells shells=new();
    float next;
    internal static void Warn(Exception e){
        string m=e.GetBaseException().Message;
        if(warnings.Count<12&&warnings.Add(m))Plugin.LogLine(m);
    }
    internal static void Configure(string path){
        labels=File.ReadAllLines(Path.Combine(path,"bones.txt"));
        if(labels.Length!=58)throw new InvalidDataException("Expected 58 bone names");
        profiles.Clear();
        foreach(string line in File.ReadLines(Path.Combine(path,"profiles.txt"))){
            if(string.IsNullOrWhiteSpace(line)||line.TrimStart().StartsWith("#"))continue;
            var s=line.Split(new[]{' ','\t'},StringSplitOptions.RemoveEmptyEntries);
            var a=s.Skip(1).Select(x=>float.Parse(x,CultureInfo.InvariantCulture)).ToArray();
            if(a.Length!=3||!(a[0]>=0&&a[0]<=1)||a.Skip(1).Any(x=>!(x>=.65f&&x<=1.4f)))throw new InvalidDataException(line);
            if(a[0]>0)profiles.Add(s[0],a);
        }
    }
    static string Skin(SMR r){
        var mesh=r.sharedMesh;if(!mesh)return null;
        string n=mesh.name.Replace(" (Instance)","").Replace("(Clone)","").Trim();
        int k=n.IndexOf('_');if(k<=0)return null;
        string suffix=n.Substring(k);
        if(suffix!="_upper_mesh"&&suffix!="_lower_mesh"&&suffix!="_head_mesh")return null;
        string key=n.Substring(0,k);
        return profiles.ContainsKey(key)?key:null;
    }
    void Scan(){
        // Remove stale assignments before touching a recycled renderer.
        for(int i=rigs.Count-1;i>=0;i--){
            var rig=rigs[i];
            for(int j=rig.parts.Count-1;j>=0;j--){
                var r=rig.parts[j];
                if(r&&r.gameObject.activeInHierarchy&&Skin(r)==rig.name){
                    var current=Bridge.Bones(r);
                    if(current.Length==58&&current[0]&&rig.native[0]&&!current.Where((t,j)=>!t||!rig.native[j]||t.GetInstanceID()!=rig.native[j].GetInstanceID()).Any())continue;
                }
                rig.Restore(r);rig.parts.RemoveAt(j);
            }
            if(rig.parts.Count==0){rig.Close();rigs.RemoveAt(i);}
        }
        var equipment=new Dictionary<int,int>();
        var bound=new HashSet<int>();
        foreach(var existing in rigs)foreach(var part in existing.parts)if(part)bound.Add(part.GetInstanceID());
        var renderers=Bridge.Find();
        foreach(var r in renderers){
            try{
                if(!r||!r.enabled)continue;
                string skin=Skin(r);if(skin==null)continue;
                if(!bound.Add(r.GetInstanceID()))continue;
                var src=Bridge.Bones(r);
                if(src.Length!=58||src.Where((t,j)=>!t||t.name!=labels[j]).Any())continue;
                var rig=rigs.FirstOrDefault(g=>g.name==skin&&g.native[0].GetInstanceID()==src[0].GetInstanceID());
                if(rig!=null&&src.Where((t,j)=>t.GetInstanceID()!=rig.native[j].GetInstanceID()).Any())continue;
                if(rig==null){
                    rig=new Rig(src,skin);rigs.Add(rig);
                    Plugin.LogLine("Native pose active: "+skin);
                }
                rig.parts.Add(r);
            }catch(Exception e){Warn(e);}
        }
        hats.Scan(rigs);
        fits.Scan(renderers,rigs,equipment,hats);
        shells.Scan(rigs,equipment,hats);
        foreach(var g in rigs)try{g.motion.Refresh(g,equipment);}catch(Exception e){Warn(e);}
    }
    public void LateUpdate(){
        float time=Time.realtimeSinceStartup;
        if(time>=next){
            next=time+2;
            try{Scan();}catch(Exception e){Warn(e);}
        }
        for(int i=rigs.Count-1;i>=0;i--){
            var g=rigs[i];
            try{
                if(g.native[0]&&g.parts.Count>0){
                    bool visible=false;
                    foreach(var r in g.parts)if(r&&r.enabled&&r.isVisible){visible=true;break;}
                    if(visible){try{g.motion.Update(g.native);}catch(Exception e){Warn(e);}}
                    continue;
                }
            }catch(Exception e){Warn(e);}
            g.Close();rigs.RemoveAt(i);
        }
    }
    public void OnDestroy(){
        foreach(var g in rigs)g.Close();
        fits.Close();shells.Close();rigs.Clear();
    }
}
