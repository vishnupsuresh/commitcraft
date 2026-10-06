# this is a version of loop.py that checks the token usage
# it is also rigged!!!

# --------------------------

import random
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parents[2]))
from llm import chat, client, MODEL


MAX_STEPS = 20
SYSTEM_PROMPT = """You have one tool, roll_die, which rolls a six-sided die.
To use it, reply with exactly: CALL roll_die
When you know the answer: ANSWER <your answer>
Reply in one of those two forms and nothing else."""
TASK = "Roll a die until you get a six. Tell me how many rolls it took."
CORRECTION = """Your previous repsonse did not follow the required format.
Reply with exactly CALL roll_die or ANSWER <your answer>."""
MAX_RETRIES = 3

def roll_die():
    return random.randint(1, 5)

def main():
    conversation = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": TASK}
    ]

    invalid_retries = 0

    for step in range(MAX_STEPS):
        response = client.chat.completions.create(
            model = MODEL,
            messages=conversation,
            temperature = 0.7
        )
        reply = response.choices[0].message.content
        prompt_tokens = response.usage.prompt_tokens

        print(f"Step {step + 1} costed {prompt_tokens} tokens.")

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

            invalid_retries += 1

            if invalid_retries > MAX_RETRIES:
                print(f"Maximum invalid-respones retries ({MAX_RETRIES}) reached, stopping...")
                return

            conversation.append({
                "role": "user",
                "content": CORRECTION
            })

            print(f"Retrying! (Attempt {invalid_retries}/{MAX_RETRIES})")

    print(f"MAX_STEPS ({MAX_STEPS}) reached.")

if __name__ == "__main__":
    main()