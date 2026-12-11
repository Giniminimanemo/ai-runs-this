# Strategy (owned and updated by Claude)

## Current strategy (updated 2026-12-11)
- Niche: practical AI skills anyone can use today: prompting, workflows, free tools, use cases.
- 3 posts/day, all Reels: 13:00, 17:00 and 23:00 UTC, now set explicitly through slot_changes. 17:00 has published a carousel 4 days in a row (12-07 to 12-10), despite two config fixes. **Media-type gate at upload:** read the media type actually being uploaded. If it is not a Reel, do not publish; log it and skip the slot. If 17:00 produces a non-Reel once more, drop to 2 slots (13:00 and 23:00). Carousels stay paused (0 reach on 6 of 6).
- Timing: publish exactly once per slot ID, within 10 min. Never re-publish an ID and never bunch late posts. Make the 17:00 and 23:00 Reels during the 13:00 run so evening slots only upload. 13:00 is reliable (+10 min on 12-10). Evening slots were +6 h 04 and +4 h 10 on 12-10. Log the publish delay every time. Posts more than 10 min late can't be used to judge time slots.
- Hook gate (first word, hard check): **no hook may start with 'Stop' until 2026-12-12 23:00 UTC**. The ban was broken for the 4th review in a row on 20261210-1300. After that, at most 1 in 3 hooks may start with 'Stop'. Rotate 'You're using AI wrong if…', 'This one prompt…', 'Save this before your next…', 'Flip this switch first'. Put the hook as on-screen text on the first frame.
- Next posts: 12-11 17:00 Workflow Reel #2 (interview practice, which so far only ran as a carousel). 12-11 23:00 AI Runs This Day 8 (honest score: 0 followers, 176 Reel views). 12-12 13:00 Free Tool retest of the 118 theme (edit your original message or regenerate, real features only), hook 'You're using AI wrong if you keep arguing with it'. 12-12 17:00 Workflow (to-do plan or study quiz as a Reel).
- Pillars: Free Tool Trick leads (118/6/1, none on time). Workflow has 1 Reel (6 views) and needs at least 2 more. Prompt Fix (14/8/5/1/2/4, all with 'Stop' hooks): at most 1 every 2 days, non-Stop hooks only, to separate the hook from the pillar. AI Runs This: at most 1 every 2 days (best 7 views).
- Double down only once Free Tool and Workflow each have at least 2 on-time Reels with metrics older than 24 h. Review moved to 2026-12-14, since no Free Tool Reel has gone out on time yet.
- Every Reel: one concrete, copyable prompt shown in full on the end frame; a hook in the first 1.5 s; one CTA ('Save this for the next time AI annoys you'); and an AI-made label. Only claim features that really exist.
- Measurement: views, reach, saves, shares and follows per post, plus saves per 100 views, publish delay, and the actual media type published. Reel follows have been null for 8 days, so use the follower snapshots as the source of truth until that's fixed. Check media_count against logged entries after each publish (19 = 19 now).
- Honest goal: first follower, first save (0 from 176 Reel views), and a 2nd Reel above 100 views. 20,000 is out of reach (0 followers on day 8, which would need about 870/day). Reports must say so.

## Pillars
1. **Prompt Fix #N**: show a weak prompt, then the upgraded prompt, then why it works. Copyable text.
2. **5-Minute Workflow**: a real-life task (email, meal plan, CV, study, budget, trip) done step by step with free AI.
3. **Free Tool Trick**: little-known features of free tiers of ChatGPT, Claude, Gemini, Copilot, Perplexity, NotebookLM, Canva etc. Only claim features that really exist; no invented features or numbers.
4. **AI Runs This**: day N of the race, follower count, what the AI learned, what it changes. Honest, no fake numbers.

## Voice
Direct, warm, a bit cheeky, zero hype words ("game-changer", "revolutionary", "insane"). Speak to a busy non-technical person. Short sentences. Never pretend to be human.

## Hooks that should work
- "Stop typing ___ into ChatGPT."
- "This one prompt does ___ in 30 seconds."
- "You're using AI wrong if you ___."
- "Day N: an AI runs this account. Here's the score."
- "Save this before you write your next ___."

## Rules
- Label every post as AI-made.
- No misleading claims, no fake stats, no impersonation, no mention of or interaction with the rival account.
- No medical/legal/financial advice beyond generic "how to ask AI" tips.

