// Draws the FA-017 timelapse frames and writes an mp4. Used by demo_video.py; no packages needed (macOS AVFoundation).
import Foundation
import AVFoundation
import CoreGraphics
import CoreText
import ImageIO

let args = CommandLine.arguments
let spec = try! JSONSerialization.jsonObject(with: Data(contentsOf: URL(fileURLWithPath: args[1]))) as! [String: Any]
let outURL = URL(fileURLWithPath: args[2])
try? FileManager.default.removeItem(at: outURL)
let fps = spec["fps"] as! Int
let floors = spec["floors"] as! [String]
let events = spec["events"] as! [[String: Any]]
let marks = (spec["marks"] as! [Double])
let times = spec["times"] as! [Double]
let W = 1280, H = 720

func text(_ c: CGContext, _ s: String, _ x: CGFloat, _ y: CGFloat, _ size: CGFloat, _ color: CGColor, bold: Bool = false) {
    let font = CTFontCreateWithName((bold ? "Menlo-Bold" : "Menlo") as CFString, size, nil)
    let a = NSAttributedString(string: s, attributes: [NSAttributedString.Key(kCTFontAttributeName as String): font, NSAttributedString.Key(kCTForegroundColorAttributeName as String): color])
    let line = CTLineCreateWithAttributedString(a)
    c.textPosition = CGPoint(x: x, y: y)
    CTLineDraw(line, c)
}
func rgb(_ r: CGFloat, _ g: CGFloat, _ b: CGFloat, _ a: CGFloat = 1) -> CGColor { CGColor(red: r/255, green: g/255, blue: b/255, alpha: a) }
let kindColor: [String: CGColor] = ["done": rgb(80, 200, 120), "idle": rgb(120, 140, 170), "needs-you": rgb(240, 190, 70),
                                    "blocked": rgb(235, 90, 90), "fix": rgb(200, 140, 240), "hourly": rgb(90, 160, 230)]
let ev = events.map { (at: $0["at"] as! Double, floor: $0["floor"] as! String, kind: $0["kind"] as! String,
                       role: $0["role"] as! String, text: $0["text"] as! String, health: $0["health"] as! Bool) }

func frame(_ t: Double, _ n: Int) -> CGImage {
    let c = CGContext(data: nil, width: W, height: H, bitsPerComponent: 8, bytesPerRow: 0,
                      space: CGColorSpaceCreateDeviceRGB(), bitmapInfo: CGImageAlphaInfo.premultipliedFirst.rawValue)!
    c.setFillColor(rgb(18, 22, 30)); c.fill(CGRect(x: 0, y: 0, width: W, height: H))
    let near = marks.map { abs(t - $0) }.min() ?? 1e9
    let slow = near < 25 * 60
    // clock
    let d = Date(timeIntervalSince1970: t)
    let f = DateFormatter(); f.dateFormat = "EEE d MMM  HH:mm"
    text(c, f.string(from: d), 40, CGFloat(H) - 60, 34, rgb(235, 238, 245), bold: true)
    text(c, slow ? "slow motion" : "timelapse", CGFloat(W) - 230, CGFloat(H) - 56, 20, slow ? rgb(240, 190, 70) : rgb(120, 140, 170))
    // floors: one room each, lit by the last report on it
    let cols = min(floors.count, 3), rows = (floors.count + cols - 1) / cols
    let rw = (W - 80) / cols - 16, rh = min(150, (360 - 16 * (rows - 1)) / max(rows, 1))
    for (i, fl) in floors.enumerated() {
        let x = 40 + (i % cols) * (rw + 16), y = CGFloat(H) - 130 - CGFloat(i / cols + 1) * CGFloat(rh + 16)
        let last = ev.last { $0.floor == fl && $0.at <= t }
        let age = last.map { t - $0.at } ?? 1e9
        let glow = max(0, 1 - age / (3 * 3600))
        let col = last.flatMap { kindColor[$0.kind] } ?? rgb(60, 66, 80)
        c.setFillColor(rgb(30, 36, 48)); c.fill(CGRect(x: x, y: Int(y), width: rw, height: rh))
        c.setFillColor(col.copy(alpha: CGFloat(0.12 + 0.5 * glow))!); c.fill(CGRect(x: x, y: Int(y), width: rw, height: rh))
        c.setStrokeColor(col); c.setLineWidth(2); c.stroke(CGRect(x: x, y: Int(y), width: rw, height: rh))
        text(c, "floor \(i + 1)", CGFloat(x + 12), y + CGFloat(rh) - 26, 18, rgb(235, 238, 245), bold: true)
        let reports = ev.filter { $0.floor == fl && $0.at <= t }.count
        text(c, "\(reports) reports", CGFloat(x + 12), y + CGFloat(rh) - 50, 14, rgb(150, 160, 180))
        if let l = last { text(c, "\(l.role): \(l.kind)", CGFloat(x + 12), y + 14, 14, col) }
        // desks: one dot per recent report (last 12 hours)
        let recent = ev.filter { $0.floor == fl && $0.at <= t && t - $0.at < 12 * 3600 }.suffix(12)
        for (j, r) in recent.enumerated() {
            c.setFillColor((kindColor[r.kind] ?? rgb(120, 140, 170)).copy(alpha: CGFloat(1 - (t - r.at) / (12 * 3600)))!)
            c.fillEllipse(in: CGRect(x: CGFloat(x + 12 + (j % 12) * 18), y: y + CGFloat(rh) - 84 - CGFloat(j / 12) * 18, width: 12, height: 12))
        }
    }
    // log: the latest reports
    let log = ev.filter { $0.at <= t }.suffix(6)
    for (j, l) in log.reversed().enumerated() {
        let s = "\(l.role) \(l.kind): \(l.text)"
        text(c, String(s.prefix(110)), 40, 150 - CGFloat(j) * 20, 13, (kindColor[l.kind] ?? rgb(150, 160, 180)).copy(alpha: CGFloat(1 - Double(j) * 0.14))!)
    }
    // health banner
    if slow, let h = ev.filter({ $0.health && marks.contains($0.at) }).min(by: { abs($0.at - t) < abs($1.at - t) }) {
        c.setFillColor(rgb(240, 190, 70, 0.95)); c.fill(CGRect(x: 0, y: 0, width: W, height: 40))
        text(c, "HEALTH CHECK  " + String(h.text.prefix(100)), 40, 13, 16, rgb(20, 20, 20), bold: true)
    }
    return c.makeImage()!
}

