// Apple Vision OCR (macOS): prints the recognised text lines of each image given, with their boxes.
// Built and run by ocr_vision.py. Output per image: "### FILE<TAB>WIDTH<TAB>HEIGHT", then
// "x<TAB>y<TAB>w<TAB>h<TAB>text" per line (pixels, origin top left). French recognition, no language correction.
import Foundation
import Vision
import AppKit

for path in CommandLine.arguments.dropFirst() {
    guard let image = NSImage(contentsOfFile: path),
          let cg = image.cgImage(forProposedRect: nil, context: nil, hints: nil) else {
        print("### \(path)\tERROR"); continue
    }
    let W = Double(cg.width), H = Double(cg.height)
    let request = VNRecognizeTextRequest()
    request.recognitionLevel = .accurate
    request.recognitionLanguages = ["fr-FR"]
    request.usesLanguageCorrection = false
    let handler = VNImageRequestHandler(cgImage: cg, options: [:])
    try? handler.perform([request])
    print("### \(path)\t\(cg.width)\t\(cg.height)")
    for obs in request.results ?? [] {
        guard let top = obs.topCandidates(1).first else { continue }
        let b = obs.boundingBox
        let x = Int(b.minX * W), y = Int((1 - b.maxY) * H), w = Int(b.width * W), h = Int(b.height * H)
        print("\(x)\t\(y)\t\(w)\t\(h)\t\(top.string)")
    }
}
