"""Public catalogue and citation discovery, no participant or grading imports."""
from concurrent.futures import ThreadPoolExecutor
import json
import re
from urllib import parse, request
from .acquire import STATE, atomic

PAPERS = {"Twayana":"10.1364/OE.430818","Xiang":"10.1038/s41586-023-06251-w",
          "Ulanov":"10.1038/s41467-025-66703-x","Lei":"10.1103/PhysRevLett.130.093801",
          "Liu":"10.1038/s41467-021-21973-z","Li":"10.1364/OME.474200","Gao":"10.1364/OL.496336","Chen":"10.1364/OE.562026"}
QUERIES = ["microring backscattering transmission", "microresonator swept wavelength interferometry",
           "microring undercoupled overcoupled phase data", "resonator wafer linewidth transmission spectra"]
def get(url):
    with request.urlopen(request.Request(url,headers={"User-Agent":"OptoBench scientific data audit"}),timeout=30) as f:
        return json.load(f)
def collect(task):
    name,url=task
    try:
        if name.startswith("citing"):
            paper=get("https://api.openalex.org/works/https://doi.org/"+PAPERS[name[7:]])
            url=url.replace("https%3A%2F%2Fdoi.org%2F"+parse.quote_plus(PAPERS[name[7:]]), paper["id"].rsplit("/",1)[-1])
        data=get(url)
        if name.startswith("citing"):
            pages=list(data["results"])
            while len(pages)<data["meta"]["count"]:
                nextp=len(pages)//100+1
                more=get(url+"&page="+str(nextp))
                if not more["results"]:break
                pages.extend(more["results"])
            data["results"]=pages
        if name.startswith("crossref"):
            obj=data["message"]
            items=[{"doi":s.get("DOI"),"title":s.get("article-title",s.get("unstructured"))} for s in obj.get("reference",[])]
            result={"title":obj.get("title"),"link":obj.get("link"),"references":items}
        elif name.startswith("datacite"):
            result=[{"doi":v["id"],"title":v["attributes"]["titles"][0]["title"]} for v in data["data"]]
        elif name.startswith("zenodo"):
            result=[{"doi":v.get("doi"),"title":v["metadata"]["title"]} for v in data["hits"]["hits"]]
        else:
            result=[{"doi":v.get("doi"),"title":v.get("title")} for v in data["results"]]
        return {"query":url,"result":result}
    except Exception as exc:
        return {"query":url,"error":str(exc)}
def search():
    tasks=[]
    for name,doi in PAPERS.items():
        tasks.append(("crossref-"+name,"https://api.crossref.org/works/"+doi))
        tasks.append(("citing-"+name,"https://api.openalex.org/works?"+parse.urlencode(
            {"filter":"cites:https://doi.org/"+doi,"per_page":100,"select":"title,doi","sort":"cited_by_count:desc"})))
    for i,q in enumerate(QUERIES):
        tasks.append(("datacite-"+str(i),"https://api.datacite.org/dois?"+parse.urlencode({"query":q,"resource-type-id":"dataset","page[size]":25})))
        tasks.append(("zenodo-"+str(i),"https://zenodo.org/api/records?"+parse.urlencode({"q":q,"size":25})))
    with ThreadPoolExecutor(7) as ex:
        log=dict(zip([t[0] for t in tasks],ex.map(collect,tasks),strict=True))
    atomic(STATE/"metadata"/"citation-search.json",log)
    return {k:v.get("error",len(v.get("result",{}).get("references",[])) if isinstance(v.get("result"),dict) else len(v.get("result",[]))) for k,v in log.items()}
