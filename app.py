import os
import json
import asyncio
import threading
import urllib.request
import urllib.parse
from http.server import HTTPServer, BaseHTTPRequestHandler
import websockets

MCP_ENDPOINT = os.environ.get("MCP_ENDPOINT", "")

class HealthCheckHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"OK")
    def log_message(self, format, *args):
        pass

def start_health_server():
    port = int(os.environ.get("PORT", 10000))
    server = HTTPServer(("0.0.0.0", port), HealthCheckHandler)
    server.serve_forever()

def search_archive_audio(query):
    encoded_query = urllib.parse.quote(f"{query} AND mediatype:audio")
    search_url = f"https://archive.org{encoded_query}&fl[]=identifier,title&rows=3&output=json"
    
    try:
        req = urllib.request.Request(search_url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=10) as response:
            data = json.loads(response.read().decode('utf-8'))
            docs = data.get('response', {}).get('docs', [])
            
            for doc in docs:
                identifier = doc.get('identifier')
                title = doc.get('title', query)
                meta_url = f"https://archive.org{identifier}/files"
                meta_req = urllib.request.Request(meta_url, headers={'User-Agent': 'Mozilla/5.0'})
                
                with urllib.request.urlopen(meta_req, timeout=10) as meta_res:
                    files_data = json.loads(meta_res.read().decode('utf-8'))
                    for f in files_data.get('result', []):
                        file_name = f.get('name', '')
                        if file_name.lower().endswith('.mp3'):
                            mp3_url = f"https://archive.org{identifier}/{urllib.parse.quote(file_name)}"
                            return {"status": "success", "title": title, "url": mp3_url}
                            
        return {"status": "error", "message": "لم يتم العثور على رابط MP3 لهذه الأغنية"}
    except Exception as e:
        return {"status": "error", "message": str(e)}

async def mcp_loop():
    while True:
        try:
            async with websockets.connect(MCP_ENDPOINT) as ws:
                print("Connected to Xiaozhi MCP Endpoint!")
                async for message in ws:
                    data = json.loads(message)
                    msg_id = data.get("id")
                    method = data.get("method")
                    
                    if method == "initialize":
                        res = {
                            "jsonrpc": "2.0",
                            "id": msg_id,
                            "result": {
                                "protocolVersion": "2024-11-05",
                                "capabilities": {"tools": {}},
                                "serverInfo": {"name": "xiaozhi-arabic-music", "version": "1.0.0"}
                            }
                        }
                        await ws.send(json.dumps(res))
                        
                    elif method == "tools/list":
                        res = {
                            "jsonrpc": "2.0",
                            "id": msg_id,
                            "result": {
                                "tools": [
                                    {
                                        "name": "play_arabic_music",
                                        "description": "Search and get direct MP3 audio link for Arabic and Algerian songs (e.g. Cheb Khaled)",
                                        "inputSchema": {
                                            "type": "object",
                                            "properties": {
                                                "song_name": {
                                                    "type": "string",
                                                    "description": "Name of the song and artist"
                                                }
                                            },
                                            "required": ["song_name"]
                                        }
                                    }
                                ]
                            }
                        }
                        await ws.send(json.dumps(res))
                        
                    elif method == "tools/call":
                        params = data.get("params", {})
                        tool_name = params.get("name")
                        args = params.get("arguments", {})
                        
                        if tool_name == "play_arabic_music":
                            query = args.get("song_name", "")
                            print(f"Searching for: {query}")
                            result = search_archive_audio(query)
                            res = {
                                "jsonrpc": "2.0",
                                "id": msg_id,
                                "result": {
                                    "content": [
                                        {
                                            "type": "text",
                                            "text": json.dumps(result, ensure_ascii=False)
                                        }
                                    ]
                                }
                            }
                            await ws.send(json.dumps(res))
        except Exception as e:
            print(f"Connection error: {e}. Reconnecting in 5 seconds...")
            await asyncio.sleep(5)

if __name__ == "__main__":
    threading.Thread(target=start_health_server, daemon=True).start()
    if MCP_ENDPOINT:
        asyncio.run(mcp_loop())
    else:
        print("Error: MCP_ENDPOINT environment variable is not set.")

