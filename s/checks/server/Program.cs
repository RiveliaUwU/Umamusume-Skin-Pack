using UmaVoiceMenu;
using SPTarkov.Server.Core.Models.Common;
using SPTarkov.Server.Core.Models.Eft.Common.Tables;
using SPTarkov.Server.Core.Models.Spt.Tables;
using SPTarkov.Server.Core.Helpers.Profile;
Console.WriteLine("Loaded SPT server assembly "+typeof(TemplateTable).Assembly.GetName().Version);
if(!new Metadata().SptVersion.IsSatisfied(new SemanticVersioning.Version(typeof(TemplateTable).Assembly.GetName().Version.ToString(3))))throw new Exception("SPT range");
var t=Activator.CreateInstance<TemplateTable>();
void Init(string n){var p=typeof(TemplateTable).GetProperty(n);p.SetValue(t,Activator.CreateInstance(p.PropertyType));}
Init("Customization");Init("CustomisationStorage");Init("Character");
var locales=new LocaleTable{Global=new(){["fr"]=new(()=>new(),false),["en"]=new(()=>new(),false)},Menu=[],Languages=[]};
MongoId original="5fc1223595572123ae7384a3";
t.Customization[original]=new(){Id=original,Name="Test",Parent=Menu.Parent,Type="Item",Properties=new(){Side=["Usec"],Name="Test",Prefab=new PrefabOrName("Test")}};
var m=new Menu(t,locales);
await m.OnLoadAsync(default);await m.OnLoadAsync(default);
var helper=new DefaultCustomisationHelper(t,null);
int count=int.Parse(args[0]);if(t.Customization.Count!=count+1||t.Character.Count!=count||t.CustomisationStorage.Count!=count||t.Customization[original].Name!="Test")throw new Exception("count");
foreach(var (id,name) in Menu.Voices){
 var item=t.Customization[id];
 if(!System.Text.Json.JsonSerializer.Serialize(item.Properties.Prefab).Contains(name))throw new Exception("Prefab "+name);
 if(item.Id.ToString()!=id||!helper.IsVoiceForSide(item,"Usec")||!helper.IsVoiceForSide(item,"Bear"))throw new Exception("side");
 foreach(var lang in locales.Global.Values)if(lang.Value[id+" Name"]!=name)throw new Exception("language");
}
Console.WriteLine(count+" USEC and BEAR, native retained, FR/EN OK");
var trader=Activator.CreateInstance<Trader>();trader.Suits=[];
var traders=new TradersTable{[ModUmamusumeSkin.ServerMain.Ragman]=trader};
var skin=new ModUmamusumeSkin.ServerMain(t,traders,locales);
await skin.OnLoadAsync(default);await skin.OnLoadAsync(default);
if(t.Customization.Count!=84||trader.Suits.Count!=24||t.Character.Count!=23||t.CustomisationStorage.Count!=23)throw new Exception("counts");
var paths=new HashSet<string>();
foreach(var x in t.Customization.Values.Where(x=>x.Properties?.BodyPart!=null)){
 var props=x.Properties;
 if(props.BodyPart=="Head"&&(!helper.IsHeadForSide(x,"Usec")||!helper.IsHeadForSide(x,"Bear")))throw new Exception("head");
 if(props.Prefab?.Value is not Prefab p||!paths.Add(p.Path))throw new Exception("bundle");
 Console.WriteLine("BUNDLE "+p.Path);
}
if(paths.Count!=48)throw new Exception("paths");
foreach(var suit in trader.Suits){
 var p=t.Customization[suit.SuiteId].Properties;
 if(suit.Requirements.ItemRequirements.Single().Count!=150||suit.Tid!=ModUmamusumeSkin.ServerMain.Ragman)throw new Exception("price");
 if(p.Feet is MongoId feet){if(t.Customization[feet].Properties.BodyPart!="Feet")throw new Exception("feet");}
 else if(t.Customization[p.Body.Value].Properties.BodyPart!="Body"||t.Customization[p.Hands.Value].Properties.BodyPart!="Hands")throw new Exception("top");
 foreach(var l in locales.Global.Values)if(string.IsNullOrEmpty(l.Value[suit.SuiteId+" Name"]))throw new Exception("language");
}
if(typeof(Menu).Assembly.GetReferencedAssemblies().Any(a=>a.Name.Contains("WTT")))throw new Exception("dependency");
Console.WriteLine("PASS 12 heads, 48 parts, 24 offers, 11 voices, repeat load");
