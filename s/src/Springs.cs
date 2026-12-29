using System;
using System.Numerics;
namespace UmaDualRig;
internal sealed class Springs {
    readonly Random rng=new();
    float clock,blinkAt,earAt;
    bool ready;
    Vector3 pos,right,velocity;
    struct Joint {
        float value,speed;
        public float Step(float goal,float freq,float dt){
            goal=Math.Clamp(goal,-1,1);
            while(dt>0){
                float h=Math.Min(dt,.008f);
                speed+=h*freq*((goal-value)*freq-1.42f*speed);
                value=Math.Clamp(value+h*speed,-1,1);
                dt-=h;
            }
            return 100*value;
        }
    }
    Joint ears,hair,back,tail,lift,fit,pack,web;
    float stride;
    public float Turn,Activity;
    public readonly float[] weights=new float[17];
    float Rand()=>rng.NextSingle();
    public Springs(){clock=Rand()*10;blinkAt=clock+1+Rand()*3;earAt=clock+Rand()*5;}
    public void Tick(float dt,Vector3 p,Vector3 axis,bool armor,bool bag,bool rig=false){
        if(!float.IsFinite(dt)||dt<=0||!float.IsFinite(p.LengthSquared()+axis.LengthSquared())||axis.LengthSquared()<.0001f)return;
        axis=Vector3.Normalize(axis);
        if(!ready||dt>.15f||Vector3.DistanceSquared(p,pos)>2){
            ready=true;pos=p;right=axis;velocity=default;dt=.016f;
        }
        var v=(p-pos)/dt;
        var a=(v-velocity)*(1-MathF.Exp(-12*dt));
        velocity+=a;
        float turn=Vector3.Cross(right,axis).Y/dt;
        float side=Math.Clamp(-Vector3.Dot(a,axis)/dt*.028f-turn*.17f,-1,1);
        float speed=Math.Min(1,velocity.Length()*.18f);
        Turn=turn;Activity=speed;
        float bounce=Math.Clamp(-a.Y/dt*.012f,-.35f,.35f);
        right=axis;pos=p;clock+=dt;
        float b=clock-blinkAt;
        weights[0]=100*Math.Clamp(Math.Min(b/.073f,(.21f-b)/.109f),0,1);
        if(b>.21f)blinkAt=clock+2+Rand()*4;
        weights[1]=Math.Max(0,MathF.Sin(clock*.79f))*(48-30*speed);
        float twitch=clock-earAt;
        if(twitch>.26f)earAt=clock+2+Rand()*5;
        weights[2]=ears.Step(.1f+.24f*speed+Math.Abs(bounce)+(twitch>=0&&twitch<.14f?.62f:0),25,dt);
        // A little lateral motion even during straight walks. Tail lags the head.
        float travel=Math.Min(1,MathF.Sqrt(velocity.X*velocity.X+velocity.Z*velocity.Z)*.27f);
        stride=(stride+dt*(4.4f+4.7f*travel))%(2*MathF.PI);
        float sway=travel*MathF.Sin(stride);
        weights[3]=hair.Step(side+.105f*MathF.Sin(2*clock)+.21f*sway,15,dt);
        weights[4]=back.Step((bag?.57f:.04f)+speed*.36f+bounce+.075f*travel*MathF.Cos(2*stride),13,dt);
        weights[5]=tail.Step(side*.91f+(.27f+.235f*speed)*MathF.Sin(2.6f*clock)+.18f*travel*MathF.Sin(stride-.47f),9,dt);
        weights[6]=lift.Step(.09f+speed*.73f+bounce+.085f*travel*MathF.Sin(2*stride-.63f),11,dt);
        weights[7]=fit.Step(armor?1:0,19,dt);
        weights[8]=pack.Step(bag?(armor?.64f:1):0,19,dt);
        weights[9]=web.Step(rig?(armor?.18f:1):0,19,dt);
        // Cap combined compression during gear swaps as well as layered wear.
        for(int k=7;k<10;k++)weights[k]=Math.Max(0,weights[k]);
        weights[9]=Math.Min(weights[9],100-.82f*weights[7]);
        weights[8]=Math.Min(weights[8],100-.36f*Math.Max(weights[7],weights[9]));
    }
}
internal static class Gear {
    public static int Classify(string value){
        if(string.IsNullOrEmpty(value))return 0;
        var n=value.ToLowerInvariant().Replace("_","").Replace("-","").Replace(" ","");
        if(n.Contains("helmet")||n.Contains("headwear")||n.Contains("ballistichelm"))return 8;
        if(n.Contains("backpack")||n.Contains("rucksack")||n.Contains("daypack"))return 2;
        if(n.Contains("armoredrig")||n.Contains("armouredrig")||n.Contains("platecarrier"))return 1;
        if(n.Contains("chestrig")||n.Contains("tacticalvest")||n.Contains("tacticalrig")||n.Contains("vestgear"))return 4;
        if(n.Contains("armor")||n.Contains("armour")||n.Contains("vest")||n.Contains("carrier"))return 1;
        if(value.Contains("rig_",StringComparison.OrdinalIgnoreCase)&&!n.Contains("rigid")&&!n.Contains("rigroot"))return 4;
        return 0;
    }
}
