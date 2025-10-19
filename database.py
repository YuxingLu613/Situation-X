import sqlite3
import json
import os
import random

class Database:
    def __init__(self, db_path='game.db'):
        self.db_path = db_path
        self.init_db()
        self.load_scenarios()

    def init_db(self):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Create tables
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS scenarios (
                id INTEGER PRIMARY KEY,
                title TEXT NOT NULL,
                category TEXT,
                difficulty TEXT,
                surface_story TEXT,
                full_story TEXT,
                key_facts TEXT,
                hints TEXT,
                is_ai_generated BOOLEAN DEFAULT 0,
                language TEXT DEFAULT 'en',
                image_url TEXT
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS game_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT,
                scenario_id INTEGER,
                final_score INTEGER,
                solved BOOLEAN,
                questions_asked INTEGER,
                hints_used INTEGER,
                play_time REAL,
                performance_rating TEXT,
                user_rating INTEGER,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS scenario_ratings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                scenario_id INTEGER,
                rating INTEGER,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (scenario_id) REFERENCES scenarios (id)
            )
        ''')

        conn.commit()
        conn.close()

    def load_scenarios(self):
        """Load initial scenarios from JSON files"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Check if scenarios already loaded
        cursor.execute("SELECT COUNT(*) FROM scenarios")
        if cursor.fetchone()[0] > 0:
            conn.close()
            return

        # Load from both English and Chinese JSON files
        json_files = [
            ('data/scenarios.json', 'en'),
            ('data/scenarios_chinese.json', 'zh')
        ]

        for json_path, language in json_files:
            if not os.path.exists(json_path):
                continue

            with open(json_path, 'r', encoding='utf-8') as f:
                scenarios = json.load(f)

            for scenario in scenarios:
                cursor.execute('''
                    INSERT INTO scenarios
                    (title, category, difficulty, surface_story, full_story, key_facts, hints, is_ai_generated, language)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    scenario['title'],
                    scenario['category'],
                    scenario['difficulty'],
                    scenario['surface_story'],
                    scenario['full_story'],
                    json.dumps(scenario['key_facts'], ensure_ascii=False),
                    json.dumps(scenario.get('hints', []), ensure_ascii=False),
                    0,  # Not AI generated
                    language
                ))

        conn.commit()
        conn.close()

    def get_scenarios(self, language=None):
        """Get all available scenarios (without solutions)"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        if language:
            cursor.execute('''
                SELECT id, title, category, difficulty, surface_story, is_ai_generated, image_url
                FROM scenarios
                WHERE language = ?
            ''', (language,))
        else:
            cursor.execute('''
                SELECT id, title, category, difficulty, surface_story, is_ai_generated, image_url
                FROM scenarios
            ''')

        scenarios = []
        for row in cursor.fetchall():
            scenario_id = row[0]
            rating_data = self.get_scenario_average_rating(scenario_id)

            scenarios.append({
                'id': scenario_id,
                'title': row[1],
                'category': row[2],
                'difficulty': row[3],
                'surface_story': row[4],
                'is_ai_generated': bool(row[5]),
                'image_url': row[6],
                'average_rating': rating_data['average'],
                'rating_count': rating_data['count']
            })

        conn.close()
        return scenarios

    def get_scenario(self, scenario_id):
        """Get full scenario details"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('''
            SELECT * FROM scenarios WHERE id = ?
        ''', (scenario_id,))

        row = cursor.fetchone()
        conn.close()

        if row:
            return {
                'id': row[0],
                'title': row[1],
                'category': row[2],
                'difficulty': row[3],
                'surface_story': row[4],
                'full_story': row[5],
                'key_facts': json.loads(row[6]),
                'hints': json.loads(row[7]),
                'is_ai_generated': bool(row[8]),
                'language': row[9],
                'image_url': row[10] if len(row) > 10 else None
            }
        return None

    def get_random_scenario_by_difficulty(self, difficulty):
        """Get a random scenario by difficulty level"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('''
            SELECT id, title, category, difficulty, surface_story
            FROM scenarios
            WHERE difficulty = ?
        ''', (difficulty,))

        scenarios = []
        for row in cursor.fetchall():
            scenarios.append({
                'id': row[0],
                'title': row[1],
                'category': row[2],
                'difficulty': row[3],
                'surface_story': row[4]
            })

        conn.close()

        if scenarios:
            return random.choice(scenarios)
        return None

    def get_scenarios_by_difficulty(self, difficulty):
        """Get all scenarios for a specific difficulty level"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('''
            SELECT id, title, category, difficulty, surface_story
            FROM scenarios
            WHERE difficulty = ?
        ''', (difficulty,))

        scenarios = []
        for row in cursor.fetchall():
            scenarios.append({
                'id': row[0],
                'title': row[1],
                'category': row[2],
                'difficulty': row[3],
                'surface_story': row[4]
            })

        conn.close()
        return scenarios

    def add_ai_scenario(self, scenario_data, language='en'):
        """Add an AI-generated scenario to the database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('''
            INSERT INTO scenarios
            (title, category, difficulty, surface_story, full_story, key_facts, hints, is_ai_generated, language)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            scenario_data['title'],
            scenario_data['category'],
            scenario_data['difficulty'],
            scenario_data['surface_story'],
            scenario_data['full_story'],
            json.dumps(scenario_data['key_facts'], ensure_ascii=False),
            json.dumps(scenario_data.get('hints', []), ensure_ascii=False),
            1,  # AI generated
            language
        ))

        scenario_id = cursor.lastrowid
        conn.commit()
        conn.close()

        return scenario_id

    def save_game_result(self, session_id, scenario_id, final_score, solved, questions_asked, hints_used, play_time, performance_rating=''):
        """Save game result to database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('''
            INSERT INTO game_results
            (session_id, scenario_id, final_score, solved, questions_asked, hints_used, play_time, performance_rating)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (session_id, scenario_id, final_score, solved, questions_asked, hints_used, play_time, performance_rating))

        conn.commit()
        conn.close()

    def add_scenario_rating(self, scenario_id, rating):
        """Add a user rating for a scenario"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('''
            INSERT INTO scenario_ratings (scenario_id, rating)
            VALUES (?, ?)
        ''', (scenario_id, rating))

        conn.commit()
        conn.close()

    def get_scenario_average_rating(self, scenario_id):
        """Get average rating for a scenario"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('''
            SELECT AVG(rating), COUNT(rating)
            FROM scenario_ratings
            WHERE scenario_id = ?
        ''', (scenario_id,))

        row = cursor.fetchone()
        conn.close()

        if row and row[1] > 0:
            return {
                'average': round(row[0], 1),
                'count': row[1]
            }
        return {'average': 0, 'count': 0}

    def update_scenario_image(self, scenario_id, image_url):
        """Update image URL for a scenario"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('''
            UPDATE scenarios
            SET image_url = ?
            WHERE id = ?
        ''', (image_url, scenario_id))

        conn.commit()
        conn.close()
