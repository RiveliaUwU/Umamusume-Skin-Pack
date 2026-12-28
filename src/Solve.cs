using System;
using System.Numerics;
using V=System.Numerics.Vector3;
using Q=System.Numerics.Quaternion;
namespace UmaDualRig;

public sealed class Pose {
    public readonly V[] p=new V[58];
    public readonly Q[] q=new Q[58];
    public void Copy(Pose src){
        Array.Copy(src.p,p,58);
        Array.Copy(src.q,q,58);
    }
}
public sealed class Solver {
    public float ArmScale {get;private set;}=1;
    static float Smooth(float t){
        t=Math.Clamp(t,0f,1f);return t*t*(3-2*t);
    }
    public void Solve(Pose src, Pose dst, float[] r){
        dst.Copy(src);
        ArmScale=1;
        var p=src.p;
        float shoulderWidth=V.Distance(p[17],p[38]);
        if(shoulderWidth<.01f||r[0]<=0)return;
        var lateral=(p[38]-p[17])/shoulderWidth;
        // Only shorten open poses. Contact and crossed-body poses keep native hands.
        float spread=V.Dot(p[42]-p[21],lateral)/shoulderWidth;
        float openness=Smooth((spread-1.30f)/.48f);
        for(int j=17;j<=38;j+=21){
            float span=V.Distance(p[j],p[j+4]);
            float length=V.Distance(p[j],p[j+1])+V.Distance(p[j+1],p[j+4]);
            openness*=Smooth((span/Math.Max(length,.001f)-.81f)/.125f);
        }
        float blend=openness*r[0];
        if(blend<=0)return;
        ArmScale=1f+(r[2]-1f)*blend;
        for(int j=17;j<=38;j+=21){
            var shift=(p[j==17?38:17]-p[j])*(.5f*(1-r[1])*blend);
            // Raise the arm line slightly in a T pose only.
            shift+=(p[15]-p[0])*(.035f*blend*Smooth((spread-2f)/1.5f));
            for(int k=j;k<j+20;k++)
                dst.p[k]=p[j]+shift+(p[k]-p[j])*ArmScale;
        }
    }
}
