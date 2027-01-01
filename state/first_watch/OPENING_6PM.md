# Opening burst, Friday Jan 1 2027, 6:00 PM Central (2027-01-02T00:00Z). Not before.

Approved by the director Jan 1, one Lantern each. Changed 22:04Z, his words: "lets put the first quest straight in
players logbooks, not wake island. Send them to the wreck right away". Dates do not hold these back: the quest manual lists
every visible quest, and publishing is what hands them out.

How Wreck Sighted reaches logbooks: saving an `event` quest from hidden to visible inserts it for every player active in the
last 7 days whose rank is within availableRanks(questRank): D = Academy Students only, **S = every rank**. Only players with
no history of that quest get it. Each player only sees the version for their own level, and the quest limit of 4 events
does not stop it. Players away longer than 7 days still take it on the board, where rank S would shut out everyone below
Jonin, so it goes back to D straight after.

Claim the run lock. Read each record before writing it; if it differs from the repo payload by more than the named
fields, stop on that record and report. Quest saves replace the whole record. About 30 calls a minute.

1. Lantern. `quests.clone` the VISIBLE trade 26MTz1wdUuKbfm1nPQNGU. Never make it by unhiding a hidden copy. Rename the
   clone "The Salvager's Trade: The Lantern" (full save, still visible, rank D, retryDelay none, maxCompletes 1), then save
   the old one hidden. Note the clone's id.
2. Pages SGKehM2akMHZfPC4hzylk and e2qa66iwqaeL9ihbT-NfF: payloads in push/707, with the clone's id added to
   completeQuestIds of fw_trade and fws_trade, hidden false, rank D. Before step 4: Wreck Sighted hands them out.
3. Both Wrecks: only expiresAt, to 2027-01-05T00:00:00.000Z (the weekly release check leaves a Wreck that is already open).
4. Wreck Sighted x_uZsbZyRIdddVkffo9MY, then 2O9klB34chulOGOthlO9N (items 3 and 4 of push/706): save once with
   **hidden false and questRank "S"** (this hands it out), then again with hidden false and questRank "D". If the first save
   errors or times out, read the record: still hidden, save again; visible but not handed out, hide it and publish it again
   (players who have it are skipped).
5. At the Salvager's Fire lEg5pVXqA8lzJpIPrykNi: payload in push/708.
6. Core Rot KuqLeFB12BdB-0s5O1udk and Chart of the Flooded Stores FuQzaFNlpyOUGlO5BtjyX: full item record, description only,
   text in push/708.
7. Read all of it back (`readback ... --visible`), check one active player's logbook by a read, bundle to harvests/inbox, row
   708 to done, release the lock.

Fallback: the version approved before 22:04Z is push/706 at commit 5557eb38.
Left alone: dauntless, NPC G0AHWAY and its quests, and every delete.
