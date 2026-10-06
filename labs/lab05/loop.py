import random
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parents[2]))
from llm import chat


MAX_STEPS = 20
SYSTEM_PROMPT = """You have one tool, roll_die, which rolls a six-sided die.
To use it, reply with exactly: CALL roll_die
When you know the answer: ANSWER <your answer>
Reply in one of those two forms and nothing else."""
TASK = TASK = "Roll a die until you get a six. Tell me how many rolls it took."

def roll_die():
    return random.randint(1, 6)

def main():
    conversation = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": TASK}
    ]

    for step in range(MAX_STEPS):
        reply = chat(conversation)
        conversation.append({
            "role": "assistant",
            "content": reply
        })
        if (reply == "CALL roll_die"):
            result = roll_die()
            print(f"roll_die returned {result}")
            conversation.append({
                "role": "user",
                "content": f"roll_die returned {result}"
            })
        elif reply.startswith("ANSWER "):
            print(reply)
            return
        else:
            print("Invalid model response: ")
            print(reply)
            return
    print(f"MAX_STEPS ({MAX_STEPS}) reached.")

if __name__ == "__main__":
    main()