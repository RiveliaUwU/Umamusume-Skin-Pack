using System;
namespace UmaDualRig;
internal sealed class Face {
    readonly Random rng=new();
    float next,blinkX,blinkY,lookX,lookY,focus,mouth,phase,effort;
    public Face(){phase=rng.NextSingle()*6.28f;}
    // 30 measurements per second, adaptive floor and soft peaks.
    internal static float[] Envelope(float[] pcm){
        const int frame=735;
        var env=new float[(pcm.Length+frame-1)/frame];
        float peak=.008f;
        for(int i=0;i<env.Length;i++){
            int a=i*frame,b=Math.Min(a+frame,pcm.Length);float sum=0;
            for(int j=a;j<b;j++)sum+=pcm[j]*pcm[j];
            env[i]=MathF.Sqrt(sum/(b-a));peak=Math.Max(peak,env[i]);
        }
        for(int k=0;k<env.Length;k++)env[k]=MathF.Sqrt(Math.Clamp((env[k]/peak-.042f)*1.32f,0,1));
        return env;
    }
    public void Tick(float[] w,float dt,float time,float turn,float pitch,float intensity,float talking,float alert,bool tense,bool helm,bool pack){
        dt=Math.Clamp(dt,0,.12f);
        if(time>=next){
            next=time+.8f+2.7f*rng.NextSingle();
            blinkX=(rng.NextSingle()-.5f)*.96f;blinkY=(rng.NextSingle()-.5f)*.54f;
        }
        float Ease(float a,float b,float rate)=>a+(b-a)*(1-MathF.Exp(-rate*dt));
        float open=1-w[0]*.01f;
        lookX=Ease(lookX,Math.Clamp(blinkX+turn*.28f,-1,1),20);
        lookY=Ease(lookY,Math.Clamp(blinkY+pitch,-1,1),16);
        focus=Ease(focus,Math.Max(alert,tense?.78f:talking*.24f),10);
        mouth=Ease(mouth,talking,talking>mouth?40:23);
        w[1]=(1-focus)*Math.Max(w[1],tense?0:mouth*42);
        w[2]=Math.Min(100,w[2]+alert*62);
        w[10]=mouth*100;w[11]=focus*100;
        w[12]=lookX*open*100;w[13]=lookY*open*100;
        w[14]=Ease(w[14],helm?100:0,10);
        w[15]=Ease(w[15],pack?68:0,9);
        if(helm){w[3]*=.56f;w[4]*=.51f;w[2]*=.74f;}
        effort=Ease(effort,intensity,2);
        phase=(phase+dt*(1.55f+effort*1.25f))%6.283185f;
        w[16]=(1+MathF.Sin(phase))*(46-22*effort)*(1-.003f*Math.Max(w[7],w[9]));
    }
}
