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

[BepInPlugin("rivalia.umamusumeskin","Umamusume Skin Pack","1.4.7")]
public sealed class Plugin:BasePlugin {
    internal static Action<string> LogLine=Console.WriteLine;
    public override void Load(){
        UmaSkinAudio.Plugin.Init(this);
        try{
            var log=typeof(BasePlugin).GetProperty("Log")?.GetValue(this);
            if(log!=null)LogLine=s=>log.GetType().GetMethod("LogInfo",new[]{typeof(object)})?.Invoke(log,new object[]{"[UmaDualRig] "+s});
            var path=Path.GetDirectoryName(typeof(Plugin).Assembly.Location);
            Driver.Configure(path);
            var m=typeof(BasePlugin).GetMethods(BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance)
                .First(x=>x.Name=="AddComponent"&&x.IsGenericMethodDefinition&&x.GetParameters().Length==0);
            m.MakeGenericMethod(typeof(Driver)).Invoke(this,null);
            LogLine("Ready. Third-person skins only.");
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
internal sealed class Rig {
    public readonly Transform[] native,visual=new Transform[58];
    readonly Solver solver=new();
    readonly Pose source=new(),result=new();
    readonly float[] ratios;
    public readonly string name;
    public readonly List<SMR> parts=new();
    readonly GameObject root;
    readonly Vector3[] originalScale=new Vector3[58];
    static int Parent(int i){
        if(i==0)return -1;
        if(i==1||i==6||i==11)return 0;
        if(i==16||i==37)return 13;
        if(i>=22&&i<=36&&(i-22)%3==0)return 21;
        if(i>=43&&(i-43)%3==0)return 42;
        return i-1;
    }
    public Rig(Transform[] src,string skin,float[] config){
        native=src;ratios=config;name=skin;
        root=new GameObject("UMA_Visual_"+skin);
        try{
            root.transform.SetParent(src[0].parent,false);
            for(int i=0;i<58;i++){
                var v=new GameObject("UMA_V_"+i).transform;
                int j=Parent(i);
                v.SetParent(j<0?root.transform:visual[j],false);
                var s=src[i].lossyScale;var t=v.parent.lossyScale;
                float Scale(float x,float y)=>Math.Abs(y)<.0001f?1:x/y;
                v.localScale=new Vector3(Scale(s.x,t.x),Scale(s.y,t.y),Scale(s.z,t.z));
                originalScale[i]=v.localScale; visual[i]=v;
            }
            Follow();
        }catch{Obj.Destroy(root);throw;}
    }
    public void Follow(){
        for(int i=0;i<58;i++){
            var p=native[i].position;var q=native[i].rotation;
            source.p[i]=new(p.x,p.y,p.z);source.q[i]=new(q.x,q.y,q.z,q.w);
        }
        solver.Solve(source,result,ratios);
        for(int j=17;j<=38;j+=21){
            var s=originalScale[j];float f=solver.ArmScale;
            visual[j].localScale=new Vector3(f*s.x,f*s.y,f*s.z);
        }
        for(int i=0;i<58;i++){
            var p=result.p[i];var q=result.q[i];
            visual[i].SetPositionAndRotation(new Vector3(p.X,p.Y,p.Z),new Quaternion(q.X,q.Y,q.Z,q.W));
        }
    }
    public void Restore(SMR r){
        if(!r)return;
        var b=Bridge.Bones(r);
        if(b.Length==58&&b[0]&&visual[0]&&b[0].GetInstanceID()==visual[0].GetInstanceID())Bridge.Bind(r,native);
    }
    public void Close(){
        bool safe=true;
        foreach(var r in parts)try{Restore(r);}catch(Exception e){safe=false;Driver.Warn(e);}
        if(safe&&root)Obj.Destroy(root);
    }
}
public sealed class Driver:MonoBehaviour {
    public Driver(IntPtr p):base(p){}
    static string[] labels;
    static readonly Dictionary<string,float[]> profiles=new();
    static readonly HashSet<string> warnings=new();
    readonly List<Rig> rigs=new();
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
                    if(current.Length==58&&current[0]&&rig.visual[0]&&current[0].GetInstanceID()==rig.visual[0].GetInstanceID())continue;
                }
                rig.Restore(r);rig.parts.RemoveAt(j);
            }
            if(rig.parts.Count==0){rig.Close();rigs.RemoveAt(i);}
        }
        foreach(var r in Bridge.Find()){
            try{
                if(!r||!r.enabled)continue;
                string skin=Skin(r);if(skin==null)continue;
                if(rigs.Any(g=>g.parts.Any(x=>x&&x.GetInstanceID()==r.GetInstanceID())))continue;
                var src=Bridge.Bones(r);
                if(src.Length!=58||src.Where((t,j)=>!t||t.name!=labels[j]).Any())continue;
                var rig=rigs.FirstOrDefault(g=>g.name==skin&&g.native[0].GetInstanceID()==src[0].GetInstanceID());
                if(rig!=null&&src.Where((t,j)=>t.GetInstanceID()!=rig.native[j].GetInstanceID()).Any())continue;
                if(rig==null){
                    rig=new Rig(src,skin,profiles[skin]);rigs.Add(rig);
                    Plugin.LogLine("Visual rig created: "+skin);
                }
                rig.parts.Add(r);Bridge.Bind(r,rig.visual);
            }catch(Exception e){Warn(e);}
        }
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
                if(g.native[0]&&g.visual[0]&&g.parts.Count>0){
                    bool visible=false;
                    foreach(var r in g.parts)if(r&&r.enabled&&r.isVisible){visible=true;break;}
                    if(visible)g.Follow();
                    continue;
                }
            }catch(Exception e){Warn(e);}
            g.Close();rigs.RemoveAt(i);
        }
    }
    public void OnDestroy(){
        foreach(var g in rigs)g.Close();
        rigs.Clear();
    }
}
