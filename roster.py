# Display name, shoulder ratio, arm ratio, head adjustment, waist lift, sleeve correction
skins={
'oguricap':('Oguri Cap',.93,.835,1,.039,1),
'goldship':('Gold Ship',.955,.853,.76,.021,.59),
'staygold':('Stay Gold',.935,.831,.86,.023,.62),
'tamamocross':('Tamamo Cross',.917,.826,.95,.037,.81),
'inarione':('Inari One',.928,.834,.84,.035,.38),
'agnestachyon':('Agnes Tachyon',.94,.848,.92,.036,.60),
'symbolirudolf':('Symboli Rudolf',.95,.852,.88,.037,.79),
'hishiamazon':('Hishi Amazon',.966,.858,.79,.034,.76),
'daiwascarlet':('Daiwa Scarlet',.939,.842,.88,.036,.80),
'naritabrian':('Narita Brian',.95,.85,.85,.034,.79),
'tmoperao':('T.M. Opera O',.942,.846,.91,.035,.73),
'tokaiteio':('Tokai Teio',.924,.829,.98,.038,.83)}
if __name__=='__main__':
 with open('BepInEx/plugins/UmaDualRig/profiles.txt','w') as f:
  for k,(_,s,a,*_) in skins.items():print(k,1,s,a,file=f)
