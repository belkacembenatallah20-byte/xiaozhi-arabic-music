import asyncio
import json
import os
import websockets
import yt_dlp
from aiohttp import web

MCP_ENDPOINT = os.environ.get("MCP_ENDPOINT", "")

def search_youtube_audio(query):
    ydl_opts = {
        'format': 'bestaudio/best',
        'noplaylist': True,
        'quiet': True,
        'default_search': 'ytsearch1',
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(query, download=False)
        if 'entries' in info and len(info['entries']) > 0:
            video = info['entries'][0]
            return {
                "title": video.get("title", "Unknown"),
                "url": video.get("url", "")
            }
    return None

async def handle_mcp_messages(ws):
    async for message in ws:
        data = json.loads(message)
        method = data.get("method")
        msg_id = data.get("id")

        if method == "initialize":
            response = {
                "jsonrpc": "2.0",
                "id": msg_id,
                "result": {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {"tools": {}},
                    "serverInfo": {"name": "arabic-music-server", "version": "1.0.0"}
                }
            }
            await ws.send(json.dumps(response))

        elif method == "tools/list":
            response = {
                "jsonrpc": "2.0",
                "id": msg_id,
                "result": {
                    "tools": [
                        {
                            "name": "play_arabic_music",
                            "description": "Search and get audio stream URL for Arabic or Algerian songs and nasheeds",
                            "inputSchema": {
                                "type": "object",
                                "properties": {
                                    "song_name": {
                                        "type": "string",
                                        "description": "Name of the song, nasheed, or artist"
                                    }
                                },
                                "required": ["song_name"]
                            }
                        }
                    ]
                }
            }
            await ws.send(json.dumps(response))

        elif method == "tools/call":
            tool_name = data.get("params", {}).get("name")
            args = data.get("params", {}).get("arguments", {})
            if tool_name == "play_arabic_music":
                song = args.get("song_name", "")
                result = await asyncio.to_thread(search_youtube_audio, song)
                text_res = f"Found: {result['title']} | URL: {result['url']}" if result else "Song not found."
                response = {
                    "jsonrpc": "2.0",
                    "id": msg_id,
                    "result": {
                        "content": [{"type": "text", "text": text_res}]
                    }
                }
                await ws.send(json.dumps(response))

async def connect_xiaozhi():
    while True:
        if not MCP_ENDPOINT:
            await asyncio.sleep(10)
            continue
        try:
            async with websockets.connect(MCP_ENDPOINT) as ws:
                await handle_mcp_messages(ws)
        except Exception:
            await asyncio.sleep(5)

async def health_check(request):
    return web.Response(text="Xiaozhi Arabic Music MCP Server is running!")

async def main():
    app = web.Application()
    app.router.add_get('/', health_check)
    runner = web.AppRunner(app)
    await runner.setup()
    port = int(os.environ.get("PORT", 10000))
    site = web.TCPSite(runner, '0.0.0.0', port)
    await site.start()
    await connect_xiaozhi()

if __name__ == "__main__":
    asyncio.run(main())
