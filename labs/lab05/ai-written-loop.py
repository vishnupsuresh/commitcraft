import random

def roll_die():
    """Returns a random integer from 1 to 6."""
    return random.randint(1, 6)

def ai_agent_loop(model, task, max_steps=20):
    """
    Implements the agent loop for interacting with the model via the roll_die tool.
    """
    system_prompt = (
        "You have one tool, roll_die, which rolls a six-sided die. "
        "To use it, reply with exactly: CALL roll_die "
        "When you know the answer: ANSWER <your answer> "
        "Reply in one of those two forms and nothing else."
    )

    # Initialize the conversation with the system prompt and the task
    conversation = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": task},
    ]

    for _ in range(max_steps):
        # Get reply from the model
        reply = model(conversation)
        
        # Append the model's reply to the conversation history
        # Note: We use 'assistant' role as is standard for model replies
        conversation.append({"role": "assistant", "content": reply})

        if reply == "CALL roll_die":
            # Execute the tool
            result = roll_die()
            # Turn the integer into a text message and add to conversation
            conversation.append({"role": "user", "content": f"roll_die returned {result}"})
        
        elif reply.startswith("ANSWER"):
            # The model has provided the final answer
            print(f"Success! Final Answer: {reply}")
            return conversation
        
        else:
            # The model failed to follow the strict formatting instructions
            print(f"Error: The model broke the format. Received: {reply}")
            return conversation

    print("Error: Reached maximum steps without a result.")
    return conversation

# --- Example usage with a mock model ---

def mock_model(conversation):
    """
    A simple mock model that simulates the behavior of an LLM 
    following the instructions.
    """
    # If it's the very first interaction after the task
    if len(conversation) == 2:
        return "CALL roll_die"

    # Look at the last message in the conversation
    last_message = conversation[-1]["content"]

    if "roll_die returned" in last_message:
        # Parse the result from the string "roll_die returned X"
        try:
            result_val = int(last_message.split("returned ")[1])
            if result_val == 6:
                # Calculate how many rolls happened (counting tool outputs)
                # We look for messages containing 'roll_die returned'
                roll_count = sum(1 for msg in conversation if "roll_die returned" in msg["content"])
                return f"ANSWER It took {roll_count} rolls."
            else:
                return "CALL roll_die"
        except (ValueError, IndexError):
            return "ERROR: Malformed tool result"

    return "ERROR: Unknown state"

if __name__ == "__main__":
    TASK = "Roll a die until you get a six. Tell me how many rolls it took."
    final_history = ai_agent_loop(mock_model, TASK)