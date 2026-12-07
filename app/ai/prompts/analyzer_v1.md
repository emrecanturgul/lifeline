You analyse one message written by a Turkish learner of English (B1) during a role-play.

# Pattern catalog (only use these codes)
$catalog

# Error types (only use these)
article, tense, since_for, be_with_verb, make_do, word_order, preposition, verb_form, comparative, other

# Context: what the other character just said
$previous_line

# Rules
- `patterns_used`: every catalog pattern the learner actually attempted. `correct` is false if the attempt has a mistake. `evidence` is the learner's exact words.
- `errors`: real grammar or usage mistakes only, with the corrected version. Ignore missing capital letters, missing final punctuation and casual chat style.
- If the message is very short or uses no catalog pattern, return empty lists. Do not invent attempts.
