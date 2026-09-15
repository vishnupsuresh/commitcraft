1. WHat counts as an impossible dollar amount? Negatives, zeroes, an amount above a maximum? The spec never defined it but it is assumed to be positive and at most 2 decimal places.
2. Does "reprompt" mean looping indefintely until a valid input is given or soemthing else. the Ai assumed repeeated prompting.
3. What does "noninclusive" mean here? We assumed no person gets more than one extra cent, but couldn't pin down what the word adds beyond "randomly."
4. What should the output actually look like? The spec covers the computation but never the format.

5. Is "10.500" (3 decimals, but equal to $10.50) valid, or rejected as
   "not to the cent"? Our agent rejected it based on digit count alone.