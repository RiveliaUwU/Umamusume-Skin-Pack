using System;
using System.IO;
using System.Linq;
using System.Globalization;
using UmaDualRig;
using V=System.Numerics.Vector3;
CultureInfo.CurrentCulture=CultureInfo.InvariantCulture;
foreach(var line in File.ReadAllLines("BepInEx/plugins/UmaDualRig/profiles.txt")){
string skin=line.Split(' ')[0];
var cfg=line.Trim().Split(' ').Skip(1).Select(float.Parse).ToArray();
var solver=new Solver();var src=new Pose();var dst=new Pose();
foreach(var pose in new[]{"T","rest"}){
 var lines=File.ReadAllLines(pose+".in");
 for(int j=0;j<58;j++){
  var data=lines[j].Split(' ').Select(float.Parse).ToArray();
  src.p[j]=new(data[0],data[1],data[2]);src.q[j]=new(data[3],data[4],data[5],data[6]);
 }
 solver.Solve(src,dst,cfg);
 Console.WriteLine(pose+" arm scale "+solver.ArmScale);
 if(solver.ArmScale>=.9f)throw new Exception("pose");
 using var w=new StreamWriter(skin+pose+".out");
 for(int j=0;j<58;j++){
  var p=dst.p[j];var q=dst.q[j];
  var scale=j>=17&&j!=37?solver.ArmScale:1f;
  w.WriteLine($"{p.X} {p.Y} {p.Z} {q.X} {q.Y} {q.Z} {q.W} {scale}");
 }
 var rng=new Random(42);
 for(int k=0;k<5000;k++){
  src.p[21]=new V(rng.NextSingle()*.4f-.2f,-.3f,1.3f);
  src.p[42]=src.p[21]+new V(rng.NextSingle()*.36f,-.12f,0);
  solver.Solve(src,dst,cfg);
  if(!src.p.SequenceEqual(dst.p)||solver.ArmScale!=1)throw new Exception("contact");
 }
}
Console.WriteLine("10,000 close-hand cases preserved.");
}
