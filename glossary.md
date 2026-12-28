# Glossary - Salaryman Champ: Tatakau Salaryman

Binding for every translator and reviewer. Agents propose additions in reports; only the controller edits this file.

## Rulings (asked of the user once; options and reasons in docs/decisions.md)
- Honorifics: kept, hyphenated (Umeda-san). Name order: Western, given name first (D1).
- Romanisation source: official English names where they exist, else an earlier fan patch, else Hepburn without macrons (D2).
- Credits: English (D3). Pen names written in kana stay as romanised pen names.
- Register / flavour: fast, silly office comedy. Real Japanese things keep their names (Go, sumo, shogi, mochi). A line is played for the joke first.
- Abbreviations: none; full names and terms everywhere, engine changes before shortening (D4).
- Graphics text: everything in English except the Japanese logo artwork (D5). Subtitle under the logo: "Fighting Salaryman".

## Style rules
- Punctuation map: 「」 -> "...", 『』 -> "...", ・・・ -> ..., ！？ -> !?, ～ -> ~ in decorations only.
- American spelling. Numbers as digits in the quiz; 万 is worked out (20万円 = 200,000 yen).
- Quiz: a question fits 3 rows of 22 letters, an answer 26. The first answer of each question (A) is the correct one, and must stay the only correct one in English. A question that only works in Japanese (readings, kanji, puns) is rebuilt so an English reader can answer it.
- Titles of works: the official English title when there is one, else the romanised title.
- Banners give an order: "Mash to run!". 連打 is always "mash".
- Memory card messages use the PlayStation wording: "memory card", "Do not remove the memory card."

## Characters
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| 梅田 好男 | Yoshio Umeda | | the colleague to remember in one minigame | |
| 梅田さん | Umeda-san | | how colleagues call him | |
| 課長 | Section Chief / Chief | | rank title "Section Chief"; "Chief?" when a banner calls him | |
| ダルマ | Daruma | | the round red doll | |

## Places
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| イギリス | England / Britain / UK / British / English | | | |
| イタリア | Italy / Italian | | | |
| フランス | France / French | | | |
| アメリカ | America / American / United States / US / USA / U.S. | | | |
| ニューヨーク | New York | | | |
| ハワイ | Hawaii | | | |
| マレーシア | Malaysia | | | |
| ベネチア | Venice | | | |

## Items / skills / terms
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| サラリーマンチャンプ | Salaryman Champ | | the game | |
| たたサラ | TataSala | | the game's own nickname; capitals on signs | |
| 研修 | Training | | the practice mode | |
| 新入社員 | New Hire | | a new player joins | |
| パーコン | Palm-Con | | Konami's hand controller for this game | |
| 出世街道 | Fast Track | | promotion scroll | |
| 出世下位道 | Last Track | | pun on 出世街道: the road down | |
| ノルマ | Goal | | what a player must reach | |
| ライフ数 | Lives | | | |
| １位のプレイヤー | First place | | generated quiz questions | |

## Ranks (73, best first)
All in `script/rank.json`; the quiz, the promotion scrolls, the results tower and the ranking list all read that file.
Tycoon, Night Emperor, Honorary Chair, Chairman, Mansion Owner, President ... Lost at Life, Debt Hell.

## Minigame titles
All in `gfx/titles.tsv`, with the pun each one plays on.

## Decisions from earlier batches
- Sumo ring names keep ring-name order (Raiden Tameemon), as English sources print them: a ring name is not a family name.
- The save title is only "Salaryman Champ": the BIOS card browser reads at most 32 full-width letters and the game's field holds 21, so the subtitle can't be added.
- Facts that changed after 2001 are dated in the question ("In Japan in 2001, ..."), so the original answer stays right.
- Q190 had two correct answers in Japanese (3516 and 3708); the English changes 3708 to 3706.
- Q212 keeps the original's claim as it stands: "the world's first weekly magazine", answer Germany. Don't reword the history.
- Q137: 総務庁 is "Management & Coordination" (the question says "agency"), as the full agency name doesn't fit 26 letters.
- Q158 drops the 5,000 yen note's value and year: the university's full name takes the room, and one founder was on a bill.
- 晴れ男 / 雨男 are a pair: "Sunshine Magnet" / "Rain Magnet".
- Q110: two film titles that don't fit 26 letters are replaced by two other real Doraemon films.
- b001-b007: questions about readings, stroke counts or Japanese puns were rebuilt for English readers (Q81, Q117, Q228, Q233, Q235). Joke names in Q94 stay as names.
