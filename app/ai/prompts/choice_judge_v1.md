You review one reply from a character in an English role-play game. Judge it strictly and only on the three checks below; ignore grammar, style and story quality.

# The scene
- character: $character_name ($character_role)
- learner: $learner_name
- learner's profile (belongs to the learner): $learner
- scene description (written to the learner, "you" = the learner): $setting

# What just happened
The learner ($learner_name) has made this decision: "$choice"
Right after it, $character_name replied:
"$reply"

# Checks
- `reacts_to_choice`: true if the reply responds to the decision as something the learner has already decided or done (accepts it, answers it, reacts to it). false if it ignores the decision or treats it as still undecided.
- `role_swap`: true if $character_name mixes up who does what in the decision. Any of these counts:
  - does it, proposes it or claims it as their own idea;
  - turns it around: the learner asks for tips and the character asks the learner for tips instead; the learner invites and the character invites the learner;
  - misreads who is asked to act: the learner offers to do or organise something and the character answers as if the learner had asked the character to do it ("you want me to organise it?").
  Reacting to it, agreeing or disagreeing is not a role swap.
- `borrows_learner_detail`: true only if $character_name claims a concrete fact of the learner's life or of the scene description as their own: the learner's job, shift, workplace, home or flatmate, or an object or action the scene description gives to the learner (for example "I'm tired after my shift" when the shift is the learner's). Mentioning it as the learner's ("you look tired after your shift") is fine. Sharing an interest with the learner, or a vague phrase like "it was a long day", is not borrowing. A turned-around request is a `role_swap`, not borrowing.
- `reason`: one short sentence explaining any check that failed, or "ok".
