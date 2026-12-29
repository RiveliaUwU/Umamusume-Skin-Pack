using System;
namespace UmaSkinAudio;
internal static class Selection {
 internal static Bank Resolve(string a,string b){
  foreach(string key in new[]{a,b}){
   if(string.IsNullOrWhiteSpace(key))continue;
   string k=key.Trim();
   if(k.EndsWith(" Name",StringComparison.OrdinalIgnoreCase))k=k.Substring(0,k.Length-5);
   if(Bank.byVoice.TryGetValue(k,out var voice))return voice;
  }
  return null;
 }
}
