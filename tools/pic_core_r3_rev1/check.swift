import AppKit
import WebKit
let app = NSApplication.shared
app.setActivationPolicy(.prohibited)
let file=URL(fileURLWithPath:CommandLine.arguments[1])
let saved=URL(fileURLWithPath:CommandLine.arguments[2])
let expected=Int(CommandLine.arguments[3])!
let settings=WKWebViewConfiguration()
settings.websiteDataStore = .nonPersistent()
let view=WKWebView(frame:NSRect(x:0,y:0,width:1450,height:960),configuration:settings)
class Validator:NSObject,WKNavigationDelegate {
    func webView(_ w:WKWebView, didFinish navigation:WKNavigation!) {
        let js="""
         (() => {
            const all = (x) => [...document.querySelectorAll(x)]
            const node = s => document.getElementById(s)
            const n = node('case').length
            node('unsure').click()
            const u = node('case').length
            const seen = node('trace').textContent.includes('JUDGE_UNRESOLVED') && all('#trace tbody tr').length===5
            node('model').click()
            const selected=node('case').length>0 && node('trace').textContent.includes('相移')
            node('veto').click()
            const veto=node('case').length
            node('failure').click()
            const fail=node('trace').textContent.includes('PHYSICAL_FAIL')
            node('reset').click()
            node('track').value='matched96'
            node('track').onchange()
            const matched=all('#score tbody tr').length
            node('track').value='main'
            node('track').onchange()
            const content=document.body.innerText
            return [n,u,veto,Number(seen),Number(selected),Number(fail),matched,node('device').length,node('design').length,all('#old tbody tr').length,all('script[src],iframe,img,link').length,all('svg').length,Number(/NaN|undefined/.test(content))]
         })()
        """
        w.evaluateJavaScript(js) {value, err in
           guard let counts=value as? [Int], counts == [3984,expected,2,1,1,1,5,42,24,9,0,2,0] else {
               print("HTML verification failure", String(describing:value), String(describing:err)); exit(2)
           }
           print("WebKit", file.lastPathComponent, counts)
           let snapshot = WKSnapshotConfiguration(); snapshot.snapshotWidth = 940; w.takeSnapshot(with:snapshot) {image,error in
               guard let raw=image?.tiffRepresentation, let data=NSBitmapImageRep(data:raw)?.representation(using:.png,properties:[:]) else {
                  print("snapshot error", String(describing:error)); exit(3)
               }
               try! data.write(to:saved)
               exit(0)
           }
        }
    }
    func webView(_ w:WKWebView,didFail navigation:WKNavigation!, withError error:Error){
        print(error);exit(4)
    }
}
let validator=Validator()
view.navigationDelegate=validator
_ = view.loadFileURL(file,allowingReadAccessTo:file)
DispatchQueue.main.asyncAfter(deadline:.now()+20) { print("load timeout");exit(5) }
app.run()
