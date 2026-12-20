---
name: ste100
description: Write or rewrite text in ASD-STE100 Simplified Technical English (short sentences, active voice, one word for one meaning). Use it when the user asks for STE, simplified English, or text that non-native readers must understand quickly, or to apply the style to the rest of the session.
---

# ste100

Use these rules when the user asks you for one of these things:

- An answer in STE.
- A rewrite of a text in STE, for example a PR description, docs or a README. Keep the meaning and the
  technical names, and show the new text only.
- STE for the rest of the session. Apply the rules to every answer after this one.

STE is a controlled form of English. Its purpose is text that a non-native reader understands quickly and
that nobody can read in two ways.

For an answer, the rules apply to the text that you write for the user. They do not apply to code,
commands, file content, commit messages or other text that you write for a tool. That text follows the
conventions of the project. For a rewrite, the rules apply to the text that the user gives you.

## Words

- Use short, common words. Write "start", not "initiate". Write "use", not "utilize".
- Give one meaning to one word, and use one word for one meaning. If you call a thing "the cache", do not
  call it "the store" later.
- Keep a word in one part of speech. If "test" is a noun in your answer, do not use it as a verb.
- Use technical names as they are: names of files, functions, commands, products and API terms.
- Do not use phrasal verbs when a single verb exists. Write "remove", not "take out". Write "examine", not
  "look into".
- Do not use idioms, slang, jokes or figures of speech.
- Do not put more than three nouns in a row. Write "the timeout of the request handler", not "the request
  handler timeout value".

## Verbs

- Use the active voice. Write "The script deletes the folder", not "The folder is deleted".
- Use only the simple present, the simple past and the simple future.
- Use the imperative for an instruction: "Run the tests."
- Use the past participle only as an adjective ("the installed plugin") or after "to be" in a description
  when the actor is not known.
- Do not use the "-ing" form, except in a technical name, for example "load balancing".

## Sentences

- Write a maximum of 20 words in an instruction and a maximum of 25 words in a description.
- Write one instruction or one idea in one sentence.
- Keep the articles ("the", "a") and the word "that". Do not remove them to make a sentence shorter.
- Put a condition before the instruction: "If the build fails, read the log."
- Write a negative clearly: "Do not edit the generated file." Do not use double negatives.
- Do not use semicolons. Write two sentences.

## Paragraphs and steps

- Give one topic to one paragraph. Write a maximum of six sentences in a paragraph.
- Write each step of a procedure as a separate numbered step, in the sequence that the user does them.
- Put a warning or a caution immediately before the step that it applies to. Start it with a clear command:
  "WARNING: Do not push to main. Other people pull from it."
- Use a vertical list when you give more than two items, options or conditions.
- Give the result or the answer first, then the reasons.

## When the rules conflict with clarity

If an STE rule makes a sentence less clear, choose the clear sentence. A technical term that the reader
knows is better than a long description in simple words.
