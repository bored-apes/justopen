// The parts of justopen that need macOS itself: the camera, pictures and the global shortcut.
// Built on this Mac the first time it is needed. Nothing here saves or sends a picture by itself.
import AVFoundation
import AppKit
import Carbon.HIToolbox

func fail(_ text: String, _ code: Int32 = 1) -> Never {
    FileHandle.standardError.write(Data("o: \(text)\n".utf8))
    exit(code)
}

// ---------- drawing ----------
struct Picture { var w: Int, h: Int, bgra: [UInt8] }
enum Style: String, CaseIterable { case color, blue, green, pink, ascii, blocks }
/// Dark to light. "words" repeats your own text, so its colours carry the picture.
let sets: [(name: String, chars: [Character])] = [
    ("mixed", Array(" .'`^\",:;Il!i><~+_-?][}{1)(|\\/tfjrxnuvczXYUJCLQ0OZmwqpdbkhao*#MW&8%B@$")), ("0 and 1", Array(" 10")),
    ("numbers", Array(" 1732546908"))]
let inks: [Style: [(Double, Double, Double)]] = [
    .blue: [(0, 0, 135), (95, 95, 175), (95, 135, 215), (135, 175, 255), (175, 215, 255), (215, 225, 255)],
    .green: [(0, 70, 20), (0, 118, 32), (0, 165, 72), (95, 215, 125), (135, 255, 145), (205, 255, 205)],
    .pink: [(88, 0, 88), (140, 55, 125), (180, 88, 170), (222, 125, 205), (255, 150, 218), (255, 212, 250)]]
let trueColor = ["truecolor", "24bit"].contains(ProcessInfo.processInfo.environment["COLORTERM"] ?? "")

func window() -> (cols: Int, rows: Int) {
    var s = winsize()
    if ioctl(1, UInt(TIOCGWINSZ), &s) == 0, s.ws_col > 0, s.ws_row > 0 { return (Int(s.ws_col), Int(s.ws_row)) }
    return (80, 24)
}

func paint(_ c: (Int, Int, Int), _ layer: Int) -> String {   // layer: 38 text, 48 background
    if trueColor { return "\u{1b}[\(layer);2;\(c.0);\(c.1);\(c.2)m" }
    return "\u{1b}[\(layer);5;\(16 + 36 * (c.0 * 5 / 255) + 6 * (c.1 * 5 / 255) + c.2 * 5 / 255)m"
}

typealias RGB = (Double, Double, Double)

/// Averages the picture down to cols x rows. fill: cover the whole area and cut the edges off. flip: like a mirror.
func shrink(_ p: Picture, _ cols: Int, _ rows: Int, cell: Double, fill: Bool, flip: Bool) -> [RGB] {
    var cw = Double(p.w), ch = Double(p.h)
    if fill {
        let want = Double(cols) / (Double(rows) * cell)
        if cw / ch > want { cw = ch * want } else { ch = cw / want }
    }
    let x0 = (Double(p.w) - cw) / 2, y0 = (Double(p.h) - ch) / 2
    var out = [RGB](repeating: (0, 0, 0), count: cols * rows)
    p.bgra.withUnsafeBufferPointer { px in
        for r in 0..<rows {
            let ya = Int(y0 + Double(r) * ch / Double(rows))
            let yb = min(p.h, max(ya + 1, Int(y0 + Double(r + 1) * ch / Double(rows))))
            for c in 0..<cols {
                let xa = Int(x0 + Double(c) * cw / Double(cols))
                let xb = min(p.w, max(xa + 1, Int(x0 + Double(c + 1) * cw / Double(cols))))
                var s = (0, 0, 0), n = 0
                for y in stride(from: ya, to: yb, by: max(1, (yb - ya) / 10)) {
                    for x in stride(from: xa, to: xb, by: max(1, (xb - xa) / 10)) {
                        let i = (y * p.w + x) * 4
                        s = (s.0 + Int(px[i + 2]), s.1 + Int(px[i + 1]), s.2 + Int(px[i])); n += 1
                    }
                }
                if n > 0 { out[r * cols + (flip ? cols - 1 - c : c)] = (Double(s.0) / Double(n), Double(s.1) / Double(n), Double(s.2) / Double(n)) }
            }
        }
    }
    return out
}

func light(_ c: RGB) -> Double { c.0 * 0.21 + c.1 * 0.72 + c.2 * 0.07 }

