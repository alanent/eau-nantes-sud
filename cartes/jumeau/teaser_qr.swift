// Le QR code de la fin du film, fait et relu par macOS, sans service extérieur.
//   swift cartes/jumeau/teaser_qr.swift fait https://github.com/alanent/eau-nantes-sud cartes/jumeau/teaser_qr.png
//   swift cartes/jumeau/teaser_qr.swift lit <image>      dit ce que lirait un téléphone
import AppKit
import CoreImage
let a = CommandLine.arguments, c = CIContext()
if a[1] == "fait" {
    let f = CIFilter(name: "CIQRCodeGenerator")!; f.setValue(a[2].data(using: .utf8)!, forKey: "inputMessage"); f.setValue("M", forKey: "inputCorrectionLevel")
    try! c.writePNGRepresentation(of: f.outputImage!, to: URL(fileURLWithPath: a[3]), format: .RGBA8, colorSpace: CGColorSpace(name: CGColorSpace.sRGB)!)      // un pixel par carré
} else {
    let d = CIDetector(ofType: CIDetectorTypeQRCode, context: c, options: [CIDetectorAccuracy: CIDetectorAccuracyHigh])!
    print(d.features(in: CIImage(contentsOf: URL(fileURLWithPath: a[2]))!).compactMap { ($0 as? CIQRCodeFeature)?.messageString })
}
