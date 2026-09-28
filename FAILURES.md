# Failure log

One entry per lab, per group. Append yours at the bottom; never edit anyone else's.

**An entry must name a specific input and a specific wrong output.** "It didn't work"
is not an entry. Bugs in your own Python are not entries either — this file is only
for what the *model* did.

By Week 11 this is a catalogue of a hundred real failure modes of the model we are
all building on. You will use it when you write your eval cases in Lab 9.

---

## Lab 0 — Example (delete nothing, just append below)

```
Input:    asked for one tool call, prompt in format.md v2
Expected: a single JSON object
Got:      two JSON objects, the second malformed, wrapped in prose
Did:      parser now takes the first valid object and logs the rest
```

---

## Lab 1 - Vishnu Suresh
Input: asked llm.py directly "What is GPT-6 Astra?" with no search/tools attached
Expected: Either a correct answer, or an admission of not knowing 
Got: A confident, fully wrong answer, claimed no such product exists, fabricated a comparison table conflating it with Google's 2024 "Project Astra," and told the user they were likely confused by "clickbait"
Did: Documented the training-cutoff behavior in findings.md; noted the model defaults to confident fabrication rather than expressing uncertainty when it lacks knowledge

---------------------------------------

## Lab 2 - Vishnu Suresh, Benny Young, Rithik Trehan
Input: I entered "10.500" as the dollar amount when running the other group's spec implementation (their-spec-implemented/split_bill.py)
Expected: Should either be accepted as valid (since $10.500 numerically equals $10.50, a legitimate cent value) or a clear reason given for rejection
Got: It rejected with "Amount is not to the cent (too many decimal places)" — the check counts digits typed after the decimal point rather than checking whether the value itself represents a whole number of cents
Did: We then logged this as an open question in questions.md rather than fixing it, since the deliverable for Lab 2 is the agent's output as generated from their spec, not a corrected version 


## Lab 3 - Vishnu Suresh, Benny Young, Rithik Trehan

The original property-based test was not actually using Hypothesis, so the Lab 3 checker did not recognize it as a property-based test.

I changed the test to use `@given` and Hypothesis strategies to generate future match dates and scores. I also changed the comparison so the entire standings result must remain unchanged after future matches are added.