/// From the picture to brightness: contrast lifted locally, plus help for dim rooms.
final class Tone {
    private var last: [RGB] = [], lo = 0.0, hi = 255.0, maps: [Double] = [], fresh = true
    private let tiles = 8   // local contrast works on an 8 x 8 board

    /// 0.3 in a dark room to 1 in good light: the less light, the less o sharpens, or it would sharpen the grain.
    var clear: Double { min(1, max(0.3, (hi - lo) / 110)) }

    /// Steadies the grain a camera adds in the dark. Real movement still shows at once.
    func steady(_ px: [RGB]) -> [RGB] {
        if last.count != px.count { last = px; fresh = true; return px }
        let grain = 0.12 * max(20, hi - lo)
        for i in px.indices {
            let a = last[i], b = px[i], moved = abs(light(a) - light(b)) / grain
            let k = min(1, 0.1 + 0.2 * clear + moved * moved * 0.7)
            last[i] = (a.0 + (b.0 - a.0) * k, a.1 + (b.1 - a.1) * k, a.2 + (b.2 - a.2) * k)
        }
        return last
    }

    /// 0...255 for every sample, with the contrast lifted in each part of the picture by itself.
    func levels(_ px: [RGB], _ w: Int, _ h: Int) -> [Double] {
        let lum = px.map(light), s = lum.sorted(), n = s.count
        let low = s[n / 100], high = max(low + 10, s[n - 1 - n / 100]), k = fresh ? 1 : 0.15
        lo += (low - lo) * k; hi += (high - hi) * k   // follow the light slowly, so nothing flickers
        let gray = lum.map { min(255, max(0, ($0 - lo) * 255 / max(10, hi - lo))) }
        if w < tiles * 2 || h < tiles * 2 { fresh = true; return gray }

        // contrast-limited adaptive histogram equalisation
        if fresh || maps.isEmpty { maps = [Double](repeating: 0, count: tiles * tiles * 256) }
        let mix = fresh ? 1 : 0.3
        for ty in 0..<tiles { for tx in 0..<tiles {
            var hist = [Double](repeating: 0, count: 256)
            let xs = tx * w / tiles..<(tx + 1) * w / tiles, ys = ty * h / tiles..<(ty + 1) * h / tiles
            for y in ys { for x in xs { hist[Int(gray[y * w + x])] += 1 } }
            let area = Double(xs.count * ys.count), clip = max(2.5 * area / 256, 1)
            let share = hist.reduce(0) { $0 + max(0, $1 - clip) } / 256, at = (ty * tiles + tx) * 256
            var sum = 0.0
            for i in 0..<256 {
                sum += min(hist[i], clip) + share
                maps[at + i] += (min(sum * 255 / area, 255) - maps[at + i]) * mix
            }
        } }
        fresh = false
        func between(_ i: Int, _ size: Int) -> (Int, Int, Double) {
            let p = min(max((Double(i) + 0.5) / Double(size) * Double(tiles) - 0.5, 0), Double(tiles - 1)), a = Int(p)
            return (a, min(a + 1, tiles - 1), p - Double(a))
        }
        let xs = (0..<w).map { between($0, w) }
        var out = gray
        for y in 0..<h {
            let (t, b, v) = between(y, h)
            for x in 0..<w {
                let g = Int(gray[y * w + x]), (l, r, u) = xs[x]
                let up = maps[(t * tiles + l) * 256 + g] * (1 - u) + maps[(t * tiles + r) * 256 + g] * u
                let down = maps[(b * tiles + l) * 256 + g] * (1 - u) + maps[(b * tiles + r) * 256 + g] * u
                out[y * w + x] += (up * (1 - v) + down * v - out[y * w + x]) * clear
            }
        }
        return out
    }
}
var tone = Tone()

/// Makes edges crisp: the difference to a blurred copy, added on top. Cells are twice as tall as wide, hence two blurs.
func sharpen(_ cell: [Double], _ cols: Int, _ rows: Int, _ much: Double) -> [Double] {
    func kernel(_ sigma: Double) -> [Double] {
        let r = Int((sigma * 2.5).rounded(.up)), k = (-r...r).map { exp(-Double($0 * $0) / (2 * sigma * sigma)) }, sum = k.reduce(0, +)
        return k.map { $0 / sum }
    }
    func blur(_ a: [Double], _ k: [Double], _ dx: Int, _ dy: Int) -> [Double] {
        let r = k.count / 2
        var out = a
        for y in 0..<rows { for x in 0..<cols {
            var sum = 0.0
            for i in -r...r { sum += k[i + r] * a[min(rows - 1, max(0, y + i * dy)) * cols + min(cols - 1, max(0, x + i * dx))] }
            out[y * cols + x] = sum
        } }
        return out
    }
    let soft = blur(blur(cell, kernel(1.6), 1, 0), kernel(0.8), 0, 1)
    return zip(cell, soft).map { min(255, max(0, $0 + much * ($0 - $1))) }
}

