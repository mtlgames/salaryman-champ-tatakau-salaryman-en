# Polish

Minor review points, to be ticked in phase 7 (a changed quiz line needs its story chapter reviewed again).

- [ ] Q178: "weekday" can exclude Sunday, the right answer. Suggested: `Friday the 13th. What day of the week was the 1st?`
- [ ] Q208: the glossary wants digits in quiz numbers. Suggested: `Which isn't one of Shakespeare's 4 great tragedies?`
- [ ] Q176: diamond has a chemical formula rather than a symbol. Suggested: `What is the chemical formula for diamond?`
- [ ] Rule screen: "Goal: 1 points!" when the target is 1 (004z; number and `points!` are separate sprites).
- [ ] Opening movie: soft smears stay where a caption was larger than its English (frames 237-265 and 315-400, visible when paused).
- [ ] Opening movie: the third line of the three-choice slogan (329-350) is grey; the original fades from grey to purple.
- [ ] Opening movie: smudges in the speech bubble at 462 and under "PALMS READ" at 642.
- [ ] Rank banners: the end of 道 stays beside the K of FAST TRACK and LAST TRACK. Wipe through y=148 on 011z, y=149 on 013z (`gfx/text.tsv`).
- [ ] 023z:2 "Branch" and 026z:69 "Back": old strokes beside the English. Clear `38,40,35,8` and `8,1,30,16`.
- [ ] `tools/gfx.py check`: compare the original ink with what the English covers, and the pixels outside the cleared area; list exceptions for adjoining art.
- [ ] 051z:5 "BIG SALE": the sloped flag edge clips both ends (37 px), and Jersey 10 is off its native grid at 14 px. Smaller native-grid face, or letter it along the slope; check the turned sprite in the game.
- [ ] 168z quiz host badge: "RR" for 電 is an abbreviation. Use a rail pictogram or "Rail".
