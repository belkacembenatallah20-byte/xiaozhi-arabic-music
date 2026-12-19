import urllib.request
import urllib.parse

def search_youtube_audio(query):
    encoded_query = urllib.parse.quote(f"{query} AND mediatype:audio")
    search_url = f"https://archive.org{encoded_query}&fl[]=identifier,title&rows=1&output=json"
    try:
        req = urllib.request.urlopen(search_url, timeout=10)
        data = json.loads(req.read().decode('utf-8'))
        docs = data.get("response", {}).get("docs", [])
        if docs:
            identifier = docs[0]["identifier"]
            title = docs[0].get("title", query)
            meta_url = f"https://archive.org{identifier}"
            meta_req = urllib.request.urlopen(meta_url, timeout=10)
            meta_data = json.loads(meta_req.read().decode('utf-8'))
            for f in meta_data.get("files", []):
                name = f.get("name", "")
                if name.endswith(".mp3"):
                    mp3_url = f"https://archive.org{identifier}/{urllib.parse.quote(name)}"
                    return {"title": title, "url": mp3_url}
    except Exception as e:
        print("Search error:", e)
    return None
