State: Reading 1 · commit c75d50c · on item 1 of 14 (sketch2sim\optim\agents\instructions\basis.md) · 2026-12-02 20:26:10 +00:00

# Prompt reading, machine C

The reader is a fresh session on machine C. It read no bench file, no progress note, no plan page and no memory. It judges against the published toluene HDA design (cs4: Turton et al., 4th ed.), recalled from memory, not from any file.

cs4 values the readings are judged against, from recall (rounding may be off): reactor feed 600 °C, outlet about 654 °C, about 25 bar (adiabatic packed bed); toluene conversion per pass 75 %; H2 to toluene about 5 to 1 at the reactor inlet; fresh H2 is 95 % H2 with 5 % CH4; reactor effluent cooled to 38 °C; high-pressure flash at about 24 bar and low-pressure flash at about 2.8 bar, both at 38 °C; recycle gas compressor about 23.9 to 25.5 bar (ratio about 1.07); gas purge to fuel gas; fired heater ahead of the reactor, steam feed preheater (hps); column feed heated to 90 °C (mps); benzene column T-101: 42 sieve trays, 24 in spacing, 1.5 m diameter, 29 m tall, about 2.5 bar top and 2.8 bar bottom, about 112 °C top and 147 °C bottom, benzene distillate, toluene bottoms recycled to the feed drum; reboiler on mps, condenser and coolers on cooling water.

## Reading 1

Commit of sprint/int-gen-1 read: c75d50c (the brief gave paths at the build 5da8789; every item exists at c75d50c at the same path).

How the files were read: the Markdown and CSV files were read whole, by full path. In the Python files only the text that reaches the model was read (prompt text, user-message template, answer-schema descriptions), the names those texts put in from the same file, and the lines that assemble them.