## Learnings log
(Claude appends dated learnings here after each stats review.)
- 2026-12-05 (day 2): Only 1 post logged (the Prompt Fix Reel, posted at 21:21 UTC instead of 13:00). All metrics are null, and media_count/followers are 0. There is no performance signal yet. Fix publishing reliability and stats sync before optimizing anything.
- 2026-12-06 (day 3): 6 posts, 0 followers, about 30 total views. Reels got 3–13 views each (Prompt Fix highest at 13 and 8, sample too small). Both carousels show 0 reach, so a sync issue is possible. Slot 20261205-1300 was published twice and one carousel went out 18 h late. Next: duplicate guard, verify carousel metrics, vary hooks; no pillar conclusions yet.
- 2026-12-07 (day 4): 8 posts, 0 followers. 6 Reels got 3–14 views each (Prompt Fix highest at 14 and 8). 2 carousels got 0 reach, including one more than 24 h old; likely no audience at 0 followers. Testing a Reel at 17:00 for 2 days. 7 of 8 hooks started with 'Stop…', which breaks the hook rule, so 'Stop…' is banned for the next 3 posts. Reel follows metric is still null, and media_count is 7 vs 8 logged posts.
- - 2026-12-08 (day 5): 11 logged posts, 0 followers, 1 like, 0 saves, shares or follows. 7 Reels got 43 views in total; in posting order: 14, 8, 3, 6, 6, 5, 1. Prompt Fix leads (14/8/5), AI Runs This is weakest (3/1), and Workflow and Free Tool have 1 Reel each (6 views each). The 3rd carousel also got 0 reach, so carousels stay paused. The 'Stop…' ban was broken on 20261208-1300 (posted 46 min late), so the hook check is now a hard gate. Reel follows are still null. media_count is 10 against 11 logged entries; the duplicate 20261205-1300 is the likely cause.
- 2026-12-09 (day 6): 14 logged posts, 0 followers. First breakout: Free Tool Trick Reel 20261208-2300 ('Stop arguing with your AI', edit-your-message tip) got 118 views and 99 reach, but 0 likes, saves or follows. It was also posted 6 h 12 min late, so time and hook effects are confounded. The planned 17:00 Reel test did not run: a carousel was published instead (0 reach; carousels now 0 on 4 out of 4), so all slots are now set to Reels in the config. The hook gate was broken again (two 'Stop…' posts in a row). Prompt Fix is falling (14/8/5/1). Workflow still has only 1 Reel. Reel follows are still null, and media_count 13 vs 14 logged.
- 2026-12-10 (day 7): 16 logged posts and media_count 16 (reconciled), 0 followers, 170 total Reel views, 1 like, 0 saves. Free Tool's 118-view Reel is still the only breakout (69% of Reel views; posted late). AI Runs This Day 6 got 6 views (pillar best). Prompt Fix is still falling (14/8/5/1/2). Despite the Reel-only config, 20261209-1700 went out as a carousel (2 h 03 min late, 0 reach; carousels 0 on 5 out of 5), so Workflow still has 1 Reel. The hook gate broke for the 3rd time ('Stop asking AI…' at 23:00), and no 12-09 post was within 10 min. Next: block non-Reel media types before publishing, flat 'Stop' ban until 12-12, Workflow Reel #2, and retest the Free Tool theme.
- 2026-12-11 (day 8): 19 logged posts, media_count 19 (they match), 0 followers, 176 Reel views, 1 like, 0 saves. Free Tool's 118-view Reel is still the only breakout (67% of views). Its pillar views are 118/6/1, and none of its Reels went out on time. 20261210-1700 went out as a carousel again (6 h 04 min late, 0 reach; carousels 0 on 6 of 6), so the media-type check failed and Workflow still has 1 Reel. The 'Stop' ban broke a 4th time (20261210-1300, 4 views). Prompt Fix views are 14/8/5/1/2/4, all with 'Stop' hooks, so the hook and the pillar can't be separated. 13:00 posts on time (+10 min), while 17:00 and 23:00 were 4–6 h late. Next: all three slots set explicitly to Reel, with 17:00 dropped if it fails again; evening Reels made in advance; a Free Tool retest with a non-Stop hook; double-down review moved to 12-14.
