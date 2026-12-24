// Rebuild the typing-dev frames: swift factory/cut_typing.swift <typing.gif> <out dir>
// Keys the magenta background to transparent, crops to the desk, fits it in the desk's drawn size (hit.js DESK, at 2x)
// and keeps every second frame. Writes dev-type-00.png ... Uses only Apple's ImageIO (no PIL or ffmpeg).
import ImageIO
import Foundation
import CoreGraphics
import UniformTypeIdentifiers

let W = 292, H = 278 // DESK [146, 139] at 2x
let args = CommandLine.arguments
guard args.count == 3, let src = CGImageSourceCreateWithURL(URL(fileURLWithPath: args[1]) as CFURL, nil) else {
  print("usage: cut_typing.swift <gif> <outdir>"); exit(1)
}
try FileManager.default.createDirectory(atPath: args[2], withIntermediateDirectories: true)

func rgba(_ im: CGImage) -> [UInt8] {
  var px = [UInt8](repeating: 0, count: im.width * im.height * 4)
  let cx = CGContext(data: &px, width: im.width, height: im.height, bitsPerComponent: 8, bytesPerRow: im.width * 4,
    space: CGColorSpaceCreateDeviceRGB(), bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
  cx.draw(im, in: CGRect(x: 0, y: 0, width: im.width, height: im.height))
  return px
}
// how magenta a pixel is: 0 none, 1 fully
func key(_ r: Int, _ g: Int, _ b: Int) -> Double { Double(min(255, max(0, min(r, b) - g - 40))) / 100.0 }

let picks = stride(from: 0, to: CGImageSourceGetCount(src), by: 2).map { $0 }
let frames = picks.map { CGImageSourceCreateImageAtIndex(src, $0, nil)! }
let w = frames[0].width, h = frames[0].height
var x0 = w, y0 = h, x1 = 0, y1 = 0
for f in frames {
  let px = rgba(f)
  for y in 0..<h { for x in 0..<w {
    let i = (y * w + x) * 4
    if key(Int(px[i]), Int(px[i + 1]), Int(px[i + 2])) < 0.5 { x0 = min(x0, x); x1 = max(x1, x); y0 = min(y0, y); y1 = max(y1, y) }
  } }
}
let cw = x1 - x0 + 1, ch = y1 - y0 + 1
let scale = min(Double(W) / Double(cw), Double(H) / Double(ch))
let dw = Int(Double(cw) * scale), dh = Int(Double(ch) * scale)
for (n, f) in frames.enumerated() {
  var px = rgba(f)
  for i in stride(from: 0, to: px.count, by: 4) {
    let k = key(Int(px[i]), Int(px[i + 1]), Int(px[i + 2]))
    if k >= 1 { px[i] = 0; px[i + 1] = 0; px[i + 2] = 0; px[i + 3] = 0 }
    else if k > 0 { // edge: drop the pink out of the colour and fade it
      let a = 1 - k, g = Int(px[i + 1])
      px[i] = UInt8(min(Int(px[i]), g + 20)); px[i + 2] = UInt8(min(Int(px[i + 2]), g + 20))
      for c in 0..<3 { px[i + c] = UInt8(Double(px[i + c]) * a) }; px[i + 3] = UInt8(255 * a)
    }
  }
  let keyed = CGContext(data: &px, width: w, height: h, bitsPerComponent: 8, bytesPerRow: w * 4,
    space: CGColorSpaceCreateDeviceRGB(), bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!.makeImage()!
  let out = CGContext(data: nil, width: W, height: H, bitsPerComponent: 8, bytesPerRow: 0,
    space: CGColorSpaceCreateDeviceRGB(), bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
  out.interpolationQuality = .high
  let part = keyed.cropping(to: CGRect(x: x0, y: y0, width: cw, height: ch))!
  out.draw(part, in: CGRect(x: (W - dw) / 2, y: 0, width: dw, height: dh)) // seated on the bottom edge
  let name = String(format: "%@/dev-type-%02d.png", args[2], n)
  let d = CGImageDestinationCreateWithURL(URL(fileURLWithPath: name) as CFURL, UTType.png.identifier as CFString, 1, nil)!
  CGImageDestinationAddImage(d, out.makeImage()!, nil); CGImageDestinationFinalize(d)
}
print("wrote \(frames.count) frames, crop \(cw)x\(ch)")
