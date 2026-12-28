# Graphics text

## Format (verified: every `z` block renders cleanly with `tools/cpt.py`)

Each compressed entry is a chain of chunks: `CPT` (4bpp pixels), `CPL` (16-colour palettes), `CDT` (sprite
table), some `ANM`, `EOF`. Chunk header: tag, u32 0, u32 data offset from the block start, u32 data size.
`CDT`: 16-byte count header, then 80-byte records: u16 width, u16 height, s16 x, s16 y, u32 pixel offset.
Which palette each sprite uses is not decoded (the sheets use palette 0).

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
| 046z (running) | 043z `走れたサラ！僕らの為に` | 047z `連打で走れ！○でジャンプ！` | 046z 5, 8 small signs |
| 051z (street race) | 048z `「ほら、こんなに」ゲーム！！` | 052z `ひたすら連打！` | 051z 4, 5 shop and accident signs |
| 056z (train) | 053z `ガタン！ゴト！！！！！` | 057z `連打して画面内に残れ！` | 056z 7 plates |
| 061z (phone) | 058z `小さな愛のメロディー` | 062z `鳴ってる電話をとれ！` | 061z 16-24 tiny phone screen text, 43 `♯試聴♪` |
| 066z (Umeda-san) | 063z `あ゛っ！？梅田さんゲーム！！` | 067z `梅田さんをおぼえろ！` `梅田さんなら` `違ったら` | 066z 6 `梅田さん！`, 26 `梅田 好男` |
| 071z (rhythm) | 068z `たいそーな体操だ！！` | 072z `リズムを覚えてボタンを押せ！` | none (English) |
| 076z (handshake) | 073z `握手！商談成立ゲーム！！` | 077z `左手なら` `右手なら` `それ以外は` | |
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
| 156z (karaoke) | 153z `力をあわせて大合唱！！` | 157z `音符を集めよう！` | 156z 7 tiny panel |
| 161z (bathhouse drinking) | 158z `早飲みTHE牛乳！！` | 162z `コールと同じ色を押せ！` | 161z 10-11 `イッキ`, 22-26 wall signs |
| 166z (quiz) | 163z `早押しクイズゲーム！！` | 167z `三択早押しクイズ！` | 166z 39-50 dark text blocks, 51-128 hiragana font, 129-130 `第` `問` |

Blocks with no Japanese: 003z (English), 071z, 076z, 091z, 116z, 131z, 136z, 141z, 168z-190z (dithered picture
pieces).

## Elsewhere

- The EXE and the uncompressed entries hold no TIM or CPT art with text (scan for headers: false hits only).
- `OPENING.STR` has captions in the picture (`movies.md`).
