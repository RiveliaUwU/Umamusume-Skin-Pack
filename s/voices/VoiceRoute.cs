using System;
namespace UmaSkinAudio;
internal static class VoiceRoute {
 internal static string Native;
 static bool reported;
 public static void Speaker(ref string __2)=>Route(ref __2);
 public static void Route(ref string __0){
  if(__0==null||!Bank.byVoice.ContainsKey(__0))return;
  var fallback=Native;
  if(string.IsNullOrWhiteSpace(fallback)||Bank.byVoice.ContainsKey(fallback))return;
  var label=__0;
  __0=fallback;
  if(!reported){reported=true;Plugin.Log("Native voice route "+label+" -> "+fallback);}
 }
}
