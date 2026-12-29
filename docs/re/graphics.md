# Graphics text

## Format (verified: every `z` block renders cleanly with `tools/cpt.py`)

Each compressed entry is a chain of chunks: `CPT` (4bpp pixels), `CPL` (16-colour palettes), `CDT` (sprite
table), some `ANM`, `EOF`. Chunk header: tag, u32 0, u32 data offset from the block start, u32 data size.
`CDT`: 16-byte count header, then 80-byte records: u16 width, u16 height, s16 x, s16 y, u32 pixel offset.
The palette number is in the sprite record (`tools/gfx.py`); 0x100 means 8 bits per pixel with the block's palettes in a
row as one of 256 colours (the quiz hosts, 168z-190z).

Rules the game relies on (all verified by breaking them):

- **Every chunk size is a multiple of 16.** The chunk finder (EXE 0x8002E588) steps to offset + size without aligning; an
  odd size hangs the title cards.
- Sprite width a multiple of 4 and height a multiple of 8 (the VRAM allocator at 0x80028F34 counts rows of 8).
- A sprite 256 or more px wide is stored as its left half, then its right half.
- `GET SET ...` and the other words of 002z are drawn as quads from the original size and corner: keep the full sprite size.
- Loaders: 0x80028854 (slot, _, block: whole block), 0x8002976C (one sprite). Slots: 20 bytes each from 0x8005866C.
  0x800296F4 (slot, sprite) returns a sprite's record; 0x8001C8AC (object, slot, sprite) sets up a sprite object (0xD8
  bytes: x 0x10, y 0x14, corner 0x38, slot 0x6C, sprite 0x6E, draw handler 0x0C from the table at 0x800473D8).
  `tools/debug/drawn.lua` logs what is on screen from these, `swap.lua` puts another sprite in a place. Every block unpacks to 0x8017D000 (largest original
  284,520 bytes); the packed copies share RAM with their neighbours, so a grown block needs a tour of its scene.

## English art

`gfx/text.tsv` (sprites), `gfx/titles.tsv` (27 title cards), `script/rank.json` (rank titles) and `gfx/movie.tsv` (movie
captions) hold the English. `tools/gfx.py` draws it into the blocks and `tools/english.py` puts the blocks in the archive.
`python -X utf8 tools/gfx.py check` fails when a sprite in the list below has no row. Rows with `=` or `keep` say why.

Tables patched besides the sprites (`tools/english.py`):

| What | Where |
|---|---|
| Title-card layouts | entry 006 0x59F0: 28 pointers (RAM, overlay at 0x5BDD0) to lists of s16 (x, y, sprite, 0), each ended by four -1. Order 033z .. 163z with an unused list at index 7; the lists don't lie in that order in the file. A word sprite must stay under 256 px: the cards draw only the left half of a wider one |
| Rank titles, vertical | 011z: entry 010 0x238, stride 12; 013z: entry 012 0x21C, stride 12; 019z: entry 018 0x1AF6, stride 10 |
| Rank titles, ranking list | 028z: entry 027 0x9C, stride 12, sprites from 7 |
| Tower map (005z) | 256 x 85 cells of 16 px, s16, packed at entry 006 0xF238 (RAM 0x6B008), unpacked to 0x12EE00 by 0x8005F030 |
| GET SET ... (`よーい`) | 002z 12-14 hang by their corners, 72 px apart; 13 is stretched sideways over a fixed 64 x 72 quad and pushes 14 along. Keep all three canvases (`full`). A single word in three pieces (READ Y?) shows gaps, so each piece is a word of its own |
| GAME OVER | entry 020 0x0C, stride 12: sprite of each of the 7 slots, 40 px apart |
| Phrase pieces (096z) | entry 095 0x548, three s32 each, -1 blank |

```survey
001z 0-3
002z 12-14 16 19-26 29 36
004z 0-13
005z 4-182 184-187
009z 0-2
011z 72 75-253
013z 67 69-247
015z 4-10
017z 10-11
019z 0-181 185
021z 0-4
023z 2-3 5 25-26
024z 0-17 19-23 25-30 32-47 49-50
026z 10-12 69 92-93
028z 2-3 7-185
030z 2-17 19 22-31 33 36-43 45-53
032z 12
036z 58-63
037z 0
042z 0-1
046z 5 8 12-13
047z 0-1
051z 4-5
052z 0
056z 7
057z 0-1
061z 0-8 16-24 43
062z 0
066z 4 6 26
067z 0-2
072z 0-1
076z 23
077z 0-2
078z 3
081z 10
082z 0-1
086z 56
087z 0-1
092z 0
096z 0-42
097z 0
101z 26-28
102z 0
106z 23-24
107z 0-1
111z 5-6 40-41
112z 0
117z 0
121z 7 9-11
122z 0
126z 5-34
127z 0
132z 0
137z 0
142z 0
146z 0 19-21 23-24
147z 0
151z 17
152z 0
156z 9
157z 0
161z 10-11 22-26
162z 0-1
166z 6-7 39-50 129-130
167z 0
168z 0
172z 0 2
178z 0
182z 0
188z 0
033z 4
038z 4
043z 4
048z 4
053z 4
058z 4
063z 4
068z 4
073z 4
078z 4
083z 4
088z 4
093z 4
098z 4
103z 4
108z 4
113z 4
118z 4
123z 4
128z 4
133z 4
138z 4
143z 4
148z 4
153z 4
158z 4
163z 4
```

