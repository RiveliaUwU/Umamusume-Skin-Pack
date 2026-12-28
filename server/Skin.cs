using System.Reflection;
using SPTarkov.DI.Annotations;
using SPTarkov.Server.Core.DI;
namespace ModUmamusumeSkin;

[Injectable(InjectionType=InjectionType.Singleton,TypePriority=OnLoadOrder.PostLoad+100)]
public class ServerMain(WTTServerCommonLib.WTTServerCommonLib common):IOnLoad {
 public async Task OnLoadAsync(CancellationToken cancellationToken){
  await Register("CustomHeadService","CreateCustomHeads","db/CustomHeads",cancellationToken);
  await Register("CustomClothingService","CreateCustomClothing","db/CustomClothing",cancellationToken);
  Console.WriteLine("[ModUmamusumeSkin] 1.4.2 heads and clothing registered");
 }
 async Task Register(string property,string method,string path,CancellationToken ct){
  var service=common.GetType().GetProperty(property)?.GetValue(common)??throw new MissingMemberException(property);
  foreach(string name in new[]{method,method+"Async"}){
   foreach(object[] args in new object[][]{[typeof(ServerMain).Assembly,path],[typeof(ServerMain).Assembly,path,ct],[typeof(ServerMain).Assembly],[typeof(ServerMain).Assembly,ct]}){
    var types=args.Select(a=>a is Assembly?typeof(Assembly):a.GetType()).ToArray();
    var entry=service.GetType().GetMethod(name,types);
    if(entry==null)continue;
    var result=entry.Invoke(service,args);
    if(result is Task task)await task;
    else if(result is ValueTask valueTask)await valueTask;
    return;
   }
  }
  throw new MissingMethodException(property,method);
 }
}
