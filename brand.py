"""Build-time vector mark. Requires Pillow only for packaging."""
from PIL import Image, ImageDraw

img = Image.new('RGBA', (512, 512))
pen = ImageDraw.Draw(img)
pen.rounded_rectangle((0, 0, 511, 511), radius=118, fill='#141d2b')
pen.line([(55,302),(139,302),(206,116),(287,393),(351,212),(455,212)],
         width=38, fill='#53ebbf', joint='curve')
img.save('logo.png')
img.save('KareIz.ico', sizes=[(n,n) for n in (16,24,32,48,64,128,256)])
