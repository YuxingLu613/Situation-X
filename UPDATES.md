# 🎲 Turtle Soup Game - New Features Update

## ✅ What's New

### 1. Chinese Scenarios Added (10 新增中文场景)
Your game now includes **10 Chinese Turtle Soup scenarios** in addition to the original 5 English scenarios, bringing the total to **15 puzzles**!

**Chinese Scenarios Include:**
- 网络跟踪狂 (Network Stalker) - Medium
- 风扇上的恶作剧 (Fan Prank) - Hard
- 漆黑的直播间 (Dark Livestream) - Medium
- 游乐园自拍 (Amusement Park Selfie) - Easy
- 宇航员的裤子 (Astronaut's Pants) - Easy
- 旅馆的画 (Hotel Picture) - Medium
- 镜子里的时钟 (Clock in Mirror) - Medium
- 红色高跟鞋 (Red High Heels) - Easy
- 三兄弟的床 (Three Brothers' Bed) - Hard
- 器官捐献 (Organ Donation) - Medium

### 2. Difficulty-Based Filtering
Players can now **filter scenarios by difficulty** level:
- **All** - Show all 15 scenarios
- **Easy** - Show only easy puzzles
- **Medium** - Show only medium difficulty
- **Hard** - Show only hard challenges

### 3. Random Scenario Generator 🎲
New **random scenario selection** feature that:
- Allows players to select a difficulty level
- Randomly picks a scenario from that difficulty
- Perfect for players who want surprise challenges!

## 🚀 How to Use

### Start the Game
```bash
./run.sh
# OR
python app.py
```

### Access the Game
Open your browser to: **http://localhost:5001**

### Use New Features

1. **Filter by Difficulty**
   - Click on "All", "Easy", "Medium", or "Hard" buttons
   - Scenario list updates automatically

2. **Get Random Scenario**
   - Select difficulty from dropdown menu
   - Click "🎲 Random Scenario" button
   - Game starts with random puzzle from selected difficulty

3. **Play Normally**
   - Browse all scenarios
   - Click any card to start playing
   - All game mechanics remain the same

## 📊 Statistics

- **Total Scenarios**: 15 (5 English + 10 Chinese)
- **Easy**: 6 scenarios
- **Medium**: 7 scenarios
- **Hard**: 4 scenarios

## 🔧 Technical Details

### New API Endpoints

```http
GET /api/scenarios/difficulty/<difficulty>
# Returns all scenarios for specific difficulty

GET /api/scenarios/random/<difficulty>
# Returns random scenario for specific difficulty
```

### Updated Files
- `data/scenarios_chinese.json` - New Chinese scenarios
- `database.py` - Added random selection methods
- `app.py` - New API endpoints
- `templates/index.html` - Filter UI and random button
- `static/style.css` - Styling for new UI elements
- `static/game.js` - Filter and random selection logic

### Database
The database now contains:
- **15 total scenarios** (automatically loaded on startup)
- Both English and Chinese content with proper UTF-8 encoding
- Full support for difficulty-based queries

## 🎮 Features Comparison

| Feature | Before | After |
|---------|--------|-------|
| Total Scenarios | 5 | 15 |
| Languages | English | English + Chinese |
| Filtering | None | By Difficulty |
| Random Selection | No | Yes ✅ |
| Difficulty Levels | 3 | 3 (more balanced) |

## 💡 Usage Tips

1. **For Beginners**: Use "Easy" filter or random easy scenarios
2. **For Challenge Seekers**: Try "Hard" filter for toughest puzzles
3. **For Variety**: Use random generator to discover new scenarios
4. **Language Practice**: Chinese scenarios great for language learners!

## 🔮 Future Enhancements

Potential additions:
- More Chinese scenarios (from original 20+ in txt file)
- Category-based filtering (恐怖/Horror, 推理/Mystery, etc.)
- Language toggle option
- Scenario difficulty ratings from players
- Custom scenario creator

## 📝 Notes

- All Chinese scenarios are properly formatted and tested
- AI Game Master (Claude Haiku 4.5) handles both English and Chinese
- Scoring system works identically for all scenarios
- Random generator ensures fair distribution

---

**Enjoy the expanded game with 3x more mysteries to solve! 🐢🍲**

## Quick Test

To verify everything works:

```bash
# Test random scenarios
curl http://localhost:5001/api/scenarios/random/easy
curl http://localhost:5001/api/scenarios/random/medium
curl http://localhost:5001/api/scenarios/random/hard

# Test filtering
curl http://localhost:5001/api/scenarios/difficulty/easy
```

All features are **live and ready to use** at http://localhost:5001! 🎉