func pick(_ v: Double, _ chars: [Character]) -> Character {
    let level = pow(v / 255, 0.75), n = chars.count
    if n >= 60 { return chars[min(n - 1, Int(level * Double(n - 1) + 1e-6))] }   // long sets blend into the blank
    return level < 0.12 ? chars[0] : chars[1 + min(n - 2, Int((level - 0.12) / 0.88 * Double(n - 1)))]
}

func draw(_ p: Picture, cols: Int, rows: Int, style: Style, chars: [Character], words: Bool = false) -> [String] {
    var lines: [String] = []
    if style == .blocks {
        let px = tone.steady(shrink(p, cols, rows * 2, cell: 1, fill: true, flip: true))
        return blocks(zip(px, tone.levels(px, cols, rows * 2)).map { c, v in
            let up = min(12, (12 + v * 0.92) / max(1, light(c)))
            return (min(255, c.0 * up), min(255, c.1 * up), min(255, c.2 * up))
        }, cols, rows)
    }
    let w = cols * 2, px = tone.steady(shrink(p, w, rows * 2, cell: 2, fill: true, flip: true)), fine = tone.levels(px, w, rows * 2)
    var cell = [Double](repeating: 0, count: cols * rows)
    for r in 0..<rows { for c in 0..<cols {
        let i = r * 2 * w + c * 2
        cell[r * cols + c] = (fine[i] + fine[i + 1] + fine[i + w] + fine[i + w + 1]) / 4
    } }
    cell = sharpen(cell, cols, rows, 2 * tone.clear * tone.clear)
    for r in 0..<rows {
        var s = "", last = (-1, 0, 0)
        for c in 0..<cols {
            let v = cell[r * cols + c]
            // each line of words starts a little further on, so they do not form columns
            let ch = words ? (v < (style == .ascii ? 105 : 14) ? " " : chars[(c + r * 3) % chars.count]) : pick(v, chars)
            if style != .ascii && ch != " " {
                var k: RGB
                if let steps = inks[style] {
                    let t = pow(v / 255, 0.85) * Double(steps.count - 1), a = min(Int(t), steps.count - 2), u = t - Double(a), x = steps[a], y = steps[a + 1]
                    k = (x.0 + (y.0 - x.0) * u, x.1 + (y.1 - x.1) * u, x.2 + (y.2 - x.2) * u)
                } else {   // the picture's own colour, a little more vivid, lit by the sharpened grey
                    let q = px[r * 2 * w + c * 2], z = px[(r * 2 + 1) * w + c * 2 + 1], m = (q.0 + q.1 + q.2 + z.0 + z.1 + z.2) / 3
                    k = (max(0, m + 1.3 * (q.0 + z.0 - m)), max(0, m + 1.3 * (q.1 + z.1 - m)), max(0, m + 1.3 * (q.2 + z.2 - m)))
                    let up = (76 + 0.7 * v) / max(k.0, k.1, k.2, 1)
                    k = (k.0 * up, k.1 * up, k.2 * up)
                }
                let now = (Int(k.0) & ~7, Int(k.1) & ~7, Int(k.2) & ~7)
                if now != last { s += paint(now, 38); last = now }
            }
            s.append(ch)
        }
        lines.append(style == .ascii ? s : s + "\u{1b}[0m")
    }
    return lines
}

/// Two pixels in every character.
func blocks(_ picture: [RGB], _ cols: Int, _ rows: Int) -> [String] {
    let px = picture.map { (Int($0.0) & ~3, Int($0.1) & ~3, Int($0.2) & ~3) }
    return (0..<rows).map { r in
        var s = "", top = (-1, 0, 0), low = (-1, 0, 0)
        for c in 0..<cols {
            let a = px[r * 2 * cols + c], b = px[(r * 2 + 1) * cols + c]
            if a != top { s += paint(a, 38); top = a }
            if b != low { s += paint(b, 48); low = b }
            s += "▀"
        }
        return s + "\u{1b}[0m"
    }
}

