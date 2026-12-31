import AppKit
import AVFoundation

let app = NSApplication.shared
let autoTest = CommandLine.arguments.contains("--exercise")
let smoke = CommandLine.arguments.contains("--smoke") || autoTest
func send(_ s:String) { FileHandle.standardOutput.write(Data(s.utf8)) }
final class Panel:NSView {
 var didStart=false
 var image:CGImage?
 var player:AVAudioPlayer?
 override var acceptsFirstResponder:Bool { true }
 override func keyDown(with event:NSEvent){
  guard !event.isARepeat,let s=event.charactersIgnoringModifiers?.lowercased(),["q","p","s","r"].contains(s) else{return}
  send(s)
 }
 override func mouseDown(with event:NSEvent){
  let p=convert(event.locationInWindow,from:nil)
  press(p.x*1440/bounds.width,900-p.y*900/bounds.height)
 }
 func press(_ x:CGFloat,_ y:CGFloat){
  for i in 0..<3 {
   let a=CGFloat(738+222*i),b=CGFloat(72+206*i)
   if (y>=818 && y<=876 && x>=a && x<=a+210) ||
      (y>=534 && y<=594 && x>=b && x<=b+193) {send(["p","s","r"][i]);return}
  }
 }
 override func draw(_ dirtyRect:NSRect) {
  if let img=image {NSGraphicsContext.current!.cgContext.draw(img,in:bounds)}
 }
 func update(_ frame:Data,_ sound:Data){
  image=CGImage(width:1440,height:900,bitsPerComponent:8,bitsPerPixel:32,bytesPerRow:5760,
  space:CGColorSpaceCreateDeviceRGB(),bitmapInfo:CGBitmapInfo(rawValue:CGImageAlphaInfo.noneSkipLast.rawValue),
  provider:CGDataProvider(data:frame as CFData)!,decode:nil,shouldInterpolate:true,intent:.defaultIntent)!
  needsDisplay=true
  if !sound.isEmpty {
    player=try! AVAudioPlayer(data:sound)
    if !smoke {player?.play()}
  }
  if autoTest && !didStart {
    didStart=true
    press(88,550)
    for _ in 0..<5 {press(1020,844)}
    press(88,550);press(1020,844)
    send("q")
  } else if smoke && !autoTest && player != nil {
    precondition(player!.duration>0.9)
    press(88,550);press(1020,844);press(1300,840)
    send("q")
  }
 }
}
class Delegate:NSObject,NSWindowDelegate {
 func windowWillClose(_ n:Notification){if !smoke {send("q")}}
}
let delegate=Delegate()
let panel=Panel()
let window=NSWindow(contentRect:NSMakeRect(0,0,1152,720),styleMask:[.titled,.resizable,.closable,.miniaturizable],backing:.buffered,defer:false)
window.delegate=delegate
window.isReleasedWhenClosed=false
window.contentAspectRatio=CGSize(width:1440,height:900)
window.contentView=panel
window.title="Honeygrit Connected    •    TK-101   |   P Pump     S Step     R Reset     Q Quit"
window.center()
if !smoke {
 app.setActivationPolicy(.regular)
 window.makeKeyAndOrderFront(nil)
 window.makeFirstResponder(panel)
 app.activate(ignoringOtherApps:true)
}
func take(_ count:Int)->Data? {
 var b=Data()
 while b.count<count {
  let part=FileHandle.standardInput.readData(ofLength:count-b.count)
  if part.isEmpty {return nil}
  b.append(part)
 }
 return b
}
DispatchQueue.global().async {
 while let h=take(4) {
  let count=h.withUnsafeBytes { Int($0.loadUnaligned(as:UInt32.self)) }
  guard count<200000, let s=take(count),let frame=take(1440*900*4) else {break}
  DispatchQueue.main.sync {panel.update(frame,s)}
 }
 DispatchQueue.main.async { app.terminate(nil) }
}
app.run()
