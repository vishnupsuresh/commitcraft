Stuff to note:




Step 5 of in-class: comparing loop.py to ai-written-loop.py:
Both my version and the AI-generated version appends the model's reply. Both our versions append the tool result. Both our code caps the number of steps. For both of our codes, neither CALL nor ANSWER causes printing the error and stopping the function. But my version returns from main() while the AI's just returns the conversation (basically functionally the same though)
One small choice difference is the AI recognizes any response beginning with "ANSWER" but mine requires "ANSWER " but I just thought more ahead I guess
I would rather maintain mine because I already know it well because it's my style of code.




DECISIONS
Problem 1-
Decided to use 3 retries because it seemed like a reasonable middle ground. Give it some chance but >3 likely will never succeed and will just waste tokens.
I choose that retries should count towards MAX_STEPS because that keeps it a genuine upper bound of max model calls which is important if it costed money (obviously chatterbox doesn't cost my money but)





OUTPUTS
loop.py:
roll_die returned 2
roll_die returned 3
roll_die returned 3
roll_die returned 5
roll_die returned 1
roll_die returned 1
roll_die returned 6
ANSWER 7

roll_die returned 1
roll_die returned 6
ANSWER 2

roll_die returned 4
roll_die returned 6
ANSWER 2

roll_die returned 1
roll_die returned 2
roll_die returned 6
ANSWER 3

roll_die returned 6
ANSWER 1



Rigged loop.py:
roll_die returned 4
roll_die returned 4
roll_die returned 4
roll_die returned 4
roll_die returned 1
roll_die returned 1
roll_die returned 2
roll_die returned 5
roll_die returned 5
roll_die returned 1
roll_die returned 3
roll_die returned 4
roll_die returned 5
roll_die returned 4
roll_die returned 4
roll_die returned 2
roll_die returned 1
roll_die returned 4
Invalid model response: 
CALL roll_die
CALL roll_die
Retrying! (Attempt 1/3)
roll_die returned 4
MAX_STEPS (20) reached.


total.py:
roll_die returned 3; true_total is 3
roll_die returned 1; true_total is 4
roll_die returned 1; true_total is 5
roll_die returned 3; true_total is 8
roll_die returned 1; true_total is 9
roll_die returned 4; true_total is 13
roll_die returned 1; true_total is 14
roll_die returned 3; true_total is 17
roll_die returned 1; true_total is 18
roll_die returned 6; true_total is 24
ANSWER It took 10 rolls, for a total of 24
Model claimed rolls: 10, actual: 10
Model claimed total: 24, actual: 24
Matched!

roll_die returned 4; true_total is 4
roll_die returned 3; true_total is 7
roll_die returned 5; true_total is 12
roll_die returned 2; true_total is 14
roll_die returned 1; true_total is 15
roll_die returned 3; true_total is 18
roll_die returned 1; true_total is 19
roll_die returned 2; true_total is 21
ANSWER It took 8 rolls, for a total of 21
Model claimed rolls: 8, actual: 8
Model claimed total: 21, actual: 21
Matched!

roll_die returned 4; true_total is 4
roll_die returned 2; true_total is 6
roll_die returned 5; true_total is 11
roll_die returned 3; true_total is 14
roll_die returned 6; true_total is 20
roll_die returned 4; true_total is 24
ANSWER It took 6 rolls, for a total of 24
Model claimed rolls: 6, actual: 6
Model claimed total: 24, actual: 24
Matched!

roll_die returned 6; true_total is 6
roll_die returned 2; true_total is 8
roll_die returned 2; true_total is 10
roll_die returned 1; true_total is 11
roll_die returned 2; true_total is 13
roll_die returned 5; true_total is 18
roll_die returned 6; true_total is 24
ANSWER It took 7 rolls, for a total of 24
Model claimed rolls: 7, actual: 7
Model claimed total: 24, actual: 24
Matched!

roll_die returned 3; true_total is 3
roll_die returned 1; true_total is 4
roll_die returned 2; true_total is 6
roll_die returned 6; true_total is 12
roll_die returned 4; true_total is 16
roll_die returned 2; true_total is 18
roll_die returned 1; true_total is 19
roll_die returned 1; true_total is 20
roll_die returned 6; true_total is 26
ANSWER It took 9 rolls, for a total of 26
Model claimed rolls: 9, actual: 9
Model claimed total: 26, actual: 26
Matched!

roll_die returned 1; true_total is 1
roll_die returned 2; true_total is 3
roll_die returned 5; true_total is 8
roll_die returned 5; true_total is 13
roll_die returned 4; true_total is 17
roll_die returned 3; true_total is 20
roll_die returned 2; true_total is 22
ANSWER It took 7 rolls, for a total of 22
Model claimed rolls: 7, actual: 7
Model claimed total: 22, actual: 22
Matched!

roll_die returned 3; true_total is 3
roll_die returned 5; true_total is 8
roll_die returned 4; true_total is 12
roll_die returned 5; true_total is 17
roll_die returned 2; true_total is 19
roll_die returned 3; true_total is 22
ANSWER It took 6 rolls, for a total of 22
Model claimed rolls: 6, actual: 6
Model claimed total: 22, actual: 22
Matched!

roll_die returned 6; true_total is 6
roll_die returned 5; true_total is 11
roll_die returned 6; true_total is 17
roll_die returned 3; true_total is 20
roll_die returned 6; true_total is 26
ANSWER It took 5 rolls, for a total of 26
Model claimed rolls: 5, actual: 5
Model claimed total: 26, actual: 26
Matched!

roll_die returned 3; true_total is 3
roll_die returned 4; true_total is 7
roll_die returned 2; true_total is 9
roll_die returned 6; true_total is 15
roll_die returned 4; true_total is 19
roll_die returned 5; true_total is 24
ANSWER It took 6 rolls, for a total of 24
Model claimed rolls: 6, actual: 6
Model claimed total: 24, actual: 24
Matched!

roll_die returned 2; true_total is 2
roll_die returned 1; true_total is 3
roll_die returned 6; true_total is 9
roll_die returned 2; true_total is 11
roll_die returned 1; true_total is 12
roll_die returned 2; true_total is 14
roll_die returned 4; true_total is 18
roll_die returned 5; true_total is 23
ANSWER It took 8 rolls, for a total of 23
Model claimed rolls: 8, actual: 8
Model claimed total: 23, actual: 23
Matched!





Question 3:
Explanation:
The tokens increase because the model receives the entire conversation each time, which is growing larger with each further call. In our case, the token cost grows linearly with the roll # it is, so the assignment is wrong in saying it grows faster than linear. (Exactly 20 more tokens used in each further step - though the total number of tokens used for the entire response grows quadratically since it's the finite sum of a linearly increasing function)

Output:
Step 1 costed 88 tokens.
roll_die returned 4
Step 2 costed 108 tokens.
roll_die returned 2
Step 3 costed 128 tokens.
roll_die returned 3
Step 4 costed 148 tokens.
roll_die returned 5
Step 5 costed 168 tokens.
roll_die returned 3
Step 6 costed 188 tokens.
roll_die returned 3
Step 7 costed 208 tokens.
roll_die returned 4
Step 8 costed 228 tokens.
roll_die returned 4
Step 9 costed 248 tokens.
roll_die returned 1
Step 10 costed 268 tokens.
roll_die returned 5
Step 11 costed 288 tokens.
roll_die returned 1
Step 12 costed 308 tokens.
roll_die returned 1
Step 13 costed 328 tokens.
roll_die returned 1
Step 14 costed 348 tokens.
roll_die returned 2
Step 15 costed 368 tokens.
roll_die returned 4
Step 16 costed 388 tokens.
roll_die returned 3
Step 17 costed 408 tokens.
roll_die returned 3
Step 18 costed 428 tokens.
roll_die returned 5
Step 19 costed 448 tokens.
roll_die returned 5
Step 20 costed 468 tokens.
roll_die returned 5
MAX_STEPS (20) reached.



Lastly, the final question in the document: "when did the model's numbers disagree with your log?"
They never did. (Lucky)