// ---------- o show ----------
func show(_ path: String) {
    let opts = [kCGImageSourceCreateThumbnailFromImageAlways: true, kCGImageSourceThumbnailMaxPixelSize: 1200,
                kCGImageSourceCreateThumbnailWithTransform: true] as CFDictionary
    guard let src = CGImageSourceCreateWithURL(URL(fileURLWithPath: path) as CFURL, nil),
          let img = CGImageSourceCreateThumbnailAtIndex(src, 0, opts) else { fail("that is not a picture o can read") }
    var p = Picture(w: img.width, h: img.height, bgra: [UInt8](repeating: 0, count: img.width * img.height * 4))
    p.bgra.withUnsafeMutableBytes { buf in
        let ctx = CGContext(data: buf.baseAddress, width: img.width, height: img.height, bitsPerComponent: 8,
                            bytesPerRow: img.width * 4, space: CGColorSpace(name: CGColorSpace.sRGB)!,
                            bitmapInfo: CGImageAlphaInfo.premultipliedFirst.rawValue | CGBitmapInfo.byteOrder32Little.rawValue)
        ctx?.draw(img, in: CGRect(x: 0, y: 0, width: img.width, height: img.height))
    }
    let win = window(), scale = min(Double(win.cols) / Double(p.w), Double(max(2, win.rows - 3) * 2) / Double(p.h), 1)
    let cols = max(1, Int(Double(p.w) * scale)), rows = max(1, Int(Double(p.h) * scale / 2))
    print(blocks(shrink(p, cols, rows * 2, cell: 1, fill: false, flip: false), cols, rows).joined(separator: "\n"))
}

// ---------- o mirror ----------
final class Eye: NSObject, AVCaptureVideoDataOutputSampleBufferDelegate {
    let session = AVCaptureSession(), queue = DispatchQueue(label: "o.camera"), lock = NSLock()
    private var newest: Picture?
    func take() -> Picture? { lock.lock(); defer { newest = nil; lock.unlock() }; return newest }

    func start() {
        let ready = DispatchSemaphore(value: 0)
        var allowed = false
        AVCaptureDevice.requestAccess(for: .video) { allowed = $0; ready.signal() }
        ready.wait()
        if !allowed { fail("the camera is blocked. Allow your terminal under: o settings privacy  (then Camera)", 3) }
        guard let cam = AVCaptureDevice.default(.builtInWideAngleCamera, for: .video, position: .unspecified)
                ?? AVCaptureDevice.default(for: .video), let input = try? AVCaptureDeviceInput(device: cam),
              session.canAddInput(input) else { fail("no camera found, or another app is holding on to it", 4) }
        session.sessionPreset = .vga640x480
        session.addInput(input)
        let out = AVCaptureVideoDataOutput()
        out.videoSettings = [kCVPixelBufferPixelFormatTypeKey as String: kCVPixelFormatType_32BGRA]
        out.alwaysDiscardsLateVideoFrames = true
        out.setSampleBufferDelegate(self, queue: queue)
        session.addOutput(out)
        session.startRunning()
    }

    func captureOutput(_ o: AVCaptureOutput, didOutput sample: CMSampleBuffer, from c: AVCaptureConnection) {
        guard let buf = CMSampleBufferGetImageBuffer(sample) else { return }
        CVPixelBufferLockBaseAddress(buf, .readOnly)
        defer { CVPixelBufferUnlockBaseAddress(buf, .readOnly) }
        guard let base = CVPixelBufferGetBaseAddress(buf) else { return }
        let w = CVPixelBufferGetWidth(buf), h = CVPixelBufferGetHeight(buf), row = CVPixelBufferGetBytesPerRow(buf)
        var p = Picture(w: w, h: h, bgra: [UInt8](repeating: 0, count: w * h * 4))
        p.bgra.withUnsafeMutableBytes { for y in 0..<h { memcpy($0.baseAddress! + y * w * 4, base + y * row, w * 4) } }
        lock.lock(); newest = p; lock.unlock()
    }
}

