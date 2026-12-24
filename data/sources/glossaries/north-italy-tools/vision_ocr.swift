// Read page images with Apple's Vision text recognition (macOS), one TSV per page.
//
//   swiftc -O vision_ocr.swift -o vision_ocr
//   ./vision_ocr out_dir page1.jpg page2.jp2 ...
//
// For each image `NNNN.ext` writes `out_dir/NNNN.tsv`: one row per word, `line left top width
// height conf text`, `line` numbering the text lines Vision finds (a Vision line may run across
// two columns: the word boxes tell them apart), the box in pixels from the top-left corner. Language
// correction is off, so dialect words are not "corrected" into Italian ones. Italian and French
// models (French for ê, ë, ç), or the languages in VISION_LANGS ("de-DE,it-IT"). Pages already done
// are skipped.
import AppKit
import Foundation
import Vision

let arguments = CommandLine.arguments
guard arguments.count >= 3 else {
    FileHandle.standardError.write("usage: vision_ocr out_dir image...\n".data(using: .utf8)!)
    exit(2)
}
let out = URL(fileURLWithPath: arguments[1])
try? FileManager.default.createDirectory(at: out, withIntermediateDirectories: true)

for path in arguments.dropFirst(2) {
    let source = URL(fileURLWithPath: path)
    let target = out.appendingPathComponent(source.deletingPathExtension().lastPathComponent + ".tsv")
    if let size = try? FileManager.default.attributesOfItem(atPath: target.path)[.size] as? Int, size > 40 {
        continue
    }
    guard let image = NSImage(contentsOf: source) else {
        FileHandle.standardError.write("\(path): cannot read\n".data(using: .utf8)!)
        continue
    }
    var rect = CGRect(origin: .zero, size: image.size)
    guard let picture = image.cgImage(forProposedRect: &rect, context: nil, hints: nil) else { continue }
    let width = Double(picture.width), height = Double(picture.height)
    let request = VNRecognizeTextRequest()
    request.recognitionLevel = .accurate
    request.recognitionLanguages = (ProcessInfo.processInfo.environment["VISION_LANGS"] ?? "it-IT,fr-FR")
        .split(separator: ",").map(String.init)      // VISION_LANGS=de-DE,it-IT for a German-glossed book
    request.usesLanguageCorrection = false
    do {
        try VNImageRequestHandler(cgImage: picture, options: [:]).perform([request])
    } catch {
        FileHandle.standardError.write("\(path): \(error)\n".data(using: .utf8)!)
        continue
    }
    var text = "line\tleft\ttop\twidth\theight\tconf\ttext\n"
    for (number, line) in (request.results ?? []).enumerated() {
        guard let best = line.topCandidates(1).first else { continue }
        let string = best.string
        var words: [Range<String.Index>] = []
        var start: String.Index? = nil
        for index in string.indices {
            if string[index].isWhitespace {
                if let begun = start { words.append(begun..<index); start = nil }
            } else if start == nil { start = index }
        }
        if let begun = start { words.append(begun..<string.endIndex) }
        for range in words {
            let box = (try? best.boundingBox(for: range))?.boundingBox ?? line.boundingBox
            text += String(format: "%d\t%d\t%d\t%d\t%d\t%.3f\t", number, Int(box.minX * width), Int((1 - box.maxY) * height),
                           Int(box.width * width), Int(box.height * height), best.confidence) + String(string[range]) + "\n"
        }
    }
    let partial = target.appendingPathExtension("part")
    do {
        try text.write(to: partial, atomically: false, encoding: .utf8)
        _ = try? FileManager.default.removeItem(at: target)
        try FileManager.default.moveItem(at: partial, to: target)
    } catch {
        FileHandle.standardError.write("\(path): \(error.localizedDescription)\n".data(using: .utf8)!)
    }
}
