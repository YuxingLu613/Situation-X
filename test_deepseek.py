#!/usr/bin/env python3
"""Test script to verify DeepSeek API integration"""

from claude_manager import ClaudeGameMaster, ClaudeHintMaster, ClaudeScenarioGenerator

def test_game_master():
    """Test the game master answering questions"""
    print("Testing ClaudeGameMaster with DeepSeek...")

    gm = ClaudeGameMaster()

    # Test scenario
    scenario = {
        'surface_story': 'A man is found dead in a completely locked room with no windows. The only thing in the room besides the body is a puddle of water on the floor.',
        'full_story': 'The man was standing on a block of ice when he hung himself. As the ice melted, it left only a puddle of water.',
        'key_facts': [
            'The man committed suicide by hanging',
            'He stood on a block of ice',
            'The ice melted leaving a puddle'
        ]
    }

    # Test questions
    questions = [
        "Was the man murdered?",
        "Did the man die of natural causes?",
        "Was there ice involved?"
    ]

    history = []

    for question in questions:
        print(f"\nQ: {question}")
        answer = gm.answer_question(scenario, question, history)
        print(f"A: {answer}")
        history.append({'question': question, 'answer': answer})

    print("\n✅ Game Master test completed!")
    return True

def test_hint_master():
    """Test the hint master"""
    print("\n\nTesting ClaudeHintMaster with DeepSeek...")

    hm = ClaudeHintMaster()

    scenario = {
        'surface_story': 'A man is found dead in a completely locked room with no windows.',
        'full_story': 'The man was standing on a block of ice when he hung himself.',
        'key_facts': ['The man committed suicide', 'He stood on a block of ice']
    }

    questions_asked = [
        {'question': 'Was he murdered?', 'answer': 'No'}
    ]

    hint = hm.generate_hint(scenario, questions_asked, 0)
    print(f"\nHint #1: {hint}")

    print("\n✅ Hint Master test completed!")
    return True

if __name__ == '__main__':
    print("=" * 60)
    print("DeepSeek API Integration Test")
    print("=" * 60)

    try:
        test_game_master()
        test_hint_master()
        print("\n" + "=" * 60)
        print("✅ All tests passed! DeepSeek integration is working correctly.")
        print("=" * 60)
    except Exception as e:
        print(f"\n❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