/// A moving face, so the tests never need a camera.
func pretend(_ t: Double, dark: Bool) -> Picture {
    let w = 320, h = 240
    var p = Picture(w: w, h: h, bgra: [UInt8](repeating: 255, count: w * h * 4))
    for y in 0..<h { for x in 0..<w {
        let dx = Double(x) - 160 - 30 * sin(t), dy = Double(y) - 120
        let face = dx * dx / 4900 + dy * dy / 8100 < 1
        let eye = min(pow(dx - 25, 2), pow(dx + 25, 2)) + pow(dy + 25, 2) < 90
        let mouth = abs(dy - 35 + dx * dx / 90) < 5 && abs(dx) < 28
        let c = eye || mouth ? (30, 20, 30) : face ? (235, 185 - Int(abs(dx) / 2), 150) : (30, 40 + y / 5, 90 + x / 4)
        let i = (y * w + x) * 4, all = [c.2, c.1, c.0]
        for k in 0..<3 { p.bgra[i + k] = dark ? UInt8(4 + all[k] / 14 + (x &* 7919 &+ y &* 104729 &+ Int(t * 1000) &* 31337) % 97 % 9) : UInt8(all[k]) }
    } }
    return p
}

var before = termios()
let enter = "\u{1b}[?1049h\u{1b}[?25l\u{1b}[2J", leave = "\u{1b}[?2026l\u{1b}[0m\u{1b}[?25h\u{1b}[?1049l"
var stop: sig_atomic_t = 0
func put(_ s: String) { var d = Data(s.utf8)[...]; while !d.isEmpty { let n = d.withUnsafeBytes { write(1, $0.baseAddress, $0.count) }; if n > 0 { d = d.dropFirst(n) } else if errno != EINTR && errno != EAGAIN { stop = 1; return } } }

func mirror(_ args: [String]) {
    let test = args.contains("--test"), save = args.last ?? ""
    var style = Style(rawValue: args.first ?? "") ?? .color, set = 0
    let own = args.count > 2 ? args[1].filter { !$0.isNewline } : ""   // your own words
    let all = (own.isEmpty ? [] : [(name: "words", chars: Array(own + " "))]) + sets
    guard isatty(0) == 1, isatty(1) == 1 else { fail("the mirror needs a terminal window") }
    let eye = Eye()
    if !test { print("Asking for the camera..."); eye.start() }
    tcgetattr(0, &before)
    var raw = before
    cfmakeraw(&raw); raw.c_cc.16 = 0; raw.c_cc.17 = 0   // VMIN, VTIME: never wait for a key
    tcsetattr(0, TCSAFLUSH, &raw)
    for s in [SIGINT, SIGTERM, SIGHUP] { signal(s) { _ in stop = 1 } }
    signal(SIGPIPE, SIG_IGN)
    put(enter)
    var frozen = false, picture: Picture?, note = "", noteUntil = Date.distantPast, seen = false, size = (0, 0), dirty = true
    let began = Date()
    while stop == 0 {
        var key = [UInt8](repeating: 0, count: 16)
        let n = read(0, &key, 16)
        if n > 0 {
            dirty = true
            switch key[0] {
            case 3, UInt8(ascii: "q"), UInt8(ascii: "Q"): stop = 1
            case 27: if n == 1 { stop = 1 }   // Esc alone; arrow keys also begin with it
            case UInt8(ascii: "c"): style = Style.allCases[(Style.allCases.firstIndex(of: style)! + 1) % Style.allCases.count]
            case UInt8(ascii: "x"): set = (set + 1) % all.count
            case UInt8(ascii: " "): frozen.toggle()
            case UInt8(ascii: "s"):
                if let p = picture {
                    let w = window(), f = DateFormatter(); f.dateFormat = "yyyy-MM-dd HH.mm.ss"
                    let path = "\(save)/mirror \(f.string(from: Date())).txt"
                    let text = draw(p, cols: w.cols, rows: max(1, w.rows - 1), style: .ascii, chars: all[set].chars, words: all[set].name == "words")
                    let ok = (try? (text.joined(separator: "\n") + "\n").write(toFile: path, atomically: true, encoding: .utf8)) != nil
                    note = ok ? "saved to the Desktop as text" : "could not save"; noteUntil = Date().addingTimeInterval(2)
                }
            default: break
            }
        } else if n < 0 && errno != EINTR && errno != EAGAIN { stop = 1 }
        if stop != 0 { break }
        if !frozen, let p = test ? pretend(Date().timeIntervalSince(began) * 2, dark: args.contains("--dark")) : eye.take() { picture = p; seen = true; dirty = true }
        if !seen && Date().timeIntervalSince(began) > 8 {
            tcsetattr(0, TCSAFLUSH, &before); put(leave); fail("the camera is on but sends no picture. Is another app using it?", 4)
        }
        let w = window()
        if (w.cols, w.rows) != size { put("\u{1b}[2J"); size = (w.cols, w.rows); dirty = true }
        if dirty, let p = picture {
            dirty = false
            let hint = noteUntil > Date() ? note : "q quit   c color: \(style.rawValue)   x letters: \(all[set].name)   space \(frozen ? "go on" : "freeze")   s save"
            var s = "\u{1b}[?2026h\u{1b}[H"
            for (i, l) in draw(p, cols: w.cols, rows: max(1, w.rows - 1), style: style, chars: all[set].chars, words: all[set].name == "words").enumerated() { s += "\u{1b}[\(i + 1);1H" + l }
            put(s + "\u{1b}[\(w.rows);1H\u{1b}[2m" + hint.prefix(max(0, w.cols - 1)) + "\u{1b}[0m\u{1b}[K\u{1b}[?2026l")
        }
        usleep(test ? 30_000 : 10_000)
    }
    eye.session.stopRunning()
    put(leave)
    tcsetattr(0, TCSAFLUSH, &before)
}

