using Path=System.IO.Path;
using System.Text.Json;
using SPTarkov.DI.Annotations;
using SPTarkov.Server.Core.DI;
using SPTarkov.Server.Core.Models.Common;
using SPTarkov.Server.Core.Models.Eft.Common.Tables;
using SPTarkov.Server.Core.Models.Spt.Tables;
using Vector3 = SPTarkov.Server.Core.Models.Eft.Common.Vector3;

namespace ModUmamusumeSkin;

[Injectable(InjectionType=InjectionType.Singleton,TypePriority=OnLoadOrder.TraderRegistration+15)]
public class ServerMain(TemplateTable templates,TradersTable traders,LocaleTable locales):IOnLoad {
 public const string Ragman="5ac3b934156ae10c4430e83c";
 static string Field(JsonElement row,string key)=>row.GetProperty(key).GetString()??throw new InvalidDataException(key);
 static CustomizationItem Part(string id,string part,string path,string parent,string prototype){
  return new(){
   Id=id, Name=id+"_name",Parent=parent,Prototype=prototype,Type="Item",
   Properties=new(){
    BodyPart=part, Name=id+"_name", ShortName=id+"_shortName",Description=id+"_desc",
    Side=part=="Feet"?["Usec","Bear","Savage"]:["Usec","Bear"],
    IntegratedArmorVest=false, AvailableAsDefault=part=="Head",
    Prefab=new PrefabOrName(new Prefab{Path=path,Rcid=""}),
    WatchPrefab=new Prefab{Path="",Rcid=""},WatchPosition=new Vector3(0,0,0),WatchRotation=new Vector3(0,0,0)
   }
  };
 }
 public Task OnLoadAsync(CancellationToken ct){
  var folder=Path.Combine(Path.GetDirectoryName(typeof(ServerMain).Assembly.Location)!,"db");
  using var heads=JsonDocument.Parse(File.ReadAllBytes(Path.Combine(folder,"CustomHeads","Heads.json")));
  using var clothes=JsonDocument.Parse(File.ReadAllBytes(Path.Combine(folder,"CustomClothing","Clothes.json")));
  var rag=traders[Ragman];
  var items=new Dictionary<MongoId,CustomizationItem>();
  var offers=new Dictionary<MongoId,Suit>();
  var translations=locales.Global.Keys.ToDictionary(lang=>lang,_=>new Dictionary<string,string>());
  void Add(CustomizationItem item,JsonElement row){
   items.Add(item.Id,item);
   var text=row.GetProperty("locales");
   foreach(var (lang,dict) in translations){
    var l=text.TryGetProperty(lang,out var found)?found:text.GetProperty("en");
    bool head=l.ValueKind==JsonValueKind.String;
    string name=head?l.GetString()!:Field(l,"name");
    dict[item.Id+" Name"]=dict[item.Id+" ShortName"]=name;
    dict[item.Id+" Description"]=head?name:Field(l,"description");
   }
  }
  foreach(var entry in heads.RootElement.EnumerateObject()){
   var row=entry.Value;
   var head=Part(entry.Name,"Head",Field(row,"path"),"5cc085e214c02e000c6bea67","5cc2e4d014c02e000d0115f8");
   head.Properties!.Side=row.GetProperty("side").Deserialize<List<string>>()!;
   head.Properties.AvailableAsDefault=row.GetProperty("addHeadToPlayer").GetBoolean();
   head.Properties.ProfileVersions=[];head.Properties.Game=[];
   Add(head,row);
  }
  foreach(var row in clothes.RootElement.EnumerateArray()){
   string Get(string key)=>Field(row,key);
   if(Get("traderId")!="RAGMAN")throw new InvalidDataException(Get("traderId"));
   bool top=Get("type") switch{"top"=>true,"bottom"=>false,_=>throw new InvalidDataException("type")};
   var props=new CustomizationProperties{Side=["Usec","Bear","Savage"],Game=["eft","arena"],AvailableAsDefault=false,
     Name=Get("suiteId")+"_name",ShortName=Get("suiteId")+"_shortName",Description=Get("suiteId")+"_desc"};
   if(top){
    Add(Part(Get("topId"),"Body",Get("topBundlePath"),"5cc0868e14c02e000c6bea68","5cde95d97d6c8b647a3769b0"),row);
    Add(Part(Get("handsId"),"Hands",Get("handsBundlePath"),"5cc086a314c02e000c6bea69","5cde95fa7d6c8b04737c2d13"),row);
    props.Body=Get("topId");props.Hands=Get("handsId");
   }else{
    Add(Part(Get("bottomId"),"Feet",Get("bottomBundlePath"),"5cc0869814c02e000a4cad94","5cdea3c47d6c8b0475341734"),row);
    props.Feet=Get("bottomId");
   }
   Add(new CustomizationItem{Id=Get("suiteId"),Name=props.Name,Type="Item",Properties=props,
    Parent=top?"5cd944ca1388ce03a44dc2a4":"5cd944d01388ce000a659df9",
    Prototype=top?"5cde9ec17d6c8b04723cf479":"5cd946231388ce000d572fe3"},row);
   var suit=new Suit{Id=Get("outfitId"),SuiteId=Get("suiteId"),Tid=Ragman,IsActive=true,
    IsHiddenInPVE=false,InternalObtain=true,ExternalObtain=false,
    Requirements=new SuitRequirements{RequiredTid=Ragman,LoyaltyLevel=row.GetProperty("loyaltyLevel").GetInt32(),
     Standing=row.GetProperty("standing").GetDouble(),ProfileLevel=row.GetProperty("profileLevel").GetDouble(),
     QuestRequirements=row.GetProperty("questRequirements").Deserialize<List<string>>(),
     AchievementRequirements=row.GetProperty("achievementRequirements").Deserialize<List<string>>(),
     ItemRequirements=[new ItemRequirement{Id=Get("outfitId"),Type="ItemRequirement",OnlyFunctional=true,
      Count=row.GetProperty("price").GetDouble(),Tpl=Get("currencyId")}]}};
   offers.Add(suit.Id,suit);
  }
  ct.ThrowIfCancellationRequested();
  foreach(var (key,item) in items)
   if(templates.Customization.TryGetValue(key,out var old)&&(old.Name!=item.Name||old.Parent!=item.Parent))
    throw new InvalidDataException("UMA customization ID conflict "+key);
  foreach(var x in rag.Suits??[])
   if(offers.TryGetValue(x.Id,out var offer)&&offer.SuiteId!=x.SuiteId)throw new InvalidDataException("UMA outfit ID conflict "+x.Id);
  foreach(var (key,item) in items){
   templates.Customization[key]=item;
   if(item.Properties!.BodyPart!="Head"||!item.Properties.AvailableAsDefault)continue;
   if(!templates.Character.Contains(key.ToString()))templates.Character.Add(key.ToString());
   if(!templates.CustomisationStorage.Any(x=>x.Id.Equals(key)))templates.CustomisationStorage.Add(new(){Id=key,Source="default",Type="head"});
  }
  rag.Suits??=[];
  foreach(var suit in offers.Values)if(!rag.Suits.Any(x=>x.Id==suit.Id))rag.Suits.Add(suit);
  foreach(var (lang,dict) in translations)
   locales.Global[lang].AddTransformer(data=>{if(data!=null)foreach(var pair in dict)data[pair.Key]=pair.Value;return data;});
  Console.WriteLine($"[ModUmamusumeSkin] 1.5.0 standalone: {items.Count} customizations, {offers.Count} Ragman offers");
  return Task.CompletedTask;
 }
}
