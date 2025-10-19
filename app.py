from flask import Flask, render_template, jsonify, request, session, send_file
from claude_manager import ClaudeGameMaster, ClaudeHintMaster, ClaudeScenarioGenerator
from game_logic import GameSession
from database import Database
from image_generator import ScenarioImageGenerator
from elevenlabs.client import ElevenLabs
from config import ELEVENLABS_API_KEY, SILICONFLOW_API_KEY, SECRET_KEY
import secrets
import json as json_module
import io

app = Flask(__name__)
# Use secret key from environment or config
app.secret_key = SECRET_KEY

# Initialize components
db = Database('game.db')
game_master = ClaudeGameMaster()
hint_master = ClaudeHintMaster()
scenario_generator = ClaudeScenarioGenerator()
image_generator = ScenarioImageGenerator(api_key=SILICONFLOW_API_KEY) if SILICONFLOW_API_KEY else None
elevenlabs_client = ElevenLabs(api_key=ELEVENLABS_API_KEY) if ELEVENLABS_API_KEY else None

# Routes
@app.route('/')
def index():
    """Serve the main game page"""
    return render_template('index.html')

@app.route('/api/scenarios')
def get_scenarios():
    """Get list of available scenarios"""
    language = request.args.get('language')
    scenarios = db.get_scenarios(language=language)
    return jsonify(scenarios)

@app.route('/api/scenarios/difficulty/<difficulty>')
def get_scenarios_by_difficulty(difficulty):
    """Get scenarios filtered by difficulty"""
    scenarios = db.get_scenarios_by_difficulty(difficulty)
    return jsonify(scenarios)

@app.route('/api/scenarios/random/<difficulty>')
def get_random_scenario(difficulty):
    """Get a random scenario by difficulty"""
    scenario = db.get_random_scenario_by_difficulty(difficulty)
    if scenario:
        return jsonify(scenario)
    return jsonify({'error': 'No scenarios found for this difficulty'}), 404

@app.route('/api/scenarios/generate', methods=['POST'])
def generate_scenario():
    """Generate a new AI scenario"""
    data = request.json
    difficulty = data.get('difficulty', 'medium')
    language = data.get('language', 'en')

    try:
        # Generate scenario using Claude
        ai_response = scenario_generator.generate_scenario(difficulty, language)

        # Parse JSON from response
        # Extract JSON from markdown code blocks if present
        if '```json' in ai_response:
            ai_response = ai_response.split('```json')[1].split('```')[0].strip()
        elif '```' in ai_response:
            ai_response = ai_response.split('```')[1].split('```')[0].strip()

        scenario_data = json_module.loads(ai_response)

        # Add to database
        scenario_id = db.add_ai_scenario(scenario_data, language)

        # Return the new scenario
        return jsonify({
            'id': scenario_id,
            **scenario_data,
            'is_ai_generated': True
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/game/start', methods=['POST'])
def start_game():
    """Start a new game session"""
    data = request.json
    scenario_id = data['scenario_id']
    scenario = db.get_scenario(scenario_id)

    # Generate image if not exists
    import sys
    print(f"DEBUG: Checking image for scenario {scenario_id}, current image_url: {scenario.get('image_url')}", file=sys.stderr, flush=True)
    if not scenario.get('image_url'):
        print(f"DEBUG: Starting image generation for scenario {scenario_id}", file=sys.stderr, flush=True)
        try:
            image_filename = image_generator.generate_image(
                scenario['title'],
                scenario['surface_story'],
                scenario_id
            )
            print(f"DEBUG: Image generation returned: {image_filename}", file=sys.stderr, flush=True)
            if image_filename:
                image_url = f'/static/scenario_images/{image_filename}'
                db.update_scenario_image(scenario_id, image_url)
                scenario['image_url'] = image_url
                print(f"DEBUG: Image URL set to: {image_url}", file=sys.stderr, flush=True)
        except Exception as e:
            print(f"ERROR: Failed to generate image: {e}", file=sys.stderr, flush=True)
            import traceback
            traceback.print_exc()
            scenario['image_url'] = None

    # Create game session
    session_id = secrets.token_hex(8)
    session['game_id'] = session_id

    game = GameSession(session_id, scenario)
    game.save()

    return jsonify({
        'session_id': session_id,
        'scenario': {
            'title': scenario['title'],
            'surface_story': scenario['surface_story'],
            'difficulty': scenario['difficulty'],
            'image_url': scenario.get('image_url')
        }
    })

@app.route('/api/game/question', methods=['POST'])
def ask_question():
    """Process a yes/no question"""
    data = request.json
    question = data['question']
    session_id = session.get('game_id')

    if not session_id:
        return jsonify({'error': 'No active game session'}), 400

    # Get game state
    game = GameSession.load(session_id)

    if not game:
        return jsonify({'error': 'Game session not found'}), 404

    # Get answer from Claude
    answer = game_master.answer_question(
        scenario=game.scenario,
        question=question,
        history=game.question_history
    )

    # Update game state
    game.add_question(question, answer)
    game.save()

    return jsonify({
        'answer': answer,
        'questions_asked': len(game.question_history),
        'current_score': game.calculate_score()
    })

@app.route('/api/game/hint', methods=['POST'])
def get_hint():
    """Get a hint from the AI"""
    session_id = session.get('game_id')

    if not session_id:
        return jsonify({'error': 'No active game session'}), 400

    game = GameSession.load(session_id)

    if not game:
        return jsonify({'error': 'Game session not found'}), 404

    hint = hint_master.generate_hint(
        scenario=game.scenario,
        questions_asked=game.question_history,
        hints_used=len(game.hints_used)
    )

    game.add_hint(hint)
    game.save()

    return jsonify({
        'hint': hint,
        'hints_used': len(game.hints_used),
        'current_score': game.calculate_score()
    })

@app.route('/api/game/solve', methods=['POST'])
def submit_solution():
    """Check if player's solution is correct"""
    data = request.json
    solution = data['solution']
    session_id = session.get('game_id')

    if not session_id:
        return jsonify({'error': 'No active game session'}), 400

    game = GameSession.load(session_id)

    if not game:
        return jsonify({'error': 'Game session not found'}), 404

    # Check solution with Claude
    is_correct, feedback = game_master.validate_solution(
        scenario=game.scenario,
        player_solution=solution
    )

    if is_correct:
        game.mark_solved()
        final_score = game.calculate_score()
        performance = game.get_performance_rating()

        # Save game result to database
        db.save_game_result(
            session_id=session_id,
            scenario_id=game.scenario['id'],
            final_score=final_score,
            solved=True,
            questions_asked=len(game.question_history),
            hints_used=len(game.hints_used),
            play_time=game.get_play_time(),
            performance_rating=performance['rating']
        )

        return jsonify({
            'correct': is_correct,
            'feedback': feedback,
            'actual_solution': game.scenario['full_story'],
            'final_score': final_score,
            'performance': performance,
            'scenario_id': game.scenario['id'],
            'stats': {
                'questions': len(game.question_history),
                'hints': len(game.hints_used),
                'time': round(game.get_play_time() / 60, 1)
            }
        })

    return jsonify({
        'correct': is_correct,
        'feedback': feedback,
        'actual_solution': None,
        'final_score': None,
        'scenario_id': game.scenario['id'],
        'show_rating': False  # Can be enabled if user wants to rate after wrong attempts
    })

@app.route('/api/game/reveal', methods=['POST'])
def reveal_answer():
    """Reveal the answer directly"""
    session_id = session.get('game_id')

    if not session_id:
        return jsonify({'error': 'No active game session'}), 400

    game = GameSession.load(session_id)

    if not game:
        return jsonify({'error': 'Game session not found'}), 404

    return jsonify({
        'actual_solution': game.scenario['full_story'],
        'scenario_id': game.scenario['id']
    })

@app.route('/api/scenarios/<int:scenario_id>/rate', methods=['POST'])
def rate_scenario(scenario_id):
    """Submit a rating for a scenario"""
    data = request.json
    rating = data.get('rating')

    if not rating or rating < 1 or rating > 5:
        return jsonify({'error': 'Rating must be between 1 and 5'}), 400

    db.add_scenario_rating(scenario_id, rating)
    average_rating = db.get_scenario_average_rating(scenario_id)

    return jsonify({
        'success': True,
        'average_rating': average_rating['average'],
        'total_ratings': average_rating['count']
    })

@app.route('/api/voice/transcribe', methods=['POST'])
def transcribe_audio():
    """Transcribe audio using OpenAI Whisper API"""
    from config import OPENAI_API_KEY
    import requests

    if not OPENAI_API_KEY or OPENAI_API_KEY == 'your-openai-api-key-here':
        return jsonify({'error': 'OpenAI API key not configured'}), 500

    if 'audio' not in request.files:
        return jsonify({'error': 'No audio file provided'}), 400

    audio_file = request.files['audio']

    try:
        # Send to OpenAI Whisper API
        files = {
            'file': ('audio.webm', audio_file.stream, 'audio/webm'),
            'model': (None, 'whisper-1'),
        }

        response = requests.post(
            'https://api.openai.com/v1/audio/transcriptions',
            headers={
                'Authorization': f'Bearer {OPENAI_API_KEY}'
            },
            files=files
        )

        if response.status_code != 200:
            error_msg = f"Whisper API error: {response.status_code} - {response.text}"
            print(f"ERROR: {error_msg}", file=sys.stderr, flush=True)
            return jsonify({'error': 'Transcription failed'}), 500

        result = response.json()
        return jsonify({'text': result.get('text', '')})

    except Exception as e:
        print(f"Transcription Error: {e}", file=sys.stderr, flush=True)
        return jsonify({'error': str(e)}), 500

@app.route('/api/tts/generate', methods=['POST'])
def generate_tts():
    """Generate text-to-speech audio for story text using ElevenLabs"""
    data = request.json
    text = data.get('text')

    if not text:
        return jsonify({'error': 'No text provided'}), 400

    if not elevenlabs_client:
        return jsonify({'error': 'ElevenLabs API key not configured'}), 500

    try:
        # Generate audio using ElevenLabs
        audio = elevenlabs_client.text_to_speech.convert(
            text=text,
            voice_id="NOpBlnGInO9m6vDvFkFC",  # George voice
            model_id="eleven_multilingual_v2",
            output_format="mp3_44100_128",
        )

        # Convert generator to bytes
        audio_bytes = b''.join(audio)

        # Create BytesIO object to serve the audio
        audio_io = io.BytesIO(audio_bytes)
        audio_io.seek(0)

        return send_file(
            audio_io,
            mimetype='audio/mpeg',
            as_attachment=False,
            download_name='story.mp3'
        )
    except Exception as e:
        print(f"TTS Error: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/voice/config', methods=['GET'])
def get_voice_config():
    """Create ephemeral token for voice mode"""
    from config import OPENAI_API_KEY
    import requests

    if not OPENAI_API_KEY or OPENAI_API_KEY == 'your-openai-api-key-here':
        return jsonify({'error': 'OpenAI API key not configured'}), 500

    # Get current game session to pass scenario context
    session_id = session.get('game_id')
    game = GameSession.load(session_id) if session_id else None

    if not game or not game.scenario:
        return jsonify({'error': 'No active game session'}), 400

    scenario = game.scenario

    # Build instructions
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

Remember: ONLY respond with "Yes", "No", or "Irrelevant" - absolutely nothing else!"""

    # Create ephemeral session token
    try:
        import sys
        print(f"DEBUG: Creating ephemeral session for game session {session_id}", file=sys.stderr, flush=True)

        response = requests.post(
            'https://api.openai.com/v1/realtime/sessions',
            headers={
                'Authorization': f'Bearer {OPENAI_API_KEY}',
                'Content-Type': 'application/json',
            },
            json={
                'model': 'gpt-4o-realtime-preview-2024-12-17',
                'voice': 'alloy',
                'instructions': instructions,
                'input_audio_format': 'pcm16',
                'output_audio_format': 'pcm16',
                'input_audio_transcription': {
                    'model': 'whisper-1'
                },
                'turn_detection': {
                    'type': 'server_vad',
                    'threshold': 0.5,
                    'prefix_padding_ms': 300,
                    'silence_duration_ms': 500
                },
                'temperature': 0.6,
                'max_response_output_tokens': 50
            }
        )

        print(f"DEBUG: OpenAI response status: {response.status_code}", file=sys.stderr, flush=True)

        if response.status_code != 200:
            error_msg = f"OpenAI API error: {response.status_code} - {response.text}"
            print(f"ERROR: {error_msg}", file=sys.stderr, flush=True)
            return jsonify({'error': 'Failed to create voice session'}), 500

        session_data = response.json()
        print(f"DEBUG: Session created successfully", file=sys.stderr, flush=True)
        print(f"DEBUG: Session data keys: {list(session_data.keys())}", file=sys.stderr, flush=True)

        # Extract client secret
        client_secret_data = session_data.get('client_secret', {})
        if isinstance(client_secret_data, dict):
            client_secret = client_secret_data.get('value')
        else:
            client_secret = client_secret_data

        return jsonify({
            'client_secret': client_secret,
            'session_id': session_data.get('id'),
            'ws_url': session_data.get('url'),  # Check if URL is provided
            'full_response': session_data  # Debug: see all fields
        })

    except Exception as e:
        import traceback
        error_trace = traceback.format_exc()
        print(f"ERROR creating ephemeral session: {e}", file=sys.stderr, flush=True)
        print(f"Traceback: {error_trace}", file=sys.stderr, flush=True)
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True, port=5001)