Kept Japanese: the logo (009z 1, decision D5; its subtitle is English) and the print on the magazine covers (172z), smudges
of 3 to 4 px with no readable character. 166z 51-128 is a hiragana set that no code in the quiz overlay refers to
(searched for its base number): unused, left alone. Scribbles with no readable character, looked at enlarged in phase 8
(`tools/untouched.py` shows every sprite without a row): 041z 28-29 papers, 046z 2 a pink mark and 6 a sign of dots, 086z
10-11 a seal, 116z 8 a mark on a plane.

`python -X utf8 tools/cpt.py render work/sweep/cpt` renders one sheet per block; `cpt.py list 004z` lists a table.

## Survey: every sprite with Japanese (static sweep of all 111 blocks, 2026-12-28)

`block idx` = sprite numbers on that block's sheet. Each minigame has four entries in a row: play screen,
instruction banner, title card, and an overlay. To check in a tour (phases 5 and 8): unreadable rows, and whether
every screen's Japanese is here.

### Common, title, menus, results

| Block | Idx | Text |
|---|---|---|
| 001z | 0-3 | splash `サラリーマンチャンプ` |
| 002z | 12-14, 16, 19-26, 29, 36 | `よーい` `ダメッ` `スタート` `それまで` `時間切れ` `クリア` `研修` `新入社員登場！` `研修中` |
| 004z | 0-13 | `1位が勝ち抜け！` `1位2位が勝ち抜け！` `制限時間` `秒！` `ノルマは` `点！` `制限時間は` `万円！` `以下がクリア！` `逃げ切ったら…` `がクリア！` |
| 005z | 0-182, 184-187 | kanji glyph set for rank titles; `1位` `2位` `3位` `リタイア` |
| 009z | 0-2 | title logo `サラリーマンチャンプ たたかうサラリーマン`, copyright line |
| 011z | 72, 75-253 | `出世街道` banner; the glyph set |
| 013z | 67, 69-247 | `出世下位道` banner; the glyph set |
| 015z | 4-10 | `全部で27ゲーム！ミニゲームバリバリ満載！` |
| 017z | 10, 11 | `あと` `ゲーム！` |
| 019z | 0-181, 185 | glyph set; `1位` `2位` `3位`; `最終結果` |
| 021z | 0-4 | game over `げむおば〜` |
| 023z | 2, 3, 5, 25-26 | station signs (partly unreadable), `またきてね` |
| 024z | 0-50 | staff credits: headings (`プロデューサー` .. `監修`, `声の出演`, `テーマ曲`) and names, `株式会社サクセス` `コナミ株式会社` |
| 026z | 10-12, 69, 92, 93 | `もっとがんばろう` `ベスト` `よくできました` `戻る` `ネ〜ムエントリ〜` `ワースト` |
| 028z | 2, 3, 7-190 | `ベスト10` `ワースト10`; a small kana/kanji font (name entry and ranking) |
| 030z | 2-53 | options and memory card menu: levels, lives, sound, controllers, load/save, the `おぷしょん` banner, all card messages (36-53) |
| 032z | 12 | `エントリーうけつけ中！` |

### Minigames

