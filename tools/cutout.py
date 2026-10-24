"""Вырезает главный объект с фото (встроенное выделение объекта macOS, Vision) → PNG с прозрачностью,
обрезанный по объекту. Для предметов (поезд, машина), которые въезжают в кадр действием prop.

Запуск: .venv/bin/python tools/cutout.py <фото> <выход.png>
"""
import sys
import Quartz, Vision
from Foundation import NSURL

src, dst = sys.argv[1], sys.argv[2]
isrc = Quartz.CGImageSourceCreateWithURL(NSURL.fileURLWithPath_(src), None)
if isrc is None:
    sys.exit(f"не открылось: {src}")
cg = Quartz.CGImageSourceCreateImageAtIndex(isrc, 0, None)
handler = Vision.VNImageRequestHandler.alloc().initWithCGImage_options_(cg, None)
req = Vision.VNGenerateForegroundInstanceMaskRequest.alloc().init()
ok, err = handler.performRequests_error_([req], None)
if not ok or not req.results():
    sys.exit(f"объект не найден: {err}")
obs = req.results()[0]
buf, err = obs.generateMaskedImageOfInstances_fromRequestHandler_croppedToInstancesExtent_error_(
    obs.allInstances(), handler, True, None)
if buf is None:
    sys.exit(f"не вырезалось: {err}")
ci = Quartz.CIImage.imageWithCVPixelBuffer_(buf)
ctx = Quartz.CIContext.context()
cs = Quartz.CGColorSpaceCreateWithName(Quartz.kCGColorSpaceSRGB)
ok, err = ctx.writePNGRepresentationOfImage_toURL_format_colorSpace_options_error_(
    ci, NSURL.fileURLWithPath_(dst), Quartz.kCIFormatRGBA8, cs, {}, None)
print("готово" if ok else f"ошибка записи: {err}", dst)
