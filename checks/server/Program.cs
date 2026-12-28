using UmaVoiceMenu;
using SPTarkov.Server.Core.Models.Common;
using SPTarkov.Server.Core.Models.Eft.Common.Tables;
using SPTarkov.Server.Core.Models.Spt.Tables;
using SPTarkov.Server.Core.Helpers.Profile;
var t=Activator.CreateInstance<TemplateTable>();
void Init(string n){var p=typeof(TemplateTable).GetProperty(n);p.SetValue(t,Activator.CreateInstance(p.PropertyType));}
Init("Customization");Init("CustomisationStorage");Init("Character");
var locales=new LocaleTable{Global=new(){["fr"]=new(()=>new(),false),["en"]=new(()=>new(),false)},Menu=[],Languages=[]};
MongoId original="5fc1223595572123ae7384a3";
t.Customization[original]=new(){Id=original,Name="Test",Parent=Menu.Parent,Type="Item",Properties=new(){Side=["Usec"],Name="Test",Prefab=new PrefabOrName("Test")}};
var m=new Menu(t,locales);
await m.OnLoadAsync(default);await m.OnLoadAsync(default);
var helper=new DefaultCustomisationHelper(t,null);
if(t.Customization.Count!=12||t.Character.Count!=11||t.CustomisationStorage.Count!=11||t.Customization[original].Name!="Test")throw new Exception("count");
foreach(var (id,name) in Menu.Voices){
 var item=t.Customization[id];
 if(item.Id.ToString()!=id||!helper.IsVoiceForSide(item,"Usec")||!helper.IsVoiceForSide(item,"Bear"))throw new Exception("side");
 foreach(var lang in locales.Global.Values)if(lang.Value[id+" Name"]!=name)throw new Exception("language");
}
Console.WriteLine("11 USEC, 11 BEAR, native retained, FR/EN OK");
