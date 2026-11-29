import json
import time
import urllib.request
from urllib.parse import quote

import websocket

BASE = "file:///C:/Users/StackFF/Desktop/PythonProject/前端模板/prototype-element/site/"


def connect(retries=30):
    last = None
    for _ in range(retries):
        try:
            targets = json.load(urllib.request.urlopen("http://127.0.0.1:9222/json", timeout=2))
            pages = [t for t in targets if t.get("type") == "page"]
            if pages:
                return websocket.create_connection(pages[0]["webSocketDebuggerUrl"], timeout=15)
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
        result = self.send(
            "Runtime.evaluate",
            {"expression": expression, "returnByValue": True, "awaitPromise": True},
        )
        return result.get("result", {}).get("result", {}).get("value")

    def goto(self, name, wait=4.5):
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
    result = {}

    c.goto("resources.html")
    result["resources_cards"] = c.eval("document.querySelectorAll('.res-card').length")
    result["resources_count"] = c.eval("document.getElementById('res-count').textContent")
    result["resources_first_has_bg"] = c.eval(
        "(function(){var e=document.querySelector('.res-card .p-card__cover.has-media');return e?getComputedStyle(e).backgroundImage.slice(0,60):''})()"
    )
    result["stats"] = c.eval(
        "['projects','inheritors','resources','images'].map(function(k){return document.getElementById('res-stat-'+k).textContent})"
    )
    # click first card -> dialog
    c.eval("document.querySelector('.res-card').click()")
    time.sleep(0.4)
    result["dialog_open"] = c.eval("!document.getElementById('res-dialog').hidden")
    result["dialog_title"] = c.eval("document.querySelector('.res-dialog__body h2').textContent")
    result["dialog_images"] = c.eval("document.querySelectorAll('.res-dialog__figure img').length")
    c.eval("document.querySelector('#res-dialog [data-close]').click()")
    # filter type = 传承人
    c.eval(
        "var s=document.getElementById('res-type');s.value='传承人';s.dispatchEvent(new Event('change',{bubbles:true}));"
    )
    time.sleep(0.3)
    result["inheritor_count_text"] = c.eval("document.getElementById('res-count').textContent")
    result["inheritor_all"] = c.eval(
        "Array.from(document.querySelectorAll('.res-card .p-card__cover-tag')).every(function(x){return x.textContent==='传承人'})"
    )
    # reset
    c.eval("document.getElementById('res-reset').click()")
    time.sleep(0.2)

    c.goto("project.html?id=" + quote("Ⅷ-7"))
    result["detail_title"] = c.eval("document.querySelector('.detail-title').textContent")
    result["detail_meta"] = c.eval("document.querySelector('.detail-meta').textContent.trim().slice(0,80)")
    result["detail_images"] = c.eval("document.querySelectorAll('.detail-figure__media img').length")
    result["detail_source_card"] = c.eval("document.querySelectorAll('.detail-side-card .el-card__title')[2].textContent")
    result["detail_side_titles"] = c.eval(
        "Array.from(document.querySelectorAll('.detail-side-card .el-card__title')).map(function(x){return x.textContent})"
    )
    result["detail_meta_raw"] = c.eval("document.querySelector('.detail-meta').textContent")
    result["detail_desc_start"] = c.eval("document.querySelector('.detail-body-text').textContent.slice(0,120)")
    result["detail_cover_bg"] = c.eval(
        "(function(){var e=document.querySelector('.detail-cover');return e?getComputedStyle(e).backgroundImage.slice(0,60):''})()"
    )

    c.goto("projects.html")
    result["projects_media_cards"] = c.eval("document.querySelectorAll('.p-card__cover.has-media').length")
    result["projects_cards"] = c.eval("document.querySelectorAll('.p-card').length")

    c.goto("home.html")
    result["home_stats"] = c.eval(
        "Array.from(document.querySelectorAll('.hero-stat__value')).map(function(x){return x.textContent})"
    )
    result["home_region_media"] = c.eval("document.querySelectorAll('.region-media-card').length")
    result["home_categories"] = c.eval(
        "Array.from(document.querySelectorAll('.category-card__count')).slice(0,3).map(function(x){return x.textContent})"
    )

    result["errors"] = c.errors()
    with open("data-pipeline/tmp/cdp_result.json", "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    print("written")


if __name__ == "__main__":
    main()