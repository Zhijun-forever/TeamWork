import json
import time
import urllib.request
from urllib.parse import quote

import websocket

BASE = "file:///C:/Users/StackFF/Desktop/PythonProject/前端模板/prototype-element/site/"


def connect(retries=40):
    last = None
    for _ in range(retries):
        try:
            targets = json.load(urllib.request.urlopen("http://127.0.0.1:9224/json", timeout=2))
            pages = [t for t in targets if t.get("type") == "page"]
            if pages:
                return websocket.create_connection(pages[0]["webSocketDebuggerUrl"], timeout=20)
        except Exception as exc:
            last = exc
            time.sleep(0.5)
    raise RuntimeError(f"cannot connect: {last}")


class CDP:
    def __init__(self):
        self.ws = connect()
        self.id = 0
        self.events = []
        self.send("Page.enable")
        self.send("Runtime.enable")
        self.send("Log.enable")

    def send(self, method, params=None):
        self.id += 1
        msg_id = self.id
        self.ws.send(json.dumps({"id": msg_id, "method": method, "params": params or {}}))
        while True:
            raw = self.ws.recv()
            if not raw:
                continue
            msg = json.loads(raw)
            if msg.get("id") == msg_id:
                return msg
            self.events.append(msg)

    def eval(self, expression):
        result = self.send("Runtime.evaluate", {"expression": expression, "returnByValue": True, "awaitPromise": True})
        return result.get("result", {}).get("result", {}).get("value")

    def goto(self, name, wait=5.0):
        self.send("Page.navigate", {"url": BASE + name})
        time.sleep(wait)

    def errors(self):
        out = []
        for e in self.events:
            if e.get("method") == "Runtime.exceptionThrown":
                out.append(e["params"]["exceptionDetails"].get("text", "exception"))
            if e.get("method") == "Log.entryAdded":
                entry = e["params"]["entry"]
                if entry.get("level") in ("error", "warning"):
                    out.append(entry.get("text", ""))
        return out


def main():
    c = CDP()
    r = {}
    c.goto("resources.html")
    r["cards"] = c.eval("document.querySelectorAll('.res-card').length")
    r["count"] = c.eval("document.getElementById('res-count').textContent")
    r["stats"] = c.eval("['projects','inheritors','resources','images'].map(function(k){return document.getElementById('res-stat-'+k).textContent})")
    r["first_bg"] = c.eval("(function(){var e=document.querySelector('.res-card .p-card__cover.has-media');return e?getComputedStyle(e).backgroundImage.slice(0,50):''})()")
    # gallery filter
    c.eval("var s=document.getElementById('res-type');s.value='图集';s.dispatchEvent(new Event('change',{bubbles:true}));")
    time.sleep(0.3)
    r["gallery_count"] = c.eval("document.getElementById('res-count').textContent")
    r["gallery_all"] = c.eval("Array.from(document.querySelectorAll('.res-card .p-card__cover-tag')).every(function(x){return x.textContent==='图集'})")
    c.eval("document.getElementById('res-reset').click();")
    time.sleep(0.2)
    # province filter + el-tag chip
    c.eval("var s=document.getElementById('res-province');s.value='安徽省';s.dispatchEvent(new Event('change',{bubbles:true}));")
    time.sleep(0.3)
    r["anhui_count"] = c.eval("document.getElementById('res-count').textContent")
    r["anhui_chip"] = c.eval("document.querySelector('.active-filters .el-tag') ? document.querySelector('.active-filters .el-tag').textContent.trim() : ''")
    r["chip_has_close"] = c.eval("!!document.querySelector('.active-filters .el-tag .close')")
    c.eval("document.querySelector('.active-filters .el-tag .close').click();")
    time.sleep(0.2)
    r["after_chip_close"] = c.eval("document.getElementById('res-count').textContent")
    # projects page filter tags
    c.goto("projects.html")
    r["projects_default_filter"] = c.eval("document.querySelector('.active-filters').textContent.trim()")
    c.eval("var r=document.getElementById('region');r.value='贵州省';r.dispatchEvent(new Event('change',{bubbles:true}));var c=document.getElementById('category');c.value='传统美术';c.dispatchEvent(new Event('change',{bubbles:true}));")
    time.sleep(0.2)
    r["projects_chips"] = c.eval("Array.from(document.querySelectorAll('.active-filters .el-tag')).map(function(x){return x.textContent.trim()})")
    c.eval("document.querySelector('.active-filters [data-clear-all]').click();")
    time.sleep(0.2)
    r["projects_after_clear"] = c.eval("document.querySelector('.active-filters').textContent.trim()")
    # detail
    c.goto("project.html?id=" + quote("Ⅷ-7"))
    r["detail_title"] = c.eval("document.querySelector('.detail-title').textContent")
    r["detail_images"] = c.eval("document.querySelectorAll('.detail-figure__media img').length")
    r["detail_meta"] = c.eval("document.querySelector('.detail-meta').textContent.trim()")
    # home
    c.goto("home.html")
    r["home_stats"] = c.eval("Array.from(document.querySelectorAll('.hero-stat__value')).map(function(x){return x.textContent})")
    r["home_region_media"] = c.eval("document.querySelectorAll('.region-media-card').length")
    r["errors"] = c.errors()
    with open("data-pipeline/build/cdp_final.json", "w", encoding="utf-8") as f:
        json.dump(r, f, ensure_ascii=False, indent=1)
    print("written")


if __name__ == "__main__":
    main()