"""
WebSocket handler for OpenAI Realtime API voice conversation mode
Manages bidirectional audio streaming and game context integration

NOTE: This module imports game_logic which uses in-memory storage.
For voice mode to work, both Flask app and voice server must run in the same process,
OR we need to use a shared storage (database, Redis, etc.) for game sessions.

CURRENT WORKAROUND: Running as separate process won't have access to Flask's game sessions.
Better approach: Use Flask-SocketIO or run both in same process.
"""

import asyncio
import websockets
import json
import base64
import os
from dotenv import load_dotenv

load_dotenv()

# Import after load_dotenv
import sys
# Make sure we can import from the same directory
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from game_logic import GameSession, game_sessions

class VoiceGameHandler:
    """Handles voice conversation for turtle soup game using OpenAI Realtime API"""

    def __init__(self, openai_api_key: str):
        self.openai_api_key = openai_api_key
        self.openai_ws_url = "wss://api.openai.com/v1/realtime?model=gpt-4o-realtime-preview-2024-12-17"

    async def handle_client(self, websocket):
        """Handle a client WebSocket connection"""
        path = websocket.request.path if hasattr(websocket, 'request') else websocket.path
        print(f"\n[VOICE] Client connected from path: {path}")

        # Extract session_id from path (e.g., /voice/game/SESSION_ID)
        session_id = path.split('/')[-1] if '/' in path else None
        print(f"[VOICE] Extracted session_id: {session_id}")

        if not session_id:
            print(f"[VOICE] ERROR: No session ID in path")
            await websocket.send(json.dumps({
                'type': 'error',
                'error': 'No session ID provided'
            }))
            await websocket.close()
            return

        # Load game session
        print(f"[VOICE] Attempting to load game session: {session_id}")
        game = GameSession.load(session_id)
        if not game:
            print(f"[VOICE] ERROR: Game session not found: {session_id}")
            print(f"[VOICE] Available sessions in memory: {list(game_sessions.keys())}")

            # Try to list session files
            import os
            sessions_dir = os.path.join(os.path.dirname(__file__), 'sessions')
            if os.path.exists(sessions_dir):
                files = os.listdir(sessions_dir)
                print(f"[VOICE] Session files on disk: {files}")

            await websocket.send(json.dumps({
                'type': 'error',
                'error': 'Game session not found'
            }))
            await websocket.close()
            return

        print(f"[VOICE] Successfully loaded game session: {session_id}")

        # Connect to OpenAI Realtime API
        headers = {
            "Authorization": f"Bearer {self.openai_api_key}",
            "OpenAI-Beta": "realtime=v1"
        }

        try:
            async with websockets.connect(
                self.openai_ws_url,
                additional_headers=headers
            ) as openai_ws:
                print("Connected to OpenAI Realtime API")

                # Configure the session with game master context
                await self._configure_session(openai_ws, game)

                # Handle bidirectional communication
                await asyncio.gather(
                    self._client_to_openai(websocket, openai_ws),
                    self._openai_to_client(openai_ws, websocket, game, session_id)
                )

        except Exception as e:
            print(f"Error in voice handler: {e}")
            await websocket.send(json.dumps({
                'type': 'error',
                'error': str(e)
            }))
        finally:
            print("Client disconnected")

    async def _configure_session(self, openai_ws, game):
        """Configure OpenAI session with strict game master instructions"""

        # Build the system instructions for the game master
        scenario = game.scenario
        instructions = f"""You are the Game Master for a Situation X puzzle game (lateral thinking puzzles). You are having a voice conversation with the player.

SCENARIO: {scenario['title']}
SURFACE STORY (what player sees): {scenario['surface_story']}

THE TRUTH (what really happened): {scenario['full_story']}

KEY FACTS: {', '.join(scenario.get('key_facts', []))}

CRITICAL RULES - YOU MUST FOLLOW THESE EXACTLY:
1. You may ONLY respond with ONE of these exact words: "Yes", "No", or "Irrelevant"
2. NEVER add explanations, hints, or additional words
3. Answer "Yes" if the statement/question is true according to the full story
4. Answer "No" if the statement/question is false according to the full story
5. Answer "Irrelevant" if the question doesn't help solve the puzzle or isn't related to the story
6. Do NOT reveal the solution unless the player explicitly says "reveal the answer" or "I give up"
7. Be consistent with your previous answers
8. ONE WORD ONLY - Nothing else!

Examples:
Player: "Was someone murdered?"
You: "No"

Player: "Was it an accident?"
You: "Yes"

Player: "What color was the car?"
You: "Irrelevant"

Remember: ONLY respond with "Yes", "No", or "Irrelevant" - absolutely nothing else!

Previous questions asked: {len(game.question_history)}
Hints used: {len(game.hints_used)}"""

        # Send session configuration
        config = {
            "type": "session.update",
            "session": {
                "modalities": ["text", "audio"],
                "instructions": instructions,
                "voice": "alloy",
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
                "temperature": 0.3,
                "max_response_output_tokens": 50
            }
        }

        await openai_ws.send(json.dumps(config))
        print("[VOICE] ✅ Session configured with strict yes/no/irrelevant rules")

    async def _client_to_openai(self, client_ws, openai_ws):
        """Forward messages from client to OpenAI"""
        try:
            async for message in client_ws:
                # Client sends audio data or events
                if isinstance(message, bytes):
                    # Binary audio data - encode as base64 and send to OpenAI
                    audio_base64 = base64.b64encode(message).decode('utf-8')
                    event = {
                        "type": "input_audio_buffer.append",
                        "audio": audio_base64
                    }
                    await openai_ws.send(json.dumps(event))
                else:
                    # JSON event from client
                    await openai_ws.send(message)
        except websockets.exceptions.ConnectionClosed:
            print("Client connection closed")
        except Exception as e:
            print(f"Error in client_to_openai: {e}")

    async def _openai_to_client(self, openai_ws, client_ws, game, session_id):
        """Forward messages from OpenAI to client and track game state"""
        try:
            async for message in openai_ws:
                event = json.loads(message)
                event_type = event.get('type')

                # Track transcriptions for question history
                if event_type == 'conversation.item.input_audio_transcription.completed':
                    transcript = event.get('transcript', '')
                    if transcript:
                        # This is a player question - we'll track it
                        # Store temporarily until we get the response
                        pass

                # Track AI responses for question history
                elif event_type == 'response.audio_transcript.done':
                    transcript = event.get('transcript', '')
                    if transcript:
                        # This is the AI's answer - save to game history
                        # We can extract question/answer pairs
                        pass

                # Update game state when conversation items are created
                elif event_type == 'conversation.item.created':
                    item = event.get('item', {})
                    role = item.get('role')

                    # Track user questions
                    if role == 'user':
                        content = item.get('content', [])
                        for c in content:
                            if c.get('type') == 'input_audio' and 'transcript' in c:
                                question = c['transcript']
                                # Will be paired with response later

                    # Track assistant responses
                    elif role == 'assistant':
                        content = item.get('content', [])
                        for c in content:
                            if c.get('type') == 'audio' and 'transcript' in c:
                                answer = c['transcript']
                                # Save to game history
                                game.add_question("Voice question", answer)
                                game.save()

                # Forward all events to client
                await client_ws.send(message)

        except websockets.exceptions.ConnectionClosed:
            print("OpenAI connection closed")
        except Exception as e:
            print(f"Error in openai_to_client: {e}")


async def start_voice_server(port=8765):
    """Start the WebSocket server for voice connections"""
    openai_api_key = os.getenv('OPENAI_API_KEY')
    if not openai_api_key:
        print("ERROR: OPENAI_API_KEY not found in environment variables!")
        raise ValueError("OPENAI_API_KEY not found in environment variables")

    handler = VoiceGameHandler(openai_api_key)

    print(f"\n{'='*60}")
    print(f"Voice WebSocket Server Starting...")
    print(f"Listening on: ws://localhost:{port}")
    print(f"Waiting for connections...")
    print(f"{'='*60}\n")

    async with websockets.serve(handler.handle_client, "localhost", port):
        await asyncio.Future()  # Run forever


if __name__ == "__main__":
    asyncio.run(start_voice_server())
