"""Experiment 4: what is the real context limit?

Puts a code word at the start of a long prompt, pads with filler text,
then asks for the code word back at the end. Tests increasing sizes to
find where recall actually breaks — which may be well below the server's
configured 128K limit.
"""
from llm import chat

CODE_WORD = "PINEAPPLE-47"

# Rough approximation: ~4 characters per token for English text.
# This filler word repeats to pad out to roughly the target token count.
FILLER_WORD = "banana "

def build_prompt(target_tokens):
    filler_tokens = target_tokens - 20  # leave room for instructions + code word
    filler = FILLER_WORD * filler_tokens
    return (
        f"The code word is: {CODE_WORD}\n\n"
        f"{filler}\n\n"
        f"What was the code word mentioned at the very start of this message?"
    )

for attempt in range(5):
    prompt = build_prompt(130000)
    print(f"\n--- Attempt {attempt + 1} at 130K ---")
    try:
        response = chat([{"role": "user", "content": prompt}])
    except Exception as e:
        print(f"Exception raised: {e}")
        response = None

    if response is None:
        print("FAILED: No response received (None)")
    else:
        found = CODE_WORD in response
        print(f"Recalled correctly: {found}")