| Play | Title card (4-16) | Instructions | Text on the play screen |
|---|---|---|---|
| 036z (cooking) | 033z `朝飯作りは前！？` | 037z `ひたすら連打！` | 036z 58-63 `切る` `まぜる` `すくう` `おさえる` `まぜる` `盛る` |
| 041z (stairs) | 038z `恋の階段登り！！` | 042z `階段の色に合わせて押せ！` | 041z 28-29 tiny icons |
| 046z (running) | 043z `走れたサラ！僕らの為に` | 047z `連打で走れ！○でジャンプ！` | 046z 5, 8 small signs, 12-13 election posters (`山田` `田中`) |
| 051z (street race) | 048z `「ほら、こんなに」ゲーム！！` | 052z `ひたすら連打！` | 051z 4, 5 shop and accident signs |
| 056z (train) | 053z `ガタン！ゴト！！！！！` | 057z `連打して画面内に残れ！` | 056z 7 plates |
| 061z (phone) | 058z `小さな愛のメロディー` | 062z `鳴ってる電話をとれ！` | 061z 0-8 tiny date on the phone (`00月00日`), 16-24 tiny phone screen text, 43 `♯試聴♪` |
| 066z (Umeda-san) | 063z `あ゛っ！？梅田さんゲーム！！` | 067z `梅田さんをおぼえろ！` `梅田さんなら` `違ったら` | 066z 4 `もえ(るゴミ)` on a bin, 6 `梅田さん！`, 26 `梅田 好男` |
| 071z (rhythm) | 068z `たいそーな体操だ！！` | 072z `リズムを覚えてボタンを押せ！` | none (English) |
| 076z (handshake) | 073z `握手！商談成立ゲーム！！` | 077z `左手なら` `右手なら` `それ以外は` | 076z 23 `パシッ` (the slap) |
| 081z (stamping) | 078z `脅威の！捺印マッシーン` | 082z `番号順にボタンを押せ！` | 081z 10 `印` |
| 086z (daruma) | 083z `過労でよかろゲーム！！` | 087z `課長は○○を連打！` `ダルマは○を連打！` | 086z 56 `消火器` |
| 091z (world map) | 088z `明るいインターナショナル` | 092z `同じ色を押せ！` | |
| 096z (phone phrases) | 093z `嗚呼！愛のムチゲーム！！` | 097z `言葉が違うのは誰？！` | 096z 0-42 phrase pieces, right and deliberately wrong (`お世話に` / `お世辞に` ..) |
| 101z (checkup) | 098z `ひっふゲーム！！` | 102z `指示と同じ色を押せ！` | 101z 26-28 `はいて` `とめて` `すって` |
| 106z (virus) | 103z `ほんまに困ったウイルス` | 107z `を撃て！` `を撃つと減点！` | 106z 23-24 tiny folder text |
| 111z (money) | 108z `ボーナスハンタ` | 112z `お金を集めよう！` | 111z 5-6 banknotes, 40-41 bankbook |
| 116z (cliff) | 113z `外回り！？THE崖下り！！` | 117z `うまく崖をおりろ！` | |
| 121z (dash) | 118z `ランデヴーTHE爆走ゲーム` | 122z `攻撃をよけろ！` | 121z 7, 9-11 tiny signs |
| 126z (wedding speech) | 123z `祝辞をしくじるなゲーム！！` | 127z `正しい祝辞を選べ！` | 126z 5-34 vertical phrase pieces, right and deliberately wrong |
| 131z (colour) | 128z `彼女の電話を待っTELぜ` | 132z `光と同じ色を押せ！` | |
| 136z (pouring) | 133z `おっとぉ、もう1杯` | 137z `連打で注げ！` | |
| 141z (curry) | 138z `彼の華麗なカレーはかれ` | 142z `ひたすら連打！` | |
| 146z (complaints) | 143z `まったくだゲーム！！` | 147z `愚痴にこたえろ！` | 146z 19-24 reply labels and bubbles, 0 wall posters |
| 151z (bar) | 148z `「あちらか」ゲーム！！` | 152z `♥で止めろ！` | 151z 17 `あちらから` |
| 156z (karaoke) | 153z `力をあわせて大合唱！！` | 157z `音符を集めよう！` | 156z 9 beer poster (7 is a stereo, English) |
| 161z (bathhouse drinking) | 158z `早飲みTHE牛乳！！` | 162z `コールと同じ色を押せ！` | 161z 10-11 `イッキ`, 22-26 wall signs |
| 166z (quiz) | 163z `早押しクイズゲーム！！` | 167z `三択早押しクイズ！` | 166z 6-7 the big `問題` in front of a question, 39-50 dark text blocks, 51-128 hiragana font, 129-130 `第` `問` |

168z-190z (even numbers) are the quiz hosts in 256 colours; 4 bits per pixel shows them as noise. Japanese on 168z (cap
badge `電`), 172z (magazine covers), 178z (badge), 182z (paper `問題`) and 188z (sign `手相`).

Blocks with no Japanese: 003z (English), 071z, 091z, 116z, 131z, 136z, 141z, 170z, 174z, 176z, 180z, 184z, 186z,
190z.

## Elsewhere

- The EXE and the uncompressed entries hold no TIM or CPT art with text (scan for headers: false hits only).
- `OPENING.STR` has captions in the picture (`movies.md`).
