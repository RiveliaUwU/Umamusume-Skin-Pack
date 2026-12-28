// Minimal contracts + headless tests only. Never ship these DLLs with the plugin.
using System;
namespace UnityEngine {
 public struct Vector3 {public float x,y,z;public Vector3(float a,float b,float c){x=a;y=b;z=c;}}
 public struct Quaternion {public float x,y,z,w;public Quaternion(float a,float b,float c,float d){x=a;y=b;z=c;w=d;}}
 public class Object {
  public string name{get;set;}
  static int next;
  readonly int id=++next;
  public int GetInstanceID()=>id;
  bool destroyed;
  public static implicit operator bool(Object o)=>o!=null&&!o.destroyed;
  public static void Destroy(Object o){o.destroyed=true;}
  public static SkinnedMeshRenderer[] scene;
  public static T[] FindObjectsOfType<T>() where T:Object => (T[])(object)scene;
 }
 public class Component:Object {public GameObject gameObject{get;set;}}
 public class MonoBehaviour:Component {public MonoBehaviour(IntPtr ptr){}}
 public class GameObject:Object {
  public Transform transform{get;}
  public bool activeInHierarchy{get;set;}=true;
  public GameObject(string label){name=label;transform=new Transform{gameObject=this,name=label};}
 }
 public class Transform:Component {
  public Transform parent{get;set;}
  public Vector3 position{get;set;}
  public Quaternion rotation{get;set;}=new(0,0,0,1);
  public Vector3 lossyScale{get;set;}=new(1,1,1);
  public Vector3 localScale{get;set;}=new(1,1,1);
  public void SetParent(Transform t,bool worldPositionStays){parent=t;}
  public void SetPositionAndRotation(Vector3 p,Quaternion q){position=p;rotation=q;}
 }
 public class Mesh:Object{}
 public class Renderer:Component{public bool enabled{get;set;}=true;public bool isVisible{get;set;}=true;}
 public class SkinnedMeshRenderer:Renderer{public Mesh sharedMesh{get;set;}public Transform[] bones{get;set;}}
 public static class Time{public static float realtimeSinceStartup{get;set;}}
}
namespace UnityEngine {public enum KeyCode { F9=290 }}
