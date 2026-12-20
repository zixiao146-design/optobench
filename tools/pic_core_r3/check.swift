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
            let n=document.querySelector('#case').length
            const n0=document.querySelector('#id').length
            document.querySelector('#counter').click()
            const t= document.querySelector('#id').selectedOptions[0].text
            document.querySelector('#failure').click()
            const fail=document.querySelector('#result').textContent
            document.querySelector('#llm').click()
            const n1=document.querySelector('#case').length
            return [n,n0,all('svg polyline').length,all('script[src],iframe,img,link').length,all('svg').length,n1,Number(t==='IME_die32_421'),Number(fail.includes('PHYSICAL_FAIL'))]
         })()
        """
        w.evaluateJavaScript(js) {value, err in
           guard let counts=value as? [Int], counts == [3984,97,10,0,4,1,1,1] else {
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
