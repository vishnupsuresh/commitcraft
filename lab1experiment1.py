"""Experiment 1: does temperature affect determinism?

Sends the same prompt 5x at default temperature, then 5x at temperature=0,
and reports how many of each batch were identical.
"""
from llm import chat

PROMPT = "Name your favorite basketball player and explain why in two sentences."

def run_batch(temperature, label):
    responses = [chat([{"role": "user", "content": PROMPT}], temperature=temperature)
                 for _ in range(5)]

    unique = set(responses)
    print(f"\n--- {label} (temperature={temperature}) ---")
    for i, r in enumerate(responses, 1):
        print(f"[{i}] {r}\n")
    print(f"Unique responses: {len(unique)} out of 5")
    return responses


if __name__ == "__main__":
    # Default temperature — llm.py's chat() defaults to 0.7 if you don't override it
    default_responses = run_batch(temperature=0.7, label="Default temp")

    # temperature=0 pushes the model toward always picking its highest-probability
    # token, which should make output far more repeatable (though not guaranteed —
    # that's exactly what this experiment is testing)
    zero_temp_responses = run_batch(temperature=0, label="temperature=0")