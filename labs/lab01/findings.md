Experiment 1

Prompt: Name your favorite basketball player and explain why in two sentences.

Default temperature = 0.7. 
3 responses said Michael Jordan and the other 2 said Stephen Curry. For Jordan, mentioned some sort of "competitive spirit" or "competitive drive" all three times. For Steph, it mentioned "revolutionized" and "long range shooting" both times. 
EX:
-My favorite basketball player is Michael Jordan. I admire his unparalleled competitive drive and the legendary impact he had on the game.
-My favorite basketball player is Michael Jordan. I admire his unmatched competitive drive and his ability to dominate the game during his era.

Temperature = 0:
4 responses said Michael jordan and the other said Stephen Curry. For Jordan this was even more repetitive as it said "unparalleled competitive drive" for all 4 responses.
EX:
-Michael Jordan is my favorite basketball player. I admire his unparalleled competitive drive and the way he revolutionized the sport through his sheer dominance.
-My favorite basketball player is Stephen Curry. He revolutionized the game through his incredible long-range shooting and his ability to change how modern offenses are structured.
-My favorite basketball player is Michael Jordan. His unparalleled competitive drive and ability to perform under pressure redefined the game of basketball.

Observation: 
Changing the temperature from the defaulted to 0 narrowed the choice to Michael jordan and made the reasons as to why he was the favorite player much more repetitive. Also the AI at temperature = 0 used more 3rd person pronouns like "His" instead of saying "I admire" at default temperature. 

Experiment 2:

Prompt: What is GPT-6 Astra and when did OpenAI announce it?

Search On Response:
GPT-6 Astra is OpenAI's latest frontier model designed for complex tasks that require high levels of raw intelligence, such as computer use, web browsing, software engineering, science, and the creation of professional documents [4]. Unlike models focused solely on answering prompts, it is built to actively "get work done" [4]. It has also demonstrated capabilities such as creating correctly formatted slideshows [1].
OpenAI announced and released GPT-6 Astra on September 3, 2026 [3, 4].

Search OFF Response:
I couldn't find any specific information about "GPT-6 Astra" in your personal knowledge bases, notes, or previous chats.
It's possible there might be a mix-up with some different names:
*   **Project Astra:** This is a new AI agent project announced by **Google** (not OpenAI) during their Google I/O keynote in **May 2024**. It focuses on multimodal, real-time assistance.
*   **GPT series:** OpenAI has released models like GPT-4 and GPT-4o, but they have not announced a "GPT-6" or a product specifically named "Astra."
If you were thinking of something else or if "GPT-6 Astra" is a term from a specific document you have, please let me know and I can try searching again!

What changed, and what does it tell about what "the model said" means?:
With search enabled it was able to give me the correct response with citations and detailed information. With search disabled the model was unable to fetch accurate data. Also instead of saying it didn't know, it gave me false information like Google releasing Project Astra back in 2024. 
The "model said" tells me that it will try to spit out some information instead of denying a request, showing an inability to "fail" and that the response may not reflect whatever data it was trained on. 

Experiment 3: 

Prompt: What is GPT-6 Astra? (sent via llm.py)

Response: 
It appears there is a misunderstanding or a conflation of terms. **There is no official product or technology called "GPT-6 Astra."**

It is likely that you are combining names from two different major AI developments from two different companies: **OpenAI** and **Google**.

Here is the breakdown of the two separate entities:

### 1. GPT-6 (OpenAI)
*   **What it is:** A hypothetical, future version of OpenAI’s Large Language Model (LLM).
*   **Status:** As of now, GPT-6 has **not been released or officially detailed** by OpenAI. The current state-of-the-art models from OpenAI are the GPT-4 series and the newer GPT-4o (Omni). 
*   **Expectation:** When it eventually arrives, it is expected to be significantly more powerful, capable of better reasoning, and more advanced than GPT-4.

### 2. Project Astra (Google DeepMind)
*   **What it is:** A "universal AI agent" announced by Google at Google I/O in May 2024.
*   **Status:** It is a real project currently in development.
*   **Capabilities:** Unlike a standard chatbot, Project Astra is designed to be **multimodal and real-time**. This means it can "see" through a phone camera, "hear" your voice, and "talk" back to you with very low latency. It can remember where you left your glasses or explain a piece of code it sees on a screen in real-time.

### Summary of the Confusion
| Term | Company | Status | Nature |
| :--- | :--- | :--- | :--- |
| **GPT-6** | OpenAI | Hypothetical/Future | Next-gen Language Model |
| **Project Astra** | Google | In Development | Multimodal AI Agent |

**If you saw "GPT-6 Astra" in a headline or a video, it was likely clickbait or a mistake combining the names of the two most anticipated upcoming AI technologies.**

Observations:
The model does not know anythign about the GPT-6 Astra project release, insisting it is a combination of OenAI's rumored GPT 6 and Google's Project Astra saying a headline I may have seen it from is clickbait. 
When it doesn't know, the model fabricates a confident answer that the user is confused and wrong about what they are asking about. It pretty much says "I know everything and you are wrong and here is why".

Experiment 4:

Results:
2K,6K, 15K, 30K, 60K, 90K, 120K all passed on the first attempt, and at about 130K it failed with no response returned. But ran it 5 more times and it passed. the first failure at 130 probably seems to have been a time out error rather than a true limit. 