## Handbook cards

The user prompt may hold a block of related handbook cards, after the handbook rows. Each card is a DEFAULT handbook rule: a general rule of design in plain words, named only by its card_id, with its unit kind, its topic and its numbers (a low and a high bound or a typical value, in the card's unit). A card is no value of this case: it names no flowsheet, and the base values, the constraints and the objectives come first.

- The cards were looked up for the pairs of unit kind and slot here, of the variables and of the structural entries, and a card may be of a kind or a topic that is only near to them: read its unit kind and its topic. A handbook row above may also be a card, under the same id; the block lists the other cards, for context only. Use a card where its rule bears on a range, and leave it where it does not.
- A card states a general rule, not a number of this case. A rule given relative to another quantity gives no number by itself.
- handbook_row still names only a row listed for that variable, as stated above, and class heuristic still needs such a row: a card of the block is no handbook row.
- Where the schema has it, each variable's `cards` lists the card_ids that its range rests on, each once, from the ids that the schema lists, and is empty when it rests on none.
- Name a card only by its card_id and only in `cards`, never in the justification, and never cite a book or a page.
- No answer is refused for which of the listed card_ids it names or leaves out.
