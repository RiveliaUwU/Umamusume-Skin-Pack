using Path=System.IO.Path;
using SPTarkov.Server.Core.Models.Spt.Tables;
using SPTarkov.DI.Annotations;
using SPTarkov.Server.Core.DI;
using SPTarkov.Server.Core.Models.Common;
using SPTarkov.Server.Core.Models.Eft.Common.Tables;
using SPTarkov.Server.Core.Models.Enums;
using SPTarkov.Server.Core.Models.Spt.Config;
using SPTarkov.Server.Core.Models.Spt.Mod;
namespace UmaVoiceMenu;
public class Metadata : IModMetadata {
 public string ModGuid {get;init;}="rivalia.umamusumeskin";
 public string Name {get;init;}="ModUmamusumeSkin";
 public string Author {get;init;}="Rivalia";
 public List<string>? Contributors {get;init;}
 public SemanticVersioning.Version Version {get;init;}=new("1.4.7");
 public SemanticVersioning.Range SptVersion {get;init;}=new("~5.0.0");
 public bool HasPrepatcher {get;init;}
 public List<string>? Incompatibilities {get;init;}
 public Dictionary<string,SemanticVersioning.Range>? ModDependencies {get;init;}=new(){["com.wtt.commonlib"]=new(">=4.0.0 <5.0.0")};
 public string? Url {get;init;}
 public string License {get;init;}="MIT (code)";
}
[Injectable(InjectionType=InjectionType.Singleton,TypePriority=OnLoadOrder.TraderRegistration+15)]
public class Menu(TemplateTable templates, LocaleTable locales):IOnLoad {
 public const string Parent="5fc100cf95572123ae738483";
 public static readonly Dictionary<string,string> Voices = new(){
  ["75a11a000000000000001003"]="UMA - Tokai Teio",
  ["75a11a000000000000001006"]="UMA - Oguri Cap",
  ["75a11a000000000000001007"]="UMA - Gold Ship",
  ["75a11a000000000000001009"]="UMA - Daiwa Scarlet",
  ["75a11a000000000000001012"]="UMA - Hishi Amazon",
  ["75a11a000000000000001015"]="UMA - T.M. Opera O",
  ["75a11a000000000000001016"]="UMA - Narita Brian",
  ["75a11a000000000000001017"]="UMA - Symboli Rudolf",
  ["75a11a000000000000001021"]="UMA - Tamamo Cross",
  ["75a11a000000000000001032"]="UMA - Agnes Tachyon",
  ["75a11a000000000000001034"]="UMA - Inari One",
 };
 public Task OnLoadAsync(CancellationToken cancellationToken){
  var native=templates.Customization.Values.Where(x=>x.Parent==Parent &&
   !Voices.ContainsKey(x.Id.ToString()) && x.Properties!=null && !string.IsNullOrEmpty(x.Properties.Name) &&
   x.Properties.Side?.Any(s=>s=="Usec"||s=="Bear")==true)
   .OrderByDescending(x=>x.Properties!.Name!.StartsWith("Usec",StringComparison.OrdinalIgnoreCase) ||
                        x.Properties.Name.StartsWith("Bear",StringComparison.OrdinalIgnoreCase)).FirstOrDefault();
  if(native==null){
   Console.WriteLine("[UmaVoices] No PMC voice template found. Native voices unchanged.");
   return Task.CompletedTask;
  }
  // The local client uses a real PMC bank for sounds outside the custom speech hook.
  try {
   var path=Path.Combine(Path.GetDirectoryName(typeof(Menu).Assembly.Location)!,"native-voice.txt");
   File.WriteAllText(path,native.Properties!.Name);
  } catch(Exception e){Console.WriteLine("[UmaVoices] Native fallback unavailable "+e.Message);}
  foreach(var (id,title) in Voices){
   MongoId key=id;
   if(templates.Customization.TryGetValue(key,out var existing)&&existing.Name!=title)
    throw new InvalidOperationException("Voice ID already in use: "+id);
   // Keep one distinct key per voice in the UI. The client maps resource lookups to the fallback.
   templates.Customization[key]=new CustomizationItem {
    Id=key,Name=title,Parent=Parent,Type="Item",
    Properties=new CustomizationProperties{
     Name=title,ShortName=title,Description=title,Side=["Usec","Bear"],
     Prefab=new PrefabOrName(title),AvailableAsDefault=true
    }
   };
   if(!templates.Character.Contains(id))templates.Character.Add(id);
   if(!templates.CustomisationStorage.Any(x=>x.Id.Equals(key)))
    templates.CustomisationStorage.Add(new CustomisationStorage{Id=key,Source="default",Type="voice"});
  }
  foreach(var loc in locales.Global.Values)loc.AddTransformer(data=>{
   if(data!=null)foreach(var (id,title) in Voices){
    data[id+" Name"]=title;data[id+" ShortName"]=title;data[id+" Description"]=title;
   }
   return data;
  });
  Console.WriteLine("[UmaVoices] Registered "+Voices.Count+" PMC voices (USEC / BEAR)");
  return Task.CompletedTask;
 }
}
