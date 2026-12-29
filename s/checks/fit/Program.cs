using UnityEngine;
using UmaDualRig;
var rig=new Rig();
var head=new SkinnedMeshRenderer("oguricap_head_mesh",rig.native);
var helmet=new SkinnedMeshRenderer("helmet_1",rig.native);
var top=new SkinnedMeshRenderer("oguricap_upper_mesh",rig.native);
rig.parts.Add(top);rig.parts.Add(head);
var armor=new SkinnedMeshRenderer("body_armor",rig.native);
var web=new SkinnedMeshRenderer("chest_rig",rig.native);
var other=new SkinnedMeshRenderer("armour",new Rig().native);
var bag=new SkinnedMeshRenderer("backpack",rig.native);
var fit=new VestFit();
void Scan()=>fit.Scan([top,armor,web,bag,other,helmet],[rig],new());
void Assert(bool ok){if(!ok)throw new Exception();}
Scan();
var proxy=armor.bones[13];
for(int j=0;j<20;j++)Scan();
Assert(proxy==armor.bones[13]&&proxy.parent==rig.native[13]);
Assert(Math.Abs(proxy.localScale.y-.829f)<.001f&&Math.Abs(web.bones[12].localScale.y-.81f)<.001f);
Assert(top.bones[13]==rig.native[13]&&other.bones[13].parent==null&&bag.bones[12].parent==rig.native[12]&&helmet.bones[15].parent==rig.native[15]&&helmet.bones[12]==rig.native[12]);
for(int i=14;i<58;i++)Assert(armor.bones[i]==rig.native[i]&&web.bones[i]==rig.native[i]);
for(int frame=0;frame<160;frame++){
 foreach(int k in new[]{17,18,19,20,21,22,38,39,40,41,42,43}){
  rig.native[k].position=new Vector3(frame,k,MathF.Sin(frame*.1f));
  Assert(top.bones[k]==rig.native[k]&&helmet.bones[k]==rig.native[k]&&bag.bones[k]==rig.native[k]&&armor.bones[k]==rig.native[k]);
 }
 if(frame%20==0)Scan();
}
web.enabled=false;Scan();Assert(web.bones[12]==rig.native[12]);
rig.parts.Clear();Scan();Assert(armor.bones[13]==rig.native[13]);
rig.parts.Add(top);rig.parts.Add(head);Scan();fit.Close();Assert(armor.bones[13]==rig.native[13]);
Assert(helmet.bones[15]==rig.native[15]&&bag.bones[12]==rig.native[12]);
Console.WriteLine("PASS helmet, 160 simulated arm poses, armor + rig, stable scans, backpack, non-UMA, hands, removal and cleanup");
var shell=new MeshRenderer{name="helmet_shell"};
shell.transform.localScale=new(1,1,1);
rig.native[15].children=[shell];
var shells=new RigidShells();
for(int i=0;i<30;i++)shells.Scan([rig],new());
Assert(Math.Abs(shell.transform.localScale.x-1.15f)<.001f);
shell.enabled=false;shells.Scan([rig],new());Assert(shell.transform.localScale.x==1);
Console.WriteLine("PASS rigid helmet restored");
var playerBody=new EFT.PlayerBody();
rig.native[15].owner=playerBody;
var unknown=new SkinnedMeshRenderer("plastic_01",rig.native);
var slot=new EFT.PlayerBody.SlotView{Model=new GameObject("6B47"),Renderers=[unknown]};
playerBody.SlotViews[EFT.InventoryLogic.EquipmentSlot.Headwear]=slot;
var hw=new Headwear();var flags=new Dictionary<int,int>();
for(int i=0;i<5;i++){
 hw.Scan([rig]);fit.Scan([unknown],[rig],flags,hw);shells.Scan([rig],flags,hw);
 Assert(flags[rig.native[15].GetInstanceID()]==8&&unknown.bones[15].parent==rig.native[15]);
 Assert(unknown.bones[15].localScale.z==1.18f&&unknown.bones[15].localPosition.x<0);
}
slot.Model=null;flags.Clear();hw.Scan([rig]);fit.Scan([unknown],[rig],flags,hw);shells.Scan([rig],flags,hw);
Assert(unknown.bones[15]==rig.native[15]&&flags.Count==0);
slot.Model=new GameObject("beanie");hw.Scan([rig]);Assert(hw.heads.Count==0);
Console.WriteLine("PASS Headwear slot generic name, removal, soft hat");
Cues.Install(new HarmonyLib.Harmony());
var a=new EFT.Player();var b=new EFT.Player();
var signal=Enumerable.Repeat(.2f,2205).ToArray();
Cues.Say(a,signal,"fight");Cues.Shot(new Vector3(1,0,0));
Cues.Read(a.transform.GetInstanceID(),new Vector3(0,0,0),1,out var voice,out var noise,out var tense);
Assert(voice>.9f&&noise>.9f&&tense);
Cues.Read(b.transform.GetInstanceID(),new Vector3(24,0,0),1,out voice,out noise,out tense);
Assert(voice==0&&noise==0&&!tense);
Time.realtimeSinceStartup=1.5f;
Cues.Read(a.transform.GetInstanceID(),new Vector3(0,0,0),1.6f,out voice,out noise,out tense);
Assert(voice==0&&noise==0&&!tense);
Cues.Drop(new Vector3(1,0,0));
Cues.Read(0,new Vector3(0,0,0),1,out voice,out noise,out tense);
Assert(noise>.4f);
Console.WriteLine("PASS two voice owners, sound range, release");
class WeaponSoundPlayer{public void FireBullet(int n,Vector3 p){}}
class BetterAudio{public void PlayDropItem(int a,int b,Vector3 p){}}
namespace EFT.InventoryLogic{enum EquipmentSlot{Headwear}}
namespace EFT{
class PlayerBody:UnityEngine.Object{
 public class SlotView{public GameObject Model;public UnityEngine.Object[] Renderers;}
 public class Slots:Dictionary<InventoryLogic.EquipmentSlot,SlotView>{public SlotView GetByKey(InventoryLogic.EquipmentSlot key)=>this[key];}
 public Slots SlotViews=new();
}
class Player:UnityEngine.Object{public Transform transform=new();}}
namespace HarmonyLib{
class Harmony{public void Patch(System.Reflection.MethodInfo m,HarmonyMethod postfix){}}
class HarmonyMethod{public HarmonyMethod(Type t,string n){}}
class AccessTools{public static System.Reflection.MethodInfo[] GetDeclaredMethods(Type t)=>t.GetMethods();}
}
namespace UmaDualRig{
class Rig{public Transform[] native=Enumerable.Range(0,58).Select(x=>new Transform()).ToArray();public List<SkinnedMeshRenderer> parts=new();}
static class Plugin{public static void LogLine(string s)=>Console.WriteLine(s);}
static class Driver{public static void Warn(Exception e)=>throw e;}
static class Bridge{public static Transform[] Bones(SkinnedMeshRenderer r)=>r.bones.ToArray();public static void Bind(SkinnedMeshRenderer r,Transform[] t)=>r.bones=t;}
}
namespace UnityEngine{
class Object{static int n;int id=++n;public string name="";public int GetInstanceID()=>id;public static implicit operator bool(Object x)=>x!=null;public static void Destroy(Object o){}}
class GameObject:Object{public T[] GetComponentsInChildren<T>()=>[];public Transform transform=new();public bool activeInHierarchy=true;public GameObject(string n){name=n;}}
class MeshRenderer:Object{public bool enabled=true;public GameObject gameObject=new("");public Transform transform=>gameObject.transform;}
class Transform:Object{public int childCount=>0;public Object GetComponent(string tag)=>null;
 public MeshRenderer[] children=[];public T[] GetComponentsInChildren<T>()=>children.Cast<T>().ToArray();public object owner;public T GetComponentInParent<T>() where T:class=>owner as T;public Transform parent;public Vector3 localScale,localPosition,position=new(0,0,0);public void SetParent(Transform t,bool b)=>parent=t;}
record Vector3(float x,float y,float z);
class Mesh:Object{public int blendShapeCount=>0;public string GetBlendShapeName(int x)=>"";}
class SkinnedMeshRenderer:Object{public T GetComponentInParent<T>() where T:class=>null;public Transform[] bones;public GameObject gameObject=new("");public bool enabled=true;public Transform transform=>gameObject.transform;public Mesh sharedMesh=new();public void SetBlendShapeWeight(int i,float f){}public SkinnedMeshRenderer(string n,Transform[] a){sharedMesh.name=n;bones=a;}}
class Time{public static float time=1f,realtimeSinceStartup=1f;}
}
