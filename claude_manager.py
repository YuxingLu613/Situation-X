from openai import OpenAI
from config import DEEPSEEK_API_KEY

class ClaudeGameMaster:
    def __init__(self):
        self.client = OpenAI(
            api_key=DEEPSEEK_API_KEY,
            base_url="https://api.deepseek.com"
        )

    def answer_question(self, scenario, question, history):
        """Answer yes/no questions about the scenario"""

        system_prompt = f"""You are a Game Master for a Situation X puzzle game.

Scenario (what the player sees): {scenario['surface_story']}

Full Story (the truth): {scenario['full_story']}

Key Facts: {', '.join(scenario['key_facts'])}

Previous questions and answers:
{self._format_history(history)}

Rules:
1. Answer ONLY with "Yes", "No", or "Irrelevant"
2. Be consistent with previous answers
3. Base answers strictly on the full story
4. "Irrelevant" means the question doesn't help solve the puzzle

Current question: {question}

Your answer:"""

        response = self.client.chat.completions.create(
            model="deepseek-chat",
            max_tokens=10,
            temperature=0.1,
            messages=[{"role": "system", "content": system_prompt}]
        )

        answer = response.choices[0].message.content.strip()

        # Ensure valid answer
        if answer not in ["Yes", "No", "Irrelevant"]:
            answer = "Irrelevant"

        return answer

    def validate_solution(self, scenario, player_solution):
        """Check if player's solution matches the actual story"""

        prompt = f"""Compare the player's solution to the actual story.

Actual story: {scenario['full_story']}
Key facts that must be present: {', '.join(scenario['key_facts'])}

Player's solution: {player_solution}

Evaluate if the player has correctly identified the main elements.
Be somewhat generous - they don't need exact wording, just the key concepts.

Respond in this format:
CORRECT: [Yes/No]
FEEDBACK: [One sentence of feedback]"""

        response = self.client.chat.completions.create(
            model="deepseek-chat",
            max_tokens=100,
            temperature=0.3,
            messages=[{"role": "system", "content": prompt}]
        )

        result = response.choices[0].message.content.strip()

        # Parse response
        is_correct = "CORRECT: Yes" in result
        feedback = result.split("FEEDBACK:")[-1].strip() if "FEEDBACK:" in result else "Good attempt!"

        return is_correct, feedback

    def _format_history(self, history):
        if not history:
            return "No questions asked yet."
        return "\n".join([f"Q: {q['question']} - A: {q['answer']}" for q in history[-5:]])


class ClaudeHintMaster:
    def __init__(self):
        self.client = OpenAI(
            api_key=DEEPSEEK_API_KEY,
            base_url="https://api.deepseek.com"
        )

    def generate_hint(self, scenario, questions_asked, hints_used):
        """Generate appropriate hint based on game state using DeepSeek"""

        hint_level = hints_used + 1

        prompt = f"""Generate a hint for this Situation X puzzle.

Surface story: {scenario['surface_story']}
Solution: {scenario['full_story']}

Questions asked so far: {self._summarize_questions(questions_asked)}

This is hint #{hint_level}.

Rules for hints:
- Hint 1: Very vague, just point them in a general direction
- Hint 2: More specific, highlight what they should focus on
- Hint 3: Direct hint that makes the solution clearer

Generate a {self._get_hint_description(hint_level)} hint.
Keep it to one sentence."""

        response = self.client.chat.completions.create(
            model="deepseek-chat",
            max_tokens=100,
            temperature=0.7,
            messages=[{"role": "system", "content": prompt}]
        )

        return response.choices[0].message.content.strip()

    def _summarize_questions(self, questions):
        if not questions:
            return "None yet"
        return "; ".join([q['question'] for q in questions[-3:]])

    def _get_hint_description(self, level):
        descriptions = {
            1: "very subtle",
            2: "moderately helpful",
            3: "quite direct"
        }
        return descriptions.get(level, "helpful")


class ClaudeScenarioGenerator:
    def __init__(self):
        self.client = OpenAI(
            api_key=DEEPSEEK_API_KEY,
            base_url="https://api.deepseek.com"
        )

    def generate_scenario(self, difficulty, language='en'):
        """Generate a new Situation X scenario using DeepSeek"""

        if language == 'zh':
            prompt = f"""创建一个新的情境X谜题（横向思维谜题）。

难度: {difficulty}
语言: 中文

要求:
1. 创建一个神秘的表面故事（surface_story）
2. 提供完整的真相（full_story）
3. 列出3-5个关键事实
4. 故事应该有趣、出人意料，需要横向思维来解决
5. 适合 {difficulty} 难度级别

请以JSON格式返回:
{{
    "title": "标题",
    "category": "类型（恐怖/推理/超自然等）",
    "difficulty": "{difficulty}",
    "surface_story": "表面故事（让玩家看到的谜题）",
    "full_story": "完整真相（实际发生了什么）",
    "key_facts": ["事实1", "事实2", "事实3"]
}}"""
        else:
            prompt = f"""Create a new Situation X puzzle (lateral thinking puzzle).

Difficulty: {difficulty}
Language: English

Requirements:
1. Create a mysterious surface story (what the player sees)
2. Provide the full truth (what really happened)
3. List 3-5 key facts
4. The story should be interesting, surprising, and require lateral thinking
5. Appropriate for {difficulty} difficulty level

Return in JSON format:
{{
    "title": "Title",
    "category": "Category (mystery/horror/logic/etc)",
    "difficulty": "{difficulty}",
    "surface_story": "The mysterious surface story",
    "full_story": "The complete truth",
    "key_facts": ["fact 1", "fact 2", "fact 3"]
}}"""

        response = self.client.chat.completions.create(
            model="deepseek-chat",
            max_tokens=500,
            temperature=0.9,
            messages=[{"role": "system", "content": prompt}]
        )

        return response.choices[0].message.content.strip()
