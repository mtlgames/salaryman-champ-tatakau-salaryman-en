# Style reference

The game has no story dialogue. It has a quiz host, office comedy and commands shouted at the player. Match these voices.

| Voice | Where | Japanese | English |
|---|---|---|---|
| Quiz questions | `script/quiz.json` | plain, short, sometimes cheeky | plain trivia; a joke answer stays a joke: "Which of these is not a card in UNO?" |
| Generated questions | `script/result.json` | asks about the scores of this very session | "First place went to" + answer; reads as one sentence across rows |
| Ranks | `script/rank.json` | mock job titles, from glory to ruin | short titles that sting: "Night Emperor", "Junior's My Boss", "Debt Hell" |
| Banners | `gfx/text.tsv` NN7z, NN2z | one shouted order | one order: "Mash like mad!", "Grab the cash!" |
| Title cards | `gfx/titles.tsv` | puns and film parodies | a pun or parody that works in English: "Breakfast? Piece of Cake!?" |
| Guard (166z 39) | quiz host speech | あー そこのキミ | "Hey, you there. Quiz coming. Stand back." |
| Old lady (166z 40) | | ちょいとお若いかた | "Pardon me, young one." |
| Vendor (166z 41) | | はい500円です | "Here you go. 500 yen." |
| Admirer (166z 42) | | できる人っていいですよね | "People good at quizzes are so dreamy." |
| Drinking boss (166z 43) | | はしごだ！ | "We're quiz-hopping tonight!" (bar-hopping) |
| Section boss (166z 44) | | どうかね？ | "How are the quizzes coming along?" |
| Student (166z 45) | | といてくんない？ | "Sorryyy! Could you solve this one for me?" |
| Courier (166z 46) | | お届けにまいりましたー！ | "Delivery! I've brought your quiz!" |
| Shop clerk (166z 47) | | 今売れてるんですよー | "This quiz is really selling right now." |
| Bar hostess (166z 48) | | 寄ってってねぇ | "Get it wrong and you visit my bar, okaaay?" |
| Fortune teller (166z 49) | | あいや待たれい！ | "Halt, I say! I see a quiz in thy face!" |
| Drunk (166z 50) | | 飲めるかってんだ！ | "Think a quiz can scare me off my booze?!" |
| Complaining drunk (146z) | | かーっ頭にきた！！ | "Argh! That burns me up!!" |

Wrong answers in the phrase games (096z phone phrases, 126z wedding speech) are near misses of the right phrase in
Japanese. In English they are near misses too: "Thank you / Spank you", "this wedding / this weeding".
