# Opening burst, Friday Jan 1 2027, 6:00 PM Central (2027-01-02T00:00Z). Not before.

Approved by the director Jan 1, one Lantern each. Dates do not hold these back: the quest manual lists every visible
quest whatever its start date, and saving an event quest from hidden to visible hands it to active Academy Students at once.

Claim the run lock. Read each record before writing it; if it differs from the repo payload by more than the named
fields, stop on that record and report. Quest saves replace the whole record. About 30 calls a minute.

1. Lantern. `quests.clone` the VISIBLE trade 26MTz1wdUuKbfm1nPQNGU. Never make it by unhiding a hidden copy: Students
   would get it unpaid, with salvage to keep. Rename the clone "The Salvager's Trade: The Lantern" (full save, still
   visible, retryDelay none, maxCompletes 1), then save the old one hidden. Note the clone's id.
2. Pages SGKehM2akMHZfPC4hzylk and e2qa66iwqaeL9ihbT-NfF: payloads in push/707, with the clone's id added to
   completeQuestIds of fw_trade and fws_trade, and hidden false.
3. Wreck Sighted x_uZsbZyRIdddVkffo9MY and 2O9klB34chulOGOthlO9N: `ws_data(key, page_id)` in
   push/first_watch_pages.gen.py, hidden false.
4. Both Wrecks: only expiresAt, to 2027-01-05T00:00:00.000Z. The weekly release check does this too, once it sees a
   visible page (it waits up to 45 minutes), and leaves a Wreck that is already open.
5. At the Salvager's Fire lEg5pVXqA8lzJpIPrykNi: payload in push/708.
6. Core Rot KuqLeFB12BdB-0s5O1udk and Chart of the Flooded Stores FuQzaFNlpyOUGlO5BtjyX: full item record, description only,
   text in push/708.
7. Read all of it back (`readback ... --visible`), bundle to harvests/inbox, row 708 to done, release the lock.

Left alone: dauntless, NPC G0AHWAY and its quests, and every delete.
