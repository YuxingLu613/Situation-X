"""WebSocket proxy for OpenAI Realtime API"""

import asyncio
import websockets
import json
from config import OPENAI_API_KEY

class VoiceProxy:
    def __init__(self):
        self.openai_api_key = OPENAI_API_KEY

    async def proxy_connection(self, client_websocket, model, instructions):
        """Proxy WebSocket connection to OpenAI Realtime API"""

        # Connect to OpenAI with proper authentication headers
        openai_url = f"wss://api.openai.com/v1/realtime?model={model}"

        headers = {
            'Authorization': f'Bearer {self.openai_api_key}',
            'OpenAI-Beta': 'realtime=v1'
        }

        try:
            async with websockets.connect(openai_url, extra_headers=headers) as openai_ws:
                print(f"✅ Connected to OpenAI Realtime API")

                # Send initial session configuration
                await openai_ws.send(json.dumps({
                    "type": "session.update",
                    "session": {
                        "modalities": ["text", "audio"],
                        "voice": "alloy",
                        "instructions": instructions,
                        "input_audio_format": "pcm16",
                        "output_audio_format": "pcm16",
                        "input_audio_transcription": {
                            "model": "whisper-1"
                        },
                        "turn_detection": {
                            "type": "server_vad",
                            "threshold": 0.5,
                            "prefix_padding_ms": 300,
                            "silence_duration_ms": 500
                        },
                        "temperature": 0.6,
                        "max_response_output_tokens": 50
                    }
                }))

                # Create bidirectional relay
                async def client_to_openai():
                    """Forward messages from client to OpenAI"""
                    try:
                        async for message in client_websocket:
                            await openai_ws.send(message)
                    except websockets.exceptions.ConnectionClosed:
                        print("Client connection closed")

                async def openai_to_client():
                    """Forward messages from OpenAI to client"""
                    try:
                        async for message in openai_ws:
                            await client_websocket.send(message)
                    except websockets.exceptions.ConnectionClosed:
                        print("OpenAI connection closed")

                # Run both directions concurrently
                await asyncio.gather(
                    client_to_openai(),
                    openai_to_client()
                )

        except Exception as e:
            print(f"❌ Proxy error: {e}")
            await client_websocket.send(json.dumps({
                "type": "error",
                "error": {
                    "message": str(e),
                    "type": "proxy_error"
                }
            }))
