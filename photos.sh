set -e
mkdir -p photos/Comparatifs photos/Portraits
font=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf
bg='#1b2b40'
args=()
while read -r id label; do
 file=${label// /-}
 convert renders/${id}restnew.png -gravity center -crop 760x1200+0+0 +repage -background "$bg" -alpha remove -alpha off -quality 95 "photos/Portraits/$file.jpg"
 args+=(-label "$label" "photos/Portraits/$file.jpg")
 montage -background "$bg" -font "$font" -pointsize 27 -fill '#e8f4fa' -label "$label   /   1.4.0" "renders/${id}Told.png" -label "$label   /   1.4.1" "renders/${id}Tnew.png" -label '' "renders/${id}restold.png" -label '' "renders/${id}restnew.png" -tile 2x2 -geometry 800x900+4+10 -quality 95 "photos/Comparatifs/$file.jpg"
done < <(python -c 'from roster import skins
for k,v in skins.items(): print(k,v[0])')
montage -background "$bg" -font "$font" -pointsize 26 -fill '#dbf2ff' "${args[@]}" -tile 4x3 -geometry 395x624+6+18 -quality 97 photos/UMA-1.4.1-Galerie.jpg
convert photos/UMA-1.4.1-Galerie.jpg -thumbnail 645x photos/mini.jpg
