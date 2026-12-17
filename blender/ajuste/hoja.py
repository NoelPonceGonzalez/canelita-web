# Junta las fotos de una fase en hojas de revisión: una fila por accesorio, frente y lado de cada mascota.
import sys, os, json
from PIL import Image, ImageDraw
d, fase, out = sys.argv[1], sys.argv[2], sys.argv[3]
pets = sys.argv[4].split(',')
items = sys.argv[5].split(',')
T = int(sys.argv[6]) if len(sys.argv) > 6 else 150
W = Image.new('RGB', (len(pets) * 2 * T + 110, len(items) * T), 'white'); dr = ImageDraw.Draw(W)
for r, key in enumerate(items):
    dr.text((4, r * T + T // 2), key.split('_', 1)[1], fill='black')
    for c, p in enumerate(pets):
        for v, vista in enumerate('fl'):
            f = os.path.join(d, 'fotos', fase, '%s_%s_%s.png' % (p, key, vista))
            if os.path.exists(f):
                W.paste(Image.open(f).convert('RGB').resize((T, T)), (110 + (c * 2 + v) * T, r * T))
W.save(out)
