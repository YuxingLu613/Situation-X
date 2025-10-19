import json
import time
from datetime import datetime

# Simple in-memory storage for game sessions (for demo purposes)
game_sessions = {}

class GameSession:
    def __init__(self, session_id, scenario):
        self.session_id = session_id
        self.scenario = scenario
        self.question_history = []
        self.hints_used = []
        self.start_time = time.time()
        self.solved = False
        self.end_time = None

    def add_question(self, question, answer):
        self.question_history.append({
            'question': question,
            'answer': answer,
            'timestamp': datetime.now().isoformat()
        })

    def add_hint(self, hint):
        self.hints_used.append({
            'hint': hint,
            'timestamp': datetime.now().isoformat()
        })

    def mark_solved(self):
        self.solved = True
        self.end_time = time.time()

    def get_play_time(self):
        """Get the total play time in seconds"""
        if self.end_time:
            return self.end_time - self.start_time
        return time.time() - self.start_time

    def calculate_score(self):
        """
        Enhanced scoring system:
        - Base score varies by difficulty
        - Efficiency bonus for fewer questions
        - Time bonus with diminishing returns
        - Hint penalty scales with difficulty
        - Performance rating (S, A, B, C, D)
        """
        difficulty = self.scenario.get('difficulty', 'medium')

        # Base scores by difficulty
        base_scores = {
            'easy': 500,
            'medium': 1000,
            'hard': 2000
        }
        base_score = base_scores.get(difficulty, 1000)

        # Question penalty (diminishing - first questions penalized less)
        questions = len(self.question_history)
        if questions <= 5:
            question_penalty = questions * 5
        elif questions <= 15:
            question_penalty = 25 + (questions - 5) * 10
        else:
            question_penalty = 125 + (questions - 15) * 20

        # Hint penalty (scales with difficulty)
        hint_multipliers = {'easy': 30, 'medium': 50, 'hard': 80}
        hint_penalty = len(self.hints_used) * hint_multipliers.get(difficulty, 50)

        # Time bonus (if solved)
        time_bonus = 0
        if self.solved and self.end_time:
            solve_time = self.end_time - self.start_time
            minutes = solve_time / 60

            # Time thresholds by difficulty
            time_thresholds = {
                'easy': 5,
                'medium': 10,
                'hard': 20
            }
            threshold = time_thresholds.get(difficulty, 10)

            if minutes < threshold:
                # Exponential decay for time bonus
                time_bonus = int(base_score * 0.5 * (1 - minutes / threshold))

        # Efficiency bonus (solved with few questions)
        efficiency_bonus = 0
        if self.solved:
            if questions <= 5:
                efficiency_bonus = int(base_score * 0.3)
            elif questions <= 10:
                efficiency_bonus = int(base_score * 0.15)
            elif questions <= 15:
                efficiency_bonus = int(base_score * 0.05)

        final_score = base_score - question_penalty - hint_penalty + time_bonus + efficiency_bonus
        final_score = max(final_score, 0)  # Never go below 0

        return int(final_score)

    def get_performance_rating(self):
        """
        Calculate performance rating based on score and metrics
        Returns: dict with rating (S/A/B/C/D) and description
        """
        if not self.solved:
            return {'rating': 'F', 'description': 'Puzzle not solved', 'color': '#6b7280'}

        score = self.calculate_score()
        difficulty = self.scenario.get('difficulty', 'medium')
        questions = len(self.question_history)
        hints = len(self.hints_used)

        # Rating thresholds (score-based with quality modifiers)
        base_scores = {'easy': 500, 'medium': 1000, 'hard': 2000}
        base = base_scores.get(difficulty, 1000)

        score_percentage = (score / base) * 100

        # Determine rating
        if score_percentage >= 120 and hints == 0 and questions <= 10:
            return {
                'rating': 'S',
                'description': 'Perfect! Master Detective',
                'color': '#ffd700'
            }
        elif score_percentage >= 100:
            return {
                'rating': 'A',
                'description': 'Excellent! Sharp Mind',
                'color': '#22c55e'
            }
        elif score_percentage >= 75:
            return {
                'rating': 'B',
                'description': 'Good! Well Done',
                'color': '#3b82f6'
            }
        elif score_percentage >= 50:
            return {
                'rating': 'C',
                'description': 'Fair! Keep Practicing',
                'color': '#f59e0b'
            }
        else:
            return {
                'rating': 'D',
                'description': 'Needs Improvement',
                'color': '#ef4444'
            }

    def save(self):
        """Save session to in-memory storage"""
        game_sessions[self.session_id] = self

    @classmethod
    def load(cls, session_id):
        """Load session from in-memory storage"""
        return game_sessions.get(session_id)

    def to_dict(self):
        """Convert session to dictionary for JSON serialization"""
        return {
            'session_id': self.session_id,
            'scenario': self.scenario,
            'question_history': self.question_history,
            'hints_used': self.hints_used,
            'start_time': self.start_time,
            'solved': self.solved,
            'end_time': self.end_time
        }
