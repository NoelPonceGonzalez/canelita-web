# Hoja para comparar variantes: una fila por fase; columnas = accesorios × (frente, lado) de una mascota.
import sys, os
from PIL import Image, ImageDraw
d, out, pet, fases, items = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4].split(','), sys.argv[5].split(',')
T = int(sys.argv[6]) if len(sys.argv) > 6 else 150
W = Image.new('RGB', (len(items) * 2 * T + 110, len(fases) * T), 'white'); dr = ImageDraw.Draw(W)
for r, fa in enumerate(fases):
    dr.text((4, r * T + T // 2), fa, fill='black')
    for c, key in enumerate(items):
        for v, vista in enumerate('fl'):
            f = os.path.join(d, 'fotos', fa, '%s_%s_%s.png' % (pet, key, vista))
            if os.path.exists(f):
                W.paste(Image.open(f).convert('RGB').resize((T, T)), (110 + (c * 2 + v) * T, r * T))
W.save(out)
