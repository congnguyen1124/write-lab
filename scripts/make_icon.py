"""Render the app's own vector logo into a macOS iconset using AppKit."""
from pathlib import Path
import subprocess

import AppKit as A

assets = Path("build/WriteLab.iconset")
assets.mkdir(parents=True, exist_ok=True)
logo = A.NSImage.alloc().initWithContentsOfFile_(str(Path("ui/logo.svg").resolve()))
for size in (16, 32, 128, 256, 512):
    for scale in (1, 2):
        n = size * scale
        rep = A.NSBitmapImageRep.alloc().initWithBitmapDataPlanes_pixelsWide_pixelsHigh_bitsPerSample_samplesPerPixel_hasAlpha_isPlanar_colorSpaceName_bytesPerRow_bitsPerPixel_(
            None, n, n, 8, 4, True, False, A.NSDeviceRGBColorSpace, 0, 0)
        A.NSGraphicsContext.saveGraphicsState()
        A.NSGraphicsContext.setCurrentContext_(A.NSGraphicsContext.graphicsContextWithBitmapImageRep_(rep))
        logo.drawInRect_(((n*.094, n*.094), (n*.812, n*.812)))
        A.NSGraphicsContext.restoreGraphicsState()
        path = assets / f"icon_{size}x{size}{'@2x' if scale==2 else ''}.png"
        rep.representationUsingType_properties_(A.NSBitmapImageFileTypePNG, {}).writeToFile_atomically_(str(path), True)
subprocess.run(["iconutil", "--convert", "icns", str(assets)], check=True)