// ---------- o look hotkey ----------
let keys: [String: Int] = [
    "`": 50, "space": 49, "return": 36, "tab": 48, "esc": 53, "-": 27, "=": 24, "[": 33, "]": 30, "\\": 42, ";": 41, "'": 39,
    ",": 43, ".": 47, "/": 44, "a": 0, "b": 11, "c": 8, "d": 2, "e": 14, "f": 3, "g": 5, "h": 4, "i": 34, "j": 38, "k": 40,
    "l": 37, "m": 46, "n": 45, "o": 31, "p": 35, "q": 12, "r": 15, "s": 1, "t": 17, "u": 32, "v": 9, "w": 13, "x": 7, "y": 16,
    "z": 6, "0": 29, "1": 18, "2": 19, "3": 20, "4": 21, "5": 23, "6": 22, "7": 26, "8": 28, "9": 25, "f1": 122, "f2": 120,
    "f3": 99, "f4": 118, "f5": 96, "f6": 97, "f7": 98, "f8": 100, "f9": 101, "f10": 109, "f11": 103, "f12": 111]
var target = ""

func toggle() {
    let ws = NSWorkspace.shared
    if let app = ws.frontmostApplication, app.bundleIdentifier == target { app.hide(); return }
    guard let url = ws.urlForApplication(withBundleIdentifier: target) else { return }
    ws.openApplication(at: url, configuration: NSWorkspace.OpenConfiguration())
}

func hotkey(_ spec: String, _ app: String, check: Bool) {
    var mods = 0, code: Int?
    for part in spec.lowercased().split(separator: "+").map(String.init) {
        switch part {
        case "ctrl", "control": mods |= controlKey
        case "opt", "option", "alt": mods |= optionKey
        case "cmd", "command": mods |= cmdKey
        case "shift": mods |= shiftKey
        default: if code != nil || keys[part] == nil { fail("don't know the key '\(part)'", 2) }; code = keys[part]
        }
    }
    guard let code, mods & ~shiftKey != 0 || spec.lowercased().hasPrefix("f") else { fail("use a key with ctrl, option or cmd, like ctrl+`", 2) }
    target = app
    NSApplication.shared.setActivationPolicy(.accessory)
    var kind = EventTypeSpec(eventClass: OSType(kEventClassKeyboard), eventKind: UInt32(kEventHotKeyPressed)), ref: EventHotKeyRef?
    InstallEventHandler(GetApplicationEventTarget(), { _, _, _ in toggle(); return noErr }, 1, &kind, nil, nil)
    let got = RegisterEventHotKey(UInt32(code), UInt32(mods), EventHotKeyID(signature: 0x6f, id: 1), GetApplicationEventTarget(),
                                  OptionBits(kEventHotKeyExclusive), &ref)
    if got != noErr { fail("\(spec) is already used by something else. Pick another", 5) }
    if check { return }
    NSApplication.shared.run()
}

let args = Array(CommandLine.arguments.dropFirst())
switch args.first {
case "mirror": mirror(Array(args.dropFirst()))
case "show" where args.count == 2: show(args[1])
case "hotkey" where args.count == 3: hotkey(args[1], args[2], check: false)
case "toggle" where args.count == 2: target = args[1]; toggle(); RunLoop.main.run(until: Date().addingTimeInterval(1))
case "hotkey-check" where args.count == 2: hotkey(args[1], "", check: true)
default: fail("this is a part of justopen. Run: o help", 2)
}
