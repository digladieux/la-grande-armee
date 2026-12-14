// Masque du sujet (détourage « copier le sujet » de macOS, Vision) pour une liste d'images.
//   swiftc -O scripts/video/masques.swift -o <binaire>
//   <binaire> sortie_dossier image1.png image2.png …   → sortie_dossier/<nom>.png (gris : blanc = personnage)
// Comprend le dessin : un kimono blanc reste opaque, le fond vu entre les jambes devient transparent.
import AppKit
import CoreImage
import Foundation
import Vision

let args = CommandLine.arguments
let out = URL(fileURLWithPath: args[1])
let ctx = CIContext()
for chemin in args.dropFirst(2) {
  let url = URL(fileURLWithPath: chemin)
  let handler = VNImageRequestHandler(url: url)
  let req = VNGenerateForegroundInstanceMaskRequest()
  do {
    try handler.perform([req])
    guard let obs = req.results?.first else { print("vide", chemin); continue }
    let buf = try obs.generateScaledMaskForImage(forInstances: obs.allInstances, from: handler)
    let ci = CIImage(cvPixelBuffer: buf)
    let cg = ctx.createCGImage(ci, from: ci.extent)!
    let rep = NSBitmapImageRep(cgImage: cg)
    try rep.representation(using: .png, properties: [:])!.write(to: out.appendingPathComponent(url.lastPathComponent))
  } catch {
    print("erreur", chemin, error)
  }
}
