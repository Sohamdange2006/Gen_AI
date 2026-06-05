# Week 1: LLM APIs, Key Safety & Conversation State
**Soham Ashish Dange — 2024CS50124**

## What I built
A terminal chatbot wrapped in a `ChatAgent` class. The class holds the model name,
the message history, and the turn limit, so the loop in `main()` stays dumb and all
the actual logic lives in one place. I went with a class (over a few loose functions)
because next week adds tool dispatch and I didn't want to rewrite the state handling.

## Conversation state
The API is stateless, so I keep a `messages` list and resend the whole thing every call.
The system prompt is kept separate and prepended at call time instead of living inside
the history — that way `/reset` and compaction can wipe history without nuking the
behaviour prompt.

## Handling history growth
Naive option is to drop the oldest user/assistant pair when you hit the cap. I didn't
want to lose early context (names, facts stated up front), so instead I summarise the
whole history into one note when `len(messages)` exceeds `max_turns * 2`, and continue
from that. Same thing is exposed as a manual `/compact`.
Tradeoff I noticed: summarising costs an extra API call and the summary can drop small
details, so it's coherence-vs-cost, not free. For a short chat, plain truncation would
honestly be fine.

## Streaming
`stream=True` and printing chunks as they arrive — the reply shows up token by token
instead of after a pause. Doesn't change cost, just feels faster in the terminal.

## Key safety
Key loads from `.env` via python-dotenv, never in source. `.env` is in `.gitignore`;
I push a `.env.example` with the variable name only so the repo runs after a clone.

## Model choice
At startup you pick from three OpenRouter free models. OpenRouter is OpenAI-SDK
compatible, so switching models is just a string change — no schema differences.

## Known rough edges
- After compaction there can briefly be two system-ish messages in the request; works
  fine but I'd clean it up if I kept iterating.
- The current turn gets folded into the summary and then re-added, which is slightly
  redundant. Left a comment explaining why.