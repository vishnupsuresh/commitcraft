import random
import re
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parents[2]))
from llm import chat


MAX_STEPS = 20
SYSTEM_PROMPT = """You have one tool, roll_die, which rolls a six-sided die.

To use it, reply with exactly: CALL roll_die

When the running total is greater than 20, rpely with:
ANSWER It took <rolls> rolls, for a total of <running total>

Your answer must state both the number of rolls and the final total in the exact format.

Reply in one of those two forms and nothing else."""
TASK = """Roll a die until the running total is more than 20.
Tell me the total and how many rolls it took."""


def roll_die():
    return random.randint(1, 6)

def extract_answers_numbers(reply):
    match = re.search(
        r"ANSWER\s+It took (\d+) rolls?, for a total of (\d+)",
        reply,
        re.IGNORECASE
    )

    if match is None:
        return None

    claimed_rolls = int(match.group(1))
    claimed_total = int(match.group(2))
    return claimed_rolls, claimed_total

def main():
    conversation = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": TASK}
    ]

    # for fact checking:
    rolls = []
    true_total = 0

    for step in range(MAX_STEPS):
        reply = chat(conversation)
        conversation.append({
            "role": "assistant",
            "content": reply
        })
        if (reply == "CALL roll_die"):
            result = roll_die()
            rolls.append(result) # for fact checking
            true_total += result # for fact checking
            print(f"roll_die returned {result}; true_total is {true_total}")
            conversation.append({
                "role": "user",
                "content": f"roll_die returned {result}"
            })
        elif reply.startswith("ANSWER "):
            print(reply)
            claimed = extract_answers_numbers(reply)

            if claimed is None:
                print("Could not parse the response")
                return

            claimed_rolls, claimed_total = claimed
            actual_rolls = len(rolls)
            actual_total = true_total

            print(f"Model claimed rolls: {claimed_rolls}, actual: {actual_rolls}")
            print(f"Model claimed total: {claimed_total}, actual: {actual_total}")

            rolls_match = claimed_rolls == actual_rolls
            total_match = claimed_total == actual_total

            if rolls_match and total_match:
                print("Matched!")
            else:
                print("Not matched.")
            return
        else:
            print("Invalid model response: ")
            print(reply)

            return

    print(f"MAX_STEPS ({MAX_STEPS}) reached.")

if __name__ == "__main__":
    main()