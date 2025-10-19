import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Claude API Configuration
CLAUDE_API_KEY = os.getenv('CLAUDE_API_KEY', 'your-api-key-here')

# DeepSeek API Configuration
DEEPSEEK_API_KEY = os.getenv('DEEPSEEK_API_KEY', 'your-deepseek-api-key-here')

# OpenAI API Configuration (for voice mode)
OPENAI_API_KEY = os.getenv('OPENAI_API_KEY', 'your-openai-api-key-here')

# ElevenLabs API Configuration (for TTS)
ELEVENLABS_API_KEY = os.getenv('ELEVENLABS_API_KEY', 'your-elevenlabs-api-key-here')

# Silicon Flow API Configuration (for image generation)
SILICONFLOW_API_KEY = os.getenv('SILICONFLOW_API_KEY', 'your-siliconflow-api-key-here')

# Flask Configuration
SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')
DEBUG = os.getenv('DEBUG', 'True').lower() == 'true'

# Database Configuration
DATABASE_PATH = 'game.db'

# Game Configuration
MAX_QUESTIONS_PER_GAME = 100
MAX_HINTS_PER_GAME = 3
SESSION_TIMEOUT_MINUTES = 30

# Scoring Configuration
POINTS_BASE = 1000
POINTS_PER_QUESTION = 10
POINTS_PER_HINT = 50
TIME_BONUS_THRESHOLD = 300  # 5 minutes in seconds
