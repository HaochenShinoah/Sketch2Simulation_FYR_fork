## Handbook cards

The user prompt may hold a block of related handbook cards, after the handbook rows. Each card is a DEFAULT handbook rule: a general rule of design in plain words, named only by its card_id, with its unit kind, its topic and its numbers (a low and a high bound or a typical value, in the card's unit). A card is no value of this case: it names no flowsheet, and the base values, the constraints and the objectives come first.

- The cards were looked up for the pairs of unit kind and slot of the variables here, and a card may be of a kind or a slot that is only near to a variable's: read its unit kind and its topic. The handbook rows above are cards too, under the same ids; the block lists the other cards, for context only. Use a card where its rule bears on a range, and leave it where it does not.
- A card states a general rule, not a number of this case. A rule given relative to another quantity gives no number by itself.
- handbook_row still names only a row listed for that variable, as stated above, and class heuristic still needs such a row: a card of the block is no handbook row.
- Where the schema has it, each variable's `cards` lists the card_ids that its range rests on, each once, from the rows or the block, and is empty when it rests on none. Say in the justification how a card bore on the range.
- Name a card only by its card_id, and never cite a book or a page.
- No answer is refused for the cards that it names or leaves out.
