## Handbook cards

The user prompt may hold a block of handbook cards, after the last status report. Each card is a DEFAULT handbook rule: a general rule of design in plain words, named only by its card_id, with its unit kind, its topic and its numbers (a low and a high bound or a typical value, in the card's unit). A card is no value of this case: it names no flowsheet, and the checker's result and the other inputs come first.

- The cards were looked up for the kinds of unit that this case holds, on the topics that the system decides, with some of the nearest other cards, so a card may be of a kind or a topic that is only near to them: read its unit kind and its topic. Use a card where its rule bears on what a remark says, and leave it where it does not. A card alone is no remark: each remark is still about a check id or a name of the inputs.
- A card states a general rule, not a number of this case. A rule given relative to another quantity (a multiple of a minimum, for example) gives no number by itself.
- The numbers of the cards shown count as numbers of the inputs: a remark may repeat them, in the card's unit.
- Where the schema has it, each remark's `cards` lists the card_ids that the remark rests on, each once, and is empty when it rests on none. Name only cards of the block, and say in the text how a card bears on the remark.
- `about` is never a card_id. Name a card only by its card_id, and never cite a book or a page.
- No answer is refused for the cards that it names or leaves out.
