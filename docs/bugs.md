# Release playtests

Version 1.0 was played in PCSX-Redux qa-3 with the Japanese BIOS. Each row records an interactive
play.py session under `work/playtest/`. The quiz sessions started from fresh English states with the
first live question selected by quizlist.lua. Later questions and scores came from the game.

| BIN SHA-1 | Story chapter | Session and result |
| --- | --- | --- |
| 8bd364596b203bcd79399db21b8436242e7a3bbe | 01_quiz_1 | bank1 0000–0006. Q022 rejected 16 clubs, awarded a point for 14 and carried it into the next question. |
| 8bd364596b203bcd79399db21b8436242e7a3bbe | 02_quiz_2 | bank2 0000–0006. Q107 rejected Tazawa and accepted Suwa. The next question appeared with the point retained. |
| 8bd364596b203bcd79399db21b8436242e7a3bbe | 03_quiz_3 | bank3 0000–0009. Q190 rejected 3706 and accepted 3516. A 3–0–0 finish promoted Player 1 to Office Favorite. |
| 8bd364596b203bcd79399db21b8436242e7a3bbe | 04_session_questions_winners_and_ranks | session 0000–0005. The generated rank question rejected Sunshine Magnet and awarded a point for Office Favorite. |

The menu session (0000–0024) booted from the disc, switched between Standard Controller and Palm-Con,
tried Load with no save, returned to the title and played the curry game through training and retirement.
The results showed three ranks and deducted a life. All five reports found no new issues.

- [x] Waived for PCSX-Redux qa-3 under D6 and D9. The original and English opening movies stay black
  until Start in this emulator. The built movie decoded in full outside PCSX-Redux. Playback on a console
  remains unverified.