let writer = try! AVAssetWriter(outputURL: outURL, fileType: .mp4)
let input = AVAssetWriterInput(mediaType: .video, outputSettings: [AVVideoCodecKey: AVVideoCodecType.h264, AVVideoWidthKey: W, AVVideoHeightKey: H])
let adaptor = AVAssetWriterInputPixelBufferAdaptor(assetWriterInput: input, sourcePixelBufferAttributes: [kCVPixelBufferPixelFormatTypeKey as String: kCVPixelFormatType_32ARGB])
writer.add(input); writer.startWriting(); writer.startSession(atSourceTime: .zero)

func buffer(_ img: CGImage) -> CVPixelBuffer {
    var pb: CVPixelBuffer?
    CVPixelBufferCreate(nil, W, H, kCVPixelFormatType_32ARGB, nil, &pb)
    CVPixelBufferLockBaseAddress(pb!, [])
    let c = CGContext(data: CVPixelBufferGetBaseAddress(pb!), width: W, height: H, bitsPerComponent: 8,
                      bytesPerRow: CVPixelBufferGetBytesPerRow(pb!), space: CGColorSpaceCreateDeviceRGB(),
                      bitmapInfo: CGImageAlphaInfo.premultipliedFirst.rawValue)!
    c.draw(img, in: CGRect(x: 0, y: 0, width: W, height: H))
    CVPixelBufferUnlockBaseAddress(pb!, [])
    return pb!
}
var n = 0
func push(_ img: CGImage, count: Int = 1) {
    for _ in 0..<count {
        while !input.isReadyForMoreMediaData { Thread.sleep(forTimeInterval: 0.005) }
        adaptor.append(buffer(img), withPresentationTime: CMTime(value: Int64(n), timescale: Int32(fps)))
        n += 1
    }
}
if let title = spec["title"] as? String, let src = CGImageSourceCreateWithURL(URL(fileURLWithPath: title) as CFURL, nil),
   let img = CGImageSourceCreateImageAtIndex(src, 0, nil) { push(img, count: fps * 2) }
for t in times { push(frame(t, n)) }
push(frame(times.last!, n), count: fps)
input.markAsFinished()
let sem = DispatchSemaphore(value: 0)
writer.finishWriting { sem.signal() }
sem.wait()
if writer.status != .completed { FileHandle.standardError.write(Data("write failed: \(String(describing: writer.error))\n".utf8)); exit(1) }
