namespace UnityEngine {
public class Il2CppStructArray<T>{public T[] data; public Il2CppStructArray(T[] samples){data=samples;}}
public class AudioClip:Object {public string name=>id; public static implicit operator bool(AudioClip a)=>a!=null;
 public string id;public int length;public static AudioClip Create(string s,int n,int ch,int rate,bool stream){
 if(rate!=22050||ch!=1||stream)throw new System.Exception();return new AudioClip{id=s,length=n};}
 public bool SetData(Il2CppStructArray<float> f,int index){return f.data.Length==length&&index==0;}
}
public class AudioSource {public static string last;public static void PlayClipAtPoint(AudioClip c,Vector3 position,float volume){last=c.id;}}
}
