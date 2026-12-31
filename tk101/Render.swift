import Foundation
import Metal
let device = MTLCreateSystemDefaultDevice()!
let shader = try device.makeLibrary(source:String(contentsOfFile:"tank.metal",encoding:.utf8),options:nil)
let pipeline = try device.makeComputePipelineState(function:shader.makeFunction(name:"tank")!)
let queue = device.makeCommandQueue()!
let td = MTLTextureDescriptor.texture2DDescriptor(pixelFormat:.rgba8Unorm,width:640,height:480,mipmapped:false)
td.storageMode = .shared
td.usage = [.shaderWrite]
let tex = device.makeTexture(descriptor:td)!
let size = 640*480*4
var pixels = Data(count:size)
while let line = readLine() {
 let args=line.split(separator:" ").compactMap{ Float($0) }
 guard args.count==4 else {break}
 autoreleasepool {
 var v=SIMD4<Float>(args)
 let cmd=queue.makeCommandBuffer()!
 let enc=cmd.makeComputeCommandEncoder()!
 enc.setComputePipelineState(pipeline)
 enc.setTexture(tex,index:0)
 enc.setBytes(&v,length:16,index:0)
 enc.dispatchThreads(MTLSize(width:640,height:480,depth:1),threadsPerThreadgroup:MTLSize(width:16,height:16,depth:1))
 enc.endEncoding()
 cmd.commit()
 cmd.waitUntilCompleted()
 precondition(cmd.status == .completed)
 pixels.withUnsafeMutableBytes { tex.getBytes($0.baseAddress!,bytesPerRow:2560,from:MTLRegionMake2D(0,0,640,480),mipmapLevel:0) }
 FileHandle.standardOutput.write(pixels)
 }
}
