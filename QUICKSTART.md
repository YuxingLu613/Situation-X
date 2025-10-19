# 🚀 Quick Start Guide

Get your Turtle Soup Game running in 3 simple steps!

## Prerequisites
- Python 3.7+
- Claude API key (already configured in .env)

## Option 1: Using the Run Script (Easiest)

```bash
./run.sh
```

That's it! The script will:
- ✅ Create virtual environment if needed
- ✅ Install all dependencies
- ✅ Start the server on http://localhost:5001

## Option 2: Manual Setup

```bash
# 1. Create and activate virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the application
python app.py
```

## Open Your Browser

Navigate to: **http://localhost:5001**

## How to Play

1. **Choose a Mystery** - Select one of the 5 puzzle scenarios
2. **Ask Questions** - Type yes/no questions to gather clues
3. **Get Hints** - Stuck? Request hints (costs 50 points)
4. **Solve the Puzzle** - Submit your solution when ready
5. **Earn Points** - Higher scores for fewer questions and faster times!

## Troubleshooting

### Port Already in Use
Edit `app.py` line 155 and change `port=5001` to another port like `5002`

### API Key Issues
Make sure your Claude API key is set in the `.env` file:
```
CLAUDE_API_KEY=your-api-key-here
```

### Database Issues
Delete `game.db` and restart the application to reset everything

## Game Features

- 🎮 5 Classic Turtle Soup Puzzles
- 🤖 AI Game Master (Claude Haiku 3.5)
- 💡 Intelligent Hint System
- 📊 Dynamic Scoring
- ⏱️ Real-time Timer
- 🎨 Beautiful Web Interface

## Need Help?

Check the full [README.md](README.md) for detailed documentation.

---

**Have fun solving mysteries! 🐢🍲